from collections import defaultdict

import numpy as np
from sklearn.ensemble import IsolationForest


def detect_cpu_anomalies(metrics):
    """Compare level and change relative to each resource's own CPU history."""
    groups = defaultdict(list)
    for m in metrics:
        if m["cpu_pct"] is not None:
            groups[m["resource_id"]].append(m)
    rows, features = [], []
    for group in groups.values():
        if len(group) < 14:
            continue
        group.sort(key=lambda m: m["day"])
        values = np.array([float(m["cpu_pct"]) for m in group])
        scale = max(values.std(), 0.1)
        levels = (values - values.mean()) / scale
        changes = np.diff(levels, prepend=levels[0])
        features.extend(zip(levels, changes))
        rows.extend(group)
    if not rows:
        return []
    model = IsolationForest(random_state=42, contamination=0.01).fit(features)
    scores = model.decision_function(features)
    return [{"resource_id": m["resource_id"], "day": m["day"], "cpu_pct": m["cpu_pct"],
             "score": round(float(-score), 5)}
            for m, score in zip(rows, scores) if score < 0]
