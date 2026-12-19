from dataclasses import dataclass


@dataclass(frozen=True)
class Thresholds:
    idle_cpu: float = 5
    idle_network: float = 10
    oversized_cpu: float = 20
    oversized_memory: float = 30
    high_cpu: float = 85
    unattached_days: int = 7


def classify(row, rules=Thresholds()):
    if row["service"] == "EBS" and row["state"] == "unattached":
        if row["unattached_days"] is None:
            return "insufficient_data"
        if row["unattached_days"] >= rules.unattached_days:
            return "unused_storage"
    if row["service"] not in ("EC2", "RDS") or row["state"] != "running":
        return None
    cpu, memory, network = row["average_cpu"], row["average_memory"], row["average_network_mb"]
    if cpu is None:
        return "insufficient_data"
    if cpu > rules.high_cpu:
        return "high_cpu"
    if row["service"] == "EC2" and cpu < rules.idle_cpu:
        if network is None:
            return "insufficient_data"
        if network < rules.idle_network:
            return "idle"
    if memory is None:
        return "insufficient_data"
    if cpu < rules.oversized_cpu and memory < rules.oversized_memory:
        return "oversized"
    return None
