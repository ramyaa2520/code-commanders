from fastapi import APIRouter, Depends, HTTPException

from .analysis import inputs, inventory
from ..database.queries import public_cpu
from ..monitoring.anomaly_detection import detect_cpu_anomalies

router = APIRouter(tags=["Monitoring"])


@router.get("/resources")
@router.get("/resources/utilization")
def resources(rows=Depends(inventory)):
    return rows


@router.get("/resources/idle")
def idle(rows=Depends(inventory)):
    return [r for r in rows if r["issue"] == "idle"]


@router.get("/resources/oversized")
def oversized(rows=Depends(inventory)):
    return [r for r in rows if r["issue"] == "oversized"]


@router.get("/resources/unused-storage")
def unused_storage(rows=Depends(inventory)):
    return [r for r in rows if r["issue"] == "unused_storage"]


@router.get("/resources/high-cpu")
def high_cpu(rows=Depends(inventory)):
    return [r for r in rows if r["issue"] == "high_cpu"]


@router.get("/resources/cpu-anomalies")
def cpu_anomalies(data=Depends(inputs)):
    return detect_cpu_anomalies(data[1])


@router.get("/public/cloudwatch/{series}")
def cloudwatch(series: str):
    rows = public_cpu(series)
    if not rows:
        raise HTTPException(404, "Unknown public series")
    return {"source": "NAB", "samples": len(rows), "anomalies": detect_cpu_anomalies(rows)}
