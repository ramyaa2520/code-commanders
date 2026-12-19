"""Build verified sentences locally. Only complete analyses are sent for composition."""


def options(state, recommendations, monthly):
    monitoring = state["monitoring_results"]
    billing = state["billing_results"]
    summary = billing["summary"]
    forecast = state["forecasting_results"]
    spend = summary["last_30_days_cost"]
    change = summary["change_pct"]
    counts = monitoring["issue_counts"]
    labels = {"idle": "idle", "oversized": "oversized", "high_cpu": "with high CPU",
              "unused_storage": "unattached storage volumes"}
    issues = ", ".join(f"{n} {labels.get(issue, issue)}" for issue, n in sorted(counts.items()))
    spikes = billing["anomalies"]
    manual = sum(r["manual_review"] for r in recommendations)
    choices = {
        "executive_summary": [
            f"Spending was ${spend:,.2f} over the last 30 days.",
            f"Estimated monthly savings are ${monthly:,.2f}, subject to administrator approval.",
            f"The next 30 days are forecast to cost ${forecast['next_30_days_usd']:,.2f}.",
        ],
        "resource_issues": [
            f"Monitoring found {len(monitoring['findings'])} issues across "
            f"{len(monitoring['inventory'])} resources.",
            f"Findings include {issues}." if issues else "No resource issue was detected.",
        ],
        "cost_change": [
            f"Spending changed by {change:+.2f}% versus the previous 30 days."
            if change is not None else "A percentage comparison is unavailable.",
            f"Billing flagged {len(spikes)} unusual spending days across the full history.",
        ],
        "recommendation_reasoning": [
            "Savings estimates use base charges and exclude continuing variable costs.",
            "Review dependencies, load and retention needs before making changes.",
        ],
        "business_impact": [
            f"{manual} recommendations need additional manual review.",
            "Every change requires administrator approval. No action was executed.",
        ],
    }
    if spikes:
        peak = max(spikes, key=lambda r: r["cost_usd"])
        choices["cost_change"].append(
            f"On the highest flagged day, {peak['day']}, {peak['service']} cost "
            f"${peak['service_cost_usd']:,.2f} and showed the largest increase over its median.")
    explanations = {
        "idle": "Low CPU and network activity suggest idle compute.",
        "oversized": "Low CPU and memory use suggest spare capacity.",
        "high_cpu": "High CPU indicates a performance risk.",
        "unused_storage": "Unattached storage may still incur charges.",
    }
    for issue in sorted(counts):
        if issue in explanations:
            choices["resource_issues"].append(explanations[issue])
    if recommendations:
        first = recommendations[0]
        choices["recommendation_reasoning"].append(
            f"The highest-ranked review concerns {first['resource_id'] or first['service']} "
            f"with estimated monthly savings of ${first['estimated_monthly_savings']:,.2f}.")
    return choices


def fallback(choices, reason):
    return {"explanations": {key: " ".join(lines) for key, lines in choices.items()},
            "explanation_source": "deterministic_fallback", "fallback_reason": reason}
