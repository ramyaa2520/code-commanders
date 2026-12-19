"""In-process services use date and Decimal. Serialize only at the report boundary."""
import operator
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Annotated, TypedDict


class ExecutionLog(TypedDict):
    agent: str
    start_time: str
    end_time: str
    duration_ms: float
    status: str
    error: str | None
    findings_count: int


class AnalysisState(TypedDict, total=False):
    run_id: str
    resources: list[dict]
    metrics: list[dict]
    billing_records: list[dict]
    budget: Decimal
    monitoring_results: dict
    billing_results: dict
    forecasting_results: dict
    optimization_results: list[dict]
    prioritized_recommendations: list[dict]
    total_estimated_monthly_savings: Decimal | None
    total_estimated_annual_savings: Decimal | None
    executive_summary: str
    explanations: dict[str, str]
    agent_execution_logs: Annotated[list[ExecutionLog], operator.add]
    errors: Annotated[list[dict[str, str]], operator.add]
    execution_status: str
    explanation_source: str
    fallback_reason: str | None


Agent = Callable[[AnalysisState], AnalysisState]


def encode_value(value):
    """Use the same conversion for agent validation and the final JSON report."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Unsupported report type {type(value).__name__}")
