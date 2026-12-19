"""Transactional import of the provided snapshot. No expected labels are read."""
import argparse
import csv
import os
from decimal import Decimal
from pathlib import Path

from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

from .connection import DATA, connect


def create_database():
    name = conninfo_to_dict(os.environ["DATABASE_URL"])["dbname"]
    with connect(dbname="postgres", autocommit=True) as db:
        if not db.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone():
            db.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def load(db, table, keys, records):
    # Stage input before merging. Duplicate input keys abort the transaction.
    db.execute(f"CREATE TEMP TABLE stage (LIKE {table} INCLUDING ALL) ON COMMIT DROP")
    with db.cursor() as cur, cur.copy("COPY stage FROM STDIN") as writer:
        for record in records:
            writer.write_row(record)
    columns = [c.name for c in db.execute("SELECT * FROM stage LIMIT 0").description]
    values = ", ".join(f"{c}=excluded.{c}" for c in columns if c not in keys)
    db.execute(f"INSERT INTO {table} SELECT * FROM stage ON CONFLICT ({','.join(keys)}) "
               f"DO UPDATE SET {values}")
    if db.execute(f"SELECT (SELECT count(*) FROM {table}) > (SELECT count(*) FROM stage) AS extra").fetchone()["extra"]:
        raise ValueError(f"Unexpected existing rows in {table}. Use a fresh demo database.")
    db.execute("DROP TABLE pg_temp.stage")


def import_data(include_public=True):
    synthetic = DATA / "synthetic"
    with connect() as db:
        db.execute(Path(__file__).with_name("schema.sql").read_text())
        for table in ("resources", "resource_metrics", "billing_records"):
            keys = ["resource_id"] if table == "resources" else ["day", "resource_id"]
            columns = [c.name for c in db.execute(f"SELECT * FROM {table} LIMIT 0").description]
            load(db, table, keys, ([row[c] or None for c in columns]
                                   for row in rows(synthetic / f"{table}.csv")))
        expected = {r["day"]: Decimal(r["cost_usd"]) for r in rows(synthetic / "daily_costs.csv")}
        actual = {str(r["day"]): r["cost_usd"] for r in db.execute("SELECT * FROM daily_costs")}
        if not actual or actual != expected:
            raise ValueError("Billing totals disagree with daily_costs.csv")
        if db.execute("""SELECT 1 FROM billing_records FULL JOIN resource_metrics
                         USING(day, resource_id) WHERE cost_usd IS NULL OR
                         resource_metrics.day IS NULL LIMIT 1""").fetchone():
            raise ValueError("Billing and metric keys differ")
        if include_public:
            raw = DATA / "raw"
            load(db, "cloudwise_public.focus_billing", ["sample_row"],
                 ((i, r["ProviderName"], r["ServiceName"], r["ChargePeriodStart"],
                   r["BillingCurrency"], r["BilledCost"])
                  for i, r in enumerate(rows(raw / "focus.csv"), 1)))
            load(db, "cloudwise_public.cloudwatch_metrics", ["series", "observed_at"],
                 ((path.stem, r["timestamp"], r["value"])
                  for path in sorted(raw.glob("*cpu_utilization*.csv")) for r in rows(path)))
    print(f"Imported and verified {len(actual)} simulation days. Public samples: {include_public}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--create-db", action="store_true")
    parser.add_argument("--synthetic-only", action="store_true")
    args = parser.parse_args()
    if args.create_db:
        create_database()
    import_data(not args.synthetic_only)
