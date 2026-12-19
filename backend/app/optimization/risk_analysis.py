def assess(row):
    business = {"dev": 100, "test": 65, "prod": 10}.get(row.get("environment"), 10)
    performance = {"idle": 95, "oversized": 70, "unused_storage": 85}.get(row["issue"], 0)
    if business <= 10 or performance == 0 or row.get("critical"):
        return "high", performance, min(business, 10)
    risk = "medium" if business < 100 or performance < 90 else "low"
    return risk, performance, business
