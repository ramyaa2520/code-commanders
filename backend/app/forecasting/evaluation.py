from statistics import mean


def evaluate(actual, predicted):
    pairs = list(zip(actual, predicted, strict=True))
    pct = [abs(a - p) / a for a, p in pairs if a > 0]
    return {"test_days": len(pairs), "mae_usd": round(mean(abs(a - p) for a, p in pairs), 2),
            "mape_pct": round(100 * mean(pct), 2) if pct else None}
