def prioritize(items):
    highest = max((item["estimated_monthly_savings"] for item in items), default=0)
    for item in items:
        savings = 100 * float(item["estimated_monthly_savings"] / highest) if highest else 0
        item["priority_score"] = round(0.5 * savings + 0.3 * item["performance_safety"]
                                       + 0.2 * item["business_safety"], 2)
    return sorted(items, key=lambda r: (-r["priority_score"], r["recommendation_id"]))
