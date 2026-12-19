import psycopg
from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import billing, resources
from .api.analysis import analysis
from .database.connection import connect

app = FastAPI(title="CloudWise AI | Simulation", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET"], expose_headers=["X-Data-Source"])
router = APIRouter()
router.include_router(resources.router)
router.include_router(billing.router)


@app.middleware("http")
async def provenance(request, call_next):
    response = await call_next(request)
    response.headers["X-Data-Source"] = "public-sample" if "/public/" in request.url.path else "simulation"
    return response


@app.exception_handler(psycopg.Error)
def unavailable(request, exc):
    return JSONResponse({"detail": "Check PostgreSQL connectivity and dataset import"}, status_code=503)


@router.get("/health")
def health():
    with connect() as db:
        db.execute("SELECT 1 FROM cloudwise_demo.resources LIMIT 1")
    return {"status": "ok", "database": "connected", "mode": "simulation"}


@router.get("/dashboard/summary")
def dashboard(data=Depends(analysis)):
    inventory = data["inventory"]
    return {**data["summary"], "resource_count": len(inventory),
            "idle_count": sum(r["issue"] == "idle" for r in inventory),
            "anomaly_count": len(data["anomalies"]),
            "spend": data["summary"]["last_30_days_cost"],
            "savings": sum(r["estimated_monthly_savings"] for r in data["recommendations"])}


@router.get("/alerts")
def alerts(data=Depends(analysis)):
    return data["anomalies"] + [r for r in data["inventory"] if r["issue"]]


@router.get("/recommendations")
def recommendations(data=Depends(analysis)):
    return data["recommendations"]


app.include_router(router)
app.include_router(router, prefix="/api/v1", include_in_schema=False)
