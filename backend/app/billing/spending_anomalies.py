from statistics import median

from sklearn.ensemble import IsolationForest


def detect_cost_anomalies(daily_costs):
    """Report unusually large increases only, filtering ordinary weekday variation."""
    if len(daily_costs) < 14:
        return []
    amounts = [float(r["cost_usd"]) for r in daily_costs]
    center = median(amounts)
    mad = median(abs(x - center) for x in amounts)
    features = [[x] for x in amounts]
    flags = IsolationForest(random_state=42).fit_predict(features)
    return [row for row, x, flag in zip(daily_costs, amounts, flags)
            if flag == -1 and x > center + 4.5 * mad]
