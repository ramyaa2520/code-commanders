from decimal import Decimal

from .prioritization import prioritize
from .risk_analysis import assess
from .savings_calculator import estimate

ACTIONS = {
    "idle": "Confirm dependencies before stopping the idle instance",
    "oversized": "Load-test a smaller instance size",
    "unused_storage": "Check retention requirements before storage cleanup",
    "high_cpu": "Investigate CPU saturation and performance risk",
    "spending_spike": "Investigate the service cost increase",
}


def recommend(inventory, anomalies, base):
    candidates = {}
    for row in [*inventory, *anomalies]:
        issue = row["issue"]
        if issue not in ACTIONS:
            continue
        rid = row.get("resource_id")
        key = f"{issue}:{rid}" if rid else f"{issue}:{row['service']}:{row['day']}"
        savings = estimate(issue, base.get(rid, Decimal(0)))
        risk, performance, business = assess(row)
        candidates[key] = {
            "recommendation_id": key, "service": row["service"], "resource_id": rid,
            "issue": issue, "recommendation": ACTIONS[issue], "risk_level": risk,
            "environment": row.get("environment"), "manual_review": risk == "high",
            "business_safety": business, "performance_safety": performance,
            "estimated_monthly_savings": savings, "estimated_annual_savings": savings * 12,
            "approval_required": True, "approval_status": "pending", "evidence": row,
        }
    return prioritize(list(candidates.values()))
