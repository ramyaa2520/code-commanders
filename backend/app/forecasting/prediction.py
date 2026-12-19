from datetime import timedelta
from statistics import mean, median

from sklearn.linear_model import LinearRegression

from .evaluation import evaluate


def predict(history, days):
    start = history[0]["day"]
    costs = [float(row["cost_usd"]) for row in history]
    center = median(costs)
    ceiling = center + 4.5 * median(abs(cost - center) for cost in costs)
    # Fit typical spending. Never cap the holdout observations used for scoring.
    costs = [min(x, ceiling) for x in costs]

    def features(i):
        weekday = (start + timedelta(days=i)).weekday()
        return [i, mean(costs[i-7:i]), *(int(weekday == d) for d in range(6))]

    model = LinearRegression().fit([features(i) for i in range(7, len(costs))], costs[7:])
    for _ in range(days):
        value = float(model.predict([features(len(costs))])[0])
        costs.append(max(0, value))
    return [round(x, 2) for x in costs[-days:]]


def forecast_expenses(daily_costs, days, budget):
    if len(daily_costs) < 35 or any(
        b["day"] - a["day"] != timedelta(days=1) for a, b in zip(daily_costs, daily_costs[1:])
    ):
        raise ValueError("Forecast requires at least 35 consecutive days")
    actual = [float(r["cost_usd"]) for r in daily_costs[-14:]]
    score = evaluate(actual, predict(daily_costs[:-14], 14))
    values = predict(daily_costs, 30)
    end = daily_costs[-1]["day"]
    series = [{"day": end + timedelta(days=i), "cost_usd": cost}
              for i, cost in enumerate(values, start=1)]
    return {"model": "LinearRegression", "as_of": end, "currency": "USD",
            "evaluation": score, "days": days, "predictions": series[:days],
            "total_usd": round(sum(values[:days]), 2), "next_7_days_usd": round(sum(values[:7]), 2),
            "next_30_days_usd": round(sum(values), 2), "monthly_budget_usd": budget,
            "expected_overrun_usd": round(max(0, sum(values) - float(budget)), 2)}
