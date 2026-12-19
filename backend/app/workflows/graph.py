"""Inject synchronous Member 2 and 4 nodes via build_graph or run_cloud_analysis.

Treat AnalysisState as read-only. Return exactly one key in a partial dict.
Billing -> billing_results = analyze_billing(resources, billing_records, budget).
Forecasting -> forecasting_results = forecast_expenses(history, 30, budget).
Build history from billing_records, since the billing node runs concurrently.
Both results may contain additional fields, e.g. a baseline or breach date.
Optimization -> optimization_results = recommend(inventory, anomalies, base).
Use Review 1 record fields and types, including recommendation_id, risk_level,
priority_score, evidence and Decimal monthly and annual savings. No side effects.
The graph owns timestamps, errors, status, merging and administrator safeguards.
"""
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from time import perf_counter

from langgraph.graph import END, START, StateGraph

from ..agents.coordinator_agent import coordinator_agent
from ..agents.monitoring_agent import monitoring_agent
from ..billing.billing_service import analyze_billing
from ..billing.cost_analysis import calculate_service_costs, group_costs
from ..forecasting.prediction import forecast_expenses
from ..optimization.recommendations import recommend
from .state import Agent, AnalysisState, encode_value


def billing_adapter(state):
    if not state["billing_records"]:
        raise ValueError("Billing history is empty")
    return {"billing_results": analyze_billing(
        state["resources"], state["billing_records"], state["budget"]
    )}


def forecasting_adapter(state):
    daily = group_costs(state["billing_records"], lambda row: row["day"])
    history = [{"day": day, "cost_usd": cost} for day, cost in daily.items()]
    return {"forecasting_results": forecast_expenses(history, 30, state["budget"])}


def optimization_adapter(state):
    costs = state["billing_results"]
    rows = [{**r, "monthly_cost": costs["costs"].get(r["resource_id"])}
            for r in state["monitoring_results"]["inventory"]]
    return {"optimization_results": recommend(rows, costs["anomalies"], costs["base"])}


def _validate_billing(state, result):
    summary = result["summary"]
    expected = group_costs(state["billing_records"], lambda r: r["day"])
    if not expected or result["history"] != [
        {"day": day, "cost_usd": total} for day, total in expected.items()
    ]:
        raise ValueError("Billing history does not reconcile")
    end = max(expected)
    if len(state["billing_records"]) != len(state["resources"]) * len(expected):
        raise ValueError("Incomplete daily billing coverage for the simulation")
    recent = [r for r in state["billing_records"] if r["day"] > end - timedelta(days=30)]
    base = group_costs(recent, lambda r: r["resource_id"], "base_usd")
    if (summary["as_of"] != end or result["base"] != base
            or "change_pct" not in summary
            or result["costs"] != group_costs(recent, lambda r: r["resource_id"])
            or summary["service_costs"] != calculate_service_costs(recent, state["resources"])
            or summary["last_30_days_cost"] != sum(r["cost_usd"] for r in recent)):
        raise ValueError("Billing totals do not reconcile")
    # A partial preceding month must not be presented as a full comparison.
    if len(expected) < 60:
        result["summary"] = {**summary, "change_pct": None, "previous_30_days_cost": None}


def _validate_forecast(state, result):
    end = max(r["day"] for r in state["billing_records"])
    predictions = result["predictions"]
    if len(predictions) != 30 or result["as_of"] != end:
        raise ValueError("Expected a 30-day forecast at the billing horizon")
    total = Decimal(0)
    for i, row in enumerate(predictions, 1):
        if row["day"] != end + timedelta(days=i) or row["cost_usd"] < 0:
            raise ValueError("Invalid forecast date or amount")
        total += Decimal(str(row["cost_usd"]))
        if i in (7, 30) and total != Decimal(str(result[f"next_{i}_days_usd"])):
            raise ValueError("Forecast totals do not reconcile")


def _count(state, key, result):
    # Reject invalid adapter data here so unaffected branches can still be reported.
    json.dumps(result, default=encode_value, allow_nan=False)
    if key == "optimization_results":
        if not isinstance(result, list):
            raise TypeError("Expected a recommendation list")
        return len(result)
    required, collection = {
        "monitoring_results": (("inventory", "insufficient_data", "issue_counts"), "findings"),
        "billing_results": (("summary", "history", "costs", "base"), "anomalies"),
        "forecasting_results": (("next_7_days_usd", "next_30_days_usd", "evaluation"), "predictions"),
    }[key]
    if any(result.get(k) is None for k in required) or not isinstance(result.get(collection), list):
        raise ValueError(f"Incomplete {key}")
    if key == "billing_results":
        _validate_billing(state, result)
    if key == "forecasting_results":
        _validate_forecast(state, result)
    return len(result[collection])


def _tracked(name, agent, key=None):
    def node(state: AnalysisState):
        start = datetime.now(timezone.utc)
        tick = perf_counter()
        count, error, status = 0, None, "completed"
        update = {}
        try:
            if key == "optimization_results" and state["errors"]:
                status, error = "skipped", "Required upstream analysis failed"
            elif (key == "optimization_results" and state["metrics"]
                  and max(r["day"] for r in state["metrics"]) != state["billing_results"]["summary"]["as_of"]):
                status, error = "skipped", "Metric and billing dates differ"
            else:
                result = agent(state)
                if key:
                    if not isinstance(result, dict) or set(result) != {key}:
                        raise ValueError(f"Expected only {key}")
                    count = _count(state, key, result[key])
                else:
                    count = len(result["prioritized_recommendations"])
                    status = result["execution_status"]
                    if result["errors"]:
                        error = result["errors"][0]["message"]
                update = result
        except Exception as exc:
            # Do not expose arbitrary provider responses, credentials or stack traces.
            status = "failed"
            error = f"{type(exc).__name__} in {name}"
            if isinstance(exc, ValueError) and agent in (forecasting_adapter, billing_adapter, monitoring_agent):
                error = str(exc)
        if error and not update.get("errors"):
            update["errors"] = [{"agent": name, "message": error}]
        update["agent_execution_logs"] = [{
            "agent": name, "start_time": start.isoformat(),
            "end_time": datetime.now(timezone.utc).isoformat(),
            "duration_ms": round((perf_counter() - tick) * 1000, 3),
            "status": status, "error": error, "findings_count": count,
        }]
        return update
    return node


def build_graph(*, billing_agent: Agent | None = None, forecasting_agent: Agent | None = None,
                optimization_agent: Agent | None = None):
    graph = StateGraph(AnalysisState)
    parallel = {
        "monitoring_agent": (monitoring_agent, "monitoring_results"),
        "billing_agent": (billing_agent or billing_adapter, "billing_results"),
        "forecasting_agent": (forecasting_agent or forecasting_adapter, "forecasting_results"),
    }
    for name, (agent, key) in parallel.items():
        graph.add_node(name, _tracked(name, agent, key))
        graph.add_edge(START, name)
    graph.add_node("optimization_agent", _tracked(
        "optimization_agent", optimization_agent or optimization_adapter, "optimization_results"))
    graph.add_node("coordinator_agent", _tracked("coordinator_agent", coordinator_agent))
    graph.add_edge(list(parallel), "optimization_agent")
    graph.add_edge("optimization_agent", "coordinator_agent")
    graph.add_edge("coordinator_agent", END)
    return graph.compile()
