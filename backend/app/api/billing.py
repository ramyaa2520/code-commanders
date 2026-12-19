from fastapi import APIRouter, Depends, HTTPException

from .analysis import costs
from ..database.queries import public_billing
from ..forecasting.prediction import forecast_expenses

router = APIRouter(tags=["Costs and forecasting"])


@router.get("/billing/summary")
def summary(data=Depends(costs)):
    return data["summary"]


@router.get("/billing/history")
def history(data=Depends(costs)):
    return data["history"]


@router.get("/billing/services")
def services(data=Depends(costs)):
    total = data["summary"]["last_30_days_cost"]
    return [{"service": service, "amount": cost, "share": round(100 * cost / total, 2) if total else 0}
            for service, cost in data["summary"]["service_costs"].items()]


@router.get("/billing/anomalies")
def anomalies(data=Depends(costs)):
    return data["anomalies"]


@router.get("/forecast")
def forecast(days: int = 7, data=Depends(costs)):
    if days not in (7, 30):
        raise HTTPException(422, "Choose 7 or 30 days")
    try:
        return forecast_expenses(data["history"], days, data["summary"]["budget"])
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/public/focus")
def focus():
    return {"source": "FOCUS AWS partial sample", "daily_services": public_billing()}
