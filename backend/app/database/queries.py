from .connection import connect


def snapshot():
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        db.execute("SET LOCAL search_path TO cloudwise_demo")
        resources = db.execute("SELECT * FROM resources ORDER BY resource_id").fetchall()
        metrics = db.execute("SELECT * FROM resource_metrics ORDER BY day, resource_id").fetchall()
        billing = db.execute("SELECT * FROM billing_records ORDER BY day, resource_id").fetchall()
        return resources, metrics, billing


def public_billing():
    with connect() as db:
        return db.execute("""
            SELECT charge_start::date AS day, service, currency, sum(billed_cost) AS amount
            FROM cloudwise_public.focus_billing WHERE provider='AWS'
            GROUP BY 1,2,3 ORDER BY 1,2,3
        """).fetchall()


def public_cpu(series):
    with connect() as db:
        return db.execute("""
            SELECT series AS resource_id, observed_at AS day, cpu_pct
            FROM cloudwise_public.cloudwatch_metrics WHERE series=%s ORDER BY observed_at
        """, (series,)).fetchall()
