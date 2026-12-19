from .preprocessing import summarize
from .resource_detection import classify, Thresholds


def run_monitoring(resources, metrics, rules=Thresholds()):
    inventory = []
    for row in summarize(resources, metrics):
        issue = classify(row, rules)
        severity = {"high_cpu": "high", "unused_storage": "low",
                    "idle": "medium", "oversized": "medium"}.get(issue)
        inventory.append({**row, "issue": issue, "severity": severity})
    return inventory
