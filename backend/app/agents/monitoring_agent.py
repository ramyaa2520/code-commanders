from collections import Counter

from ..monitoring.monitoring_service import run_monitoring
from ..workflows.state import AnalysisState


def monitoring_agent(state: AnalysisState) -> AnalysisState:
    """Expose the original rows as evidence, including averages, severity and as_of."""
    if not state["resources"]:
        raise ValueError("Resource inventory is empty")
    inventory = run_monitoring(state["resources"], state["metrics"])
    findings = [row for row in inventory if row["issue"] not in (None, "insufficient_data")]
    incomplete = [row["resource_id"] for row in inventory if row["issue"] == "insufficient_data"]
    return {"monitoring_results": {
        "inventory": inventory,
        "findings": findings,
        "issue_counts": dict(Counter(row["issue"] for row in findings)),
        "insufficient_data": incomplete,
    }}
