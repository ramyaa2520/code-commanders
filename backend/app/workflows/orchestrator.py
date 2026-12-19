"""FastAPI integration from a synchronous handler (use a thread pool for async).

    from app.database.queries import snapshot
    from app.workflows.orchestrator import run_cloud_analysis
    report = run_cloud_analysis(*snapshot(), budget, run_id=run_id)

The caller owns authentication, run storage and input schema validation.
No FastAPI, database or environment setup is required for CSV inputs.
"""
import json
from datetime import date
from decimal import Decimal
from uuid import uuid4

from .graph import build_graph
from .state import Agent


def _record(raw):
    row = dict(raw)
    if isinstance(row.get("day"), str):
        row["day"] = date.fromisoformat(row["day"])
    for field in ("capacity_gb", "unattached_days", "cpu_pct", "memory_pct",
                  "network_mb", "storage_used_gb", "nominal_monthly_usd",
                  "cost_usd", "usage_usd", "base_usd"):
        if field in row:
            value = row[field]
            if value in (None, ""):
                row[field] = None
            elif field in ("capacity_gb", "unattached_days"):
                row[field] = int(value)
            else:
                number = Decimal(str(value))
                if not number.is_finite():
                    raise ValueError(f"Invalid {field}")
                row[field] = number
    return row


def _encode(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Unsupported report type {type(value).__name__}")


def run_cloud_analysis(resources, metrics, billing_records, budget, run_id=None, *,
                       billing_agent: Agent | None = None,
                       forecasting_agent: Agent | None = None,
                       optimization_agent: Agent | None = None) -> dict:
    """Accept snapshot rows or csv.DictReader rows. Return a strict JSON-compatible dict."""
    budget = Decimal(str(budget))
    if not budget.is_finite() or budget <= 0:
        raise ValueError("Budget must be positive and finite")
    graph = build_graph(billing_agent=billing_agent, forecasting_agent=forecasting_agent,
                        optimization_agent=optimization_agent)
    state = graph.invoke({
        "run_id": str(run_id) if run_id is not None else str(uuid4()),
        "resources": [_record(row) for row in resources],
        "metrics": [_record(row) for row in metrics],
        "billing_records": [_record(row) for row in billing_records],
        "budget": budget, "execution_status": "running",
        "agent_execution_logs": [], "errors": [],
    })
    report = {key: state.get(key) for key in (
        "run_id", "monitoring_results", "billing_results", "forecasting_results",
        "total_estimated_monthly_savings", "total_estimated_annual_savings",
        "executive_summary", "explanations", "explanation_source", "fallback_reason", "errors",
    )}
    report["status"] = state.get("execution_status", "failed")
    if report["status"] == "running":
        report["status"] = "failed"
    report["recommendations"] = state.get("prioritized_recommendations", [])
    report["agent_execution_logs"] = sorted(state["agent_execution_logs"], key=lambda x: x["start_time"])
    return json.loads(json.dumps(report, default=_encode, allow_nan=False))
