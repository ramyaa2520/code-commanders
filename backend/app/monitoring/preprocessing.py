from collections import defaultdict
from datetime import timedelta
from statistics import mean


def summarize(resources, metrics):
    """Seven calendar days ending at the dataset horizon, never the machine clock."""
    end = max((m["day"] for m in metrics), default=None)
    by_resource = defaultdict(dict)
    for m in metrics:
        if m["day"] > end - timedelta(days=7):
            by_resource[m["resource_id"]][m["day"]] = m

    for resource in resources:
        week = by_resource[resource["resource_id"]].values()

        def average(column):
            values = [float(m[column]) for m in week if m[column] is not None]
            return mean(values) if len(values) == 7 else None

        yield {**resource, "as_of": end, "average_cpu": average("cpu_pct"),
               "average_memory": average("memory_pct"), "average_network_mb": average("network_mb"),
               "average_storage_gb": average("storage_used_gb")}
