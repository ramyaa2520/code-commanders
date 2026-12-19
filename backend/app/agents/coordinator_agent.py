from datetime import timedelta
from decimal import Decimal

from ..billing.cost_analysis import calculate_service_costs
from ..llm.client import explain
from ..llm.fallback import options
from ..optimization.prioritization import prioritize
from ..optimization.savings_calculator import estimate
from ..workflows.state import AnalysisState


def _cost_driver(state):
    """Compare the same two 30-day windows as the billing service."""
    costs = state["billing_results"]
    summary = costs["summary"]
    if len(costs["history"]) < 60 or not summary["change_pct"]:
        return None
    cutoff = summary["as_of"] - timedelta(days=30)
    previous = calculate_service_costs(
        (r for r in state["billing_records"] if cutoff - timedelta(days=30) < r["day"] <= cutoff),
        state["resources"],
    )
    current = summary["service_costs"]
    deltas = {s: current.get(s, 0) - previous.get(s, 0) for s in sorted(current.keys() | previous.keys())}
    select = max if summary["change_pct"] > 0 else min
    service = select(deltas, key=deltas.get)
    delta = deltas[service]
    direction = "increase" if delta > 0 else "decrease"
    return f"{service} had the largest {direction} at ${abs(delta):,.2f} versus the prior 30 days."


def _rank(state):
    inventory = {r["resource_id"]: r for r in state["monitoring_results"]["inventory"]}
    spikes = {(r["service"], r["day"]) for r in state["billing_results"]["anomalies"]}
    unique, seen_ids = {}, set()
    expected = {r["resource_id"] for r in state["monitoring_results"]["findings"]} | spikes
    # Review 1 assigns one classification per resource. Never stack alternative
    # savings on that resource. Service incidents are distinct by service and day.
    for rec in state["optimization_results"]:
        rid = rec["resource_id"]
        row = inventory.get(rid)
        if rid is None:
            incident = (rec["service"], rec["evidence"]["day"])
            if incident not in spikes or rec["issue"] != "spending_spike":
                raise ValueError("Unknown billing incident")
            key = incident
        else:
            if not row or row["issue"] != rec["issue"] or row["service"] != rec["service"]:
                raise ValueError("Unverified resource finding")
            key = rid
        if key not in expected:
            raise ValueError("No matching finding")
        monthly = Decimal(str(rec["estimated_monthly_savings"]))
        annual = Decimal(str(rec["estimated_annual_savings"]))
        base = state["billing_results"]["base"].get(rid, Decimal(0))
        if (not monthly.is_finite() or monthly < 0 or annual != 12 * monthly
                or monthly != estimate(rec["issue"], base)):
            raise ValueError("Invalid savings")
        if key in unique:
            continue
        if rec["recommendation_id"] in seen_ids:
            raise ValueError("Conflicting recommendation IDs")
        if not all(0 <= rec[k] <= 100 for k in ("performance_safety", "business_safety")):
            raise ValueError("Invalid safety score")
        environment = row.get("environment") if row else None
        critical = environment not in ("dev", "test") or bool(row and row.get("critical"))
        manual = critical or rec["manual_review"] or rec["risk_level"] == "high"
        unique[key] = {
            **rec, "environment": environment, "manual_review": manual,
            "risk_level": "high" if critical else rec["risk_level"],
            "business_safety": min(rec["business_safety"], 10) if critical else rec["business_safety"],
            "approval_required": True, "approval_status": "pending",
            "estimated_monthly_savings": monthly, "estimated_annual_savings": annual,
        }
        seen_ids.add(rec["recommendation_id"])
    if unique.keys() != expected:
        raise ValueError("Missing recommendations")
    return prioritize(list(unique.values()))


def coordinator_agent(state: AnalysisState) -> AnalysisState:
    required = ("monitoring_results", "billing_results", "forecasting_results", "optimization_results")
    missing = [key for key in required if state.get(key) is None]
    errors = []
    ranked = []
    if missing:
        errors.append({"agent": "coordinator_agent", "message": "Missing " + ", ".join(missing)})
    else:
        try:
            ranked = _rank(state)
        except (KeyError, ValueError, ArithmeticError, TypeError) as exc:
            errors.append({"agent": "coordinator_agent",
                           "message": f"Invalid recommendation evidence ({type(exc).__name__})"})

    if errors or state.get("errors"):
        return {
            "execution_status": "incomplete", "errors": errors,
            "prioritized_recommendations": [], "total_estimated_monthly_savings": None,
            "total_estimated_annual_savings": None,
            "executive_summary": "Analysis incomplete. Savings are unavailable. No action was executed.",
            "explanations": {}, "explanation_source": "deterministic_fallback",
            "fallback_reason": "incomplete_analysis",
        }
    monthly = sum((r["estimated_monthly_savings"] for r in ranked), Decimal(0))
    annual = sum((r["estimated_annual_savings"] for r in ranked), Decimal(0))
    choices = options(state, ranked, monthly)
    driver = _cost_driver(state)
    if driver:
        choices["cost_change"].insert(1, driver)
    incomplete = state["monitoring_results"]["insufficient_data"]
    if incomplete:
        choices["executive_summary"].append(
            f"Metrics were insufficient for {len(incomplete)} resources. Savings cover known findings only.")
        errors.append({"agent": "coordinator_agent", "message": "Incomplete resource metrics"})
    narrative = explain(choices)
    return {
        **narrative, "errors": errors,
        "execution_status": "incomplete" if incomplete else "completed",
        "prioritized_recommendations": ranked,
        "total_estimated_monthly_savings": monthly,
        "total_estimated_annual_savings": annual,
        "executive_summary": narrative["explanations"]["executive_summary"],
    }
