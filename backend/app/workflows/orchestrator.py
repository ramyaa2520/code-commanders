"""FastAPI integration from a synchronous handler (use a thread pool for async).

    from app.database.queries import snapshot
    from app.workflows.orchestrator import run_cloud_analysis
    report = run_cloud_analysis(*snapshot(), budget, run_id=run_id)

The caller owns authentication, run storage and input schema validation.
No FastAPI, database or environment setup is required for CSV inputs.
"""
import json
import math
from datetime import date
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from .graph import build_graph
from .state import Agent, encode_value


def _number(value, field):
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"Invalid {field}") from None
    if not number.is_finite() or not math.isfinite(float(number)):
        raise ValueError(f"Invalid {field}")
    return number


def _record(raw):
    row = dict(raw)
    if isinstance(row.get("day"), str):
        row["day"] = date.fromisoformat(row["day"])
    if isinstance(row.get("critical"), str):
        flag = row["critical"].strip().lower()
        if flag not in {"true", "false", "1", "0"}:
            raise ValueError("Invalid critical flag")
        row["critical"] = flag in {"true", "1"}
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
                number = _number(value, field)
                if field in ("cpu_pct", "memory_pct") and not 0 <= number <= 100:
                    raise ValueError(f"Invalid {field}")
                if field in ("network_mb", "storage_used_gb", "nominal_monthly_usd") and number < 0:
                    raise ValueError(f"Invalid {field}")
                row[field] = number
    return row


def _validate_snapshot(resources, metrics, billing):
    """Apply the database's uniqueness and accounting checks to CSV inputs too."""
    ids = {r.get("resource_id") for r in resources}
    if len(ids) != len(resources) or not all(ids):
        raise ValueError("Missing or duplicate resource_id")
    for rows in (metrics, billing):
        seen = set()
        for row in rows:
            key = (row.get("resource_id"), row.get("day"))
            if key[0] not in ids or type(key[1]) is not date or key in seen:
                raise ValueError("Invalid or duplicate resource/day record")
            seen.add(key)
    for row in billing:
        if (any(row.get(k) is None for k in ("cost_usd", "base_usd", "usage_usd"))
                or row["cost_usd"] != row["base_usd"] + row["usage_usd"]):
            raise ValueError("Billing total must equal base plus usage")


def run_cloud_analysis(resources, metrics, billing_records, budget, run_id=None, *,
                       billing_agent: Agent | None = None,
                       forecasting_agent: Agent | None = None,
                       optimization_agent: Agent | None = None) -> dict:
    """Accept snapshot or csv.DictReader rows for the daily simulation.

    Invalid row values or duplicate keys raise ValueError before execution.
    The simulation expects one charge per resource per day. Coverage gaps
    and adapter failures produce an incomplete report with diagnostics.
    """
    budget = _number(budget, "budget")
    if budget <= 0:
        raise ValueError("Budget must be positive and finite")
    resources = [_record(row) for row in resources]
    optional = dict(cpu_pct=None, memory_pct=None, network_mb=None, storage_used_gb=None)
    metrics = [{**optional, **_record(row)} for row in metrics]
    billing_records = [_record(row) for row in billing_records]
    _validate_snapshot(resources, metrics, billing_records)
    graph = build_graph(billing_agent=billing_agent, forecasting_agent=forecasting_agent,
                        optimization_agent=optimization_agent)
    state = graph.invoke({
        "run_id": str(run_id) if run_id is not None else str(uuid4()),
        "resources": resources, "metrics": metrics, "billing_records": billing_records,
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
    return json.loads(json.dumps(report, default=encode_value, allow_nan=False))
