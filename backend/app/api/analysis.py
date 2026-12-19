from fastapi import Depends, HTTPException

from ..billing.billing_service import analyze_billing
from ..database.connection import BUDGET
from ..database.queries import snapshot
from ..monitoring.monitoring_service import run_monitoring
from ..optimization.recommendations import recommend


def inputs():
    resources, metrics, billing = snapshot()
    if not billing or not resources:
        raise HTTPException(503, "Import the simulation dataset first")
    return resources, metrics, billing


def costs(data=Depends(inputs)):
    resources, _, billing = data
    return analyze_billing(resources, billing, BUDGET)


def inventory(data=Depends(inputs), result=Depends(costs)):
    resources, metrics, _ = data
    rows = run_monitoring(resources, metrics)
    for row in rows:
        row["monthly_cost"] = result["costs"].get(row["resource_id"])
    return rows


def analysis(result=Depends(costs), rows=Depends(inventory)):
    return {**result, "inventory": rows,
            "recommendations": recommend(rows, result["anomalies"], result["base"])}
