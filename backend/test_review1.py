import csv
import json
import unittest
from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient

from app.database.connection import DATA, connect
from app.main import app
from app.monitoring.monitoring_service import run_monitoring
from app.optimization.recommendations import recommend

FIXTURES = DATA / "synthetic"


def labels(name):
    with (FIXTURES / name).open(newline="") as file:
        return list(csv.DictReader(file))


class ReviewOne(unittest.TestCase):
    client = TestClient(app)

    def get(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, response.text[:250])
        self.assertEqual(response.headers["X-Data-Source"],
                         "public-sample" if path.startswith("/public/") else "simulation")
        return response.json()

    def test_database(self):
        self.assertEqual(self.get("/health")["database"], "connected")
        with connect() as db:
            for table in ("billing_records", "resource_metrics"):
                self.assertEqual(db.execute(f"SELECT count(*) n FROM cloudwise_demo.{table}").fetchone()["n"], 4500)

    def test_detection(self):
        inventory = self.get("/resources")
        self.assertEqual(len(inventory), 50)
        expected = {(r["resource_id"], r["issue"]) for r in labels("expected_findings.csv")}
        self.assertEqual({(r["resource_id"], r["issue"]) for r in inventory if r["issue"]}, expected)
        for issue in ("idle", "oversized", "unused_storage", "high_cpu"):
            ids = {r["resource_id"] for r in self.get("/resources/" + issue.replace("_", "-"))}
            self.assertEqual(ids, {rid for rid, value in expected if value == issue})
        self.assertEqual(inventory, self.get("/resources/utilization"))
        self.assertTrue(self.get("/resources/cpu-anomalies"))

    def test_missing_cpu(self):
        resources = [dict(resource_id="a", service="EC2", state="running")]
        metrics = [dict(resource_id="a", day=date.today() - timedelta(days=i),
                        cpu_pct=None if i == 3 else 1, network_mb=0, memory_pct=1,
                        storage_used_gb=None) for i in range(7)]
        self.assertEqual(run_monitoring(resources, metrics)[0]["issue"], "insufficient_data")

    def test_billing(self):
        reference = json.loads((FIXTURES / "dashboard.json").read_text())
        summary = self.get("/billing/summary")
        self.assertEqual(summary["service_costs"], reference["services"])
        self.assertEqual(summary["last_30_days_cost"], reference["last_30_days_usd"])
        self.assertEqual({r["service"]: r["amount"] for r in self.get("/billing/services")},
                         reference["services"])
        self.assertEqual([[r["day"], r["cost_usd"]] for r in self.get("/billing/history")],
                         reference["daily_costs"])
        expected = {(r["day"], r["service"]) for r in labels("expected_spikes.csv")}
        self.assertEqual({(r["day"], r["service"]) for r in self.get("/billing/anomalies")}, expected)
        self.assertTrue(self.get("/alerts"))

    def test_forecast(self):
        short = self.get("/forecast?days=7")
        long = self.get("/api/v1/forecast?days=30")
        self.assertEqual(len(long["predictions"]), 30)
        self.assertEqual(short["predictions"], long["predictions"][:7])
        self.assertEqual(long["evaluation"]["test_days"], 14)
        self.assertGreaterEqual(long["evaluation"]["mae_usd"], 0)
        self.assertEqual(self.client.get("/forecast?days=0").status_code, 422)

    def test_recommendations(self):
        rows = self.get("/recommendations")
        dashboard = self.get("/api/v1/dashboard/summary")
        self.assertAlmostEqual(dashboard["savings"], sum(r["estimated_monthly_savings"] for r in rows))
        scores = [r["priority_score"] for r in rows]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(0 <= score <= 100 for score in scores))
        self.assertTrue(all(r["approval_status"] == "pending" for r in rows))
        self.assertEqual(len({r["recommendation_id"] for r in rows}), len(rows))
        row = dict(resource_id="a", service="EC2", issue="idle", environment="prod")
        result = recommend([row, row], [], {"a": Decimal("30")})
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0]["manual_review"])
        self.assertEqual(result[0]["estimated_annual_savings"], 360)

    def test_service_spike_has_no_resource_environment(self):
        event = dict(day=date(2026, 1, 1), service="S3", issue="spending_spike")
        result = recommend([], [event], {})[0]
        self.assertIsNone(result["resource_id"])
        self.assertTrue(result["manual_review"])
        self.assertEqual(result["estimated_monthly_savings"], 0)

    def test_public_samples(self):
        self.assertTrue(self.get("/public/focus")["daily_services"])
        for path in (DATA / "raw").glob("*cpu_utilization*.csv"):
            result = self.get("/public/cloudwatch/" + path.stem)
            self.assertTrue(result["anomalies"])


if __name__ == "__main__":
    unittest.main()
