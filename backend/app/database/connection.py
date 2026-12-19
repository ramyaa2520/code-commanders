import os
from decimal import Decimal
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

BACKEND = Path(__file__).resolve().parents[2]
DATA = BACKEND.parent / "datasets"
load_dotenv(BACKEND / ".env", interpolate=False)
BUDGET = Decimal(os.getenv("MONTHLY_BUDGET_USD", "3000"))
if not BUDGET.is_finite() or BUDGET <= 0:
    raise ValueError("MONTHLY_BUDGET_USD must be positive")


def connect(**kwargs):
    if not os.getenv("DATABASE_URL"):
        raise psycopg.OperationalError("Configure DATABASE_URL in backend/.env")
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row,
                           connect_timeout=5, **kwargs)
