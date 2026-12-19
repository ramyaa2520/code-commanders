from collections import defaultdict
from decimal import Decimal


def calculate_total_cost(billing):
    return sum((r["cost_usd"] for r in billing), Decimal(0))


def group_costs(billing, key, field="cost_usd"):
    totals = defaultdict(Decimal)
    for row in billing:
        totals[key(row)] += row[field]
    return dict(sorted(totals.items()))


def calculate_service_costs(billing, resources):
    services = {r["resource_id"]: r["service"] for r in resources}
    return group_costs(billing, lambda r: services[r["resource_id"]])


def calculate_budget_status(cost, budget):
    return {"budget": budget, "budget_utilization_pct": round(100 * cost / budget, 2),
            "over_budget_usd": max(0, cost - budget)}
