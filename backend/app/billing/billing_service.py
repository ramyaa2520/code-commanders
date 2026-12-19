from collections import defaultdict
from datetime import timedelta
from statistics import median

from .cost_analysis import (calculate_budget_status, calculate_service_costs,
                            calculate_total_cost, group_costs)
from .spending_anomalies import detect_cost_anomalies


def analyze_billing(resources, billing, budget):
    daily = group_costs(billing, lambda r: r["day"])
    history = [{"day": day, "cost_usd": amount} for day, amount in daily.items()]
    end = max(daily)
    cutoff = end - timedelta(days=30)
    recent = [r for r in billing if r["day"] > cutoff]
    total = calculate_total_cost(recent)
    previous = calculate_total_cost(r for r in billing if cutoff - timedelta(days=30) < r["day"] <= cutoff)
    services = calculate_service_costs(recent, resources)
    costs = group_costs(recent, lambda r: r["resource_id"])
    base = group_costs(recent, lambda r: r["resource_id"], "base_usd")
    summary = {
        "mode": "simulation", "currency": "USD", "as_of": end, "total_cost": sum(daily.values()),
        "last_30_days_cost": total, "previous_30_days_cost": previous,
        "change_pct": round(100 * (total - previous) / previous, 2) if previous else None,
        "service_costs": services, "highest_cost_service": max(services, key=services.get),
        "monthly_costs": group_costs(billing, lambda r: r["day"].strftime("%Y-%m")),
        "top_resources": [{"resource_id": rid, "amount": costs[rid]}
                          for rid in sorted(costs, key=costs.get, reverse=True)[:10]],
        **calculate_budget_status(total, budget),
    }
    # Attribute each flagged day to the service with the largest excess over its median.
    lookup = {r["resource_id"]: r["service"] for r in resources}
    by_service = defaultdict(lambda: defaultdict(int))
    for r in billing:
        by_service[lookup[r["resource_id"]]][r["day"]] += r["cost_usd"]
    typical = {s: median(series.values()) for s, series in by_service.items()}
    anomalies = []
    for row in detect_cost_anomalies(history):
        service = max(by_service, key=lambda s: by_service[s][row["day"]] - typical[s])
        anomalies.append({**row, "service": service, "issue": "spending_spike",
                          "service_cost_usd": by_service[service][row["day"]]})
    return dict(summary=summary, history=history, anomalies=anomalies, costs=costs, base=base)
