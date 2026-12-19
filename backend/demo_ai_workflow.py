"""Run from backend with python demo_ai_workflow.py. PostgreSQL is optional."""
import csv
import os
from pathlib import Path

from dotenv import load_dotenv

from app.workflows.orchestrator import run_cloud_analysis

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / "datasets" / "synthetic"


def load_inputs():
    def read(name):
        with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))
    return read("resources.csv"), read("resource_metrics.csv"), read("billing_records.csv")


def main():
    load_dotenv(ROOT / ".env", interpolate=False)
    report = run_cloud_analysis(*load_inputs(), os.getenv("MONTHLY_BUDGET_USD", "3000"))
    print("CloudWise simulation", report["run_id"], report["status"])
    for log in report["agent_execution_logs"]:
        print(log["agent"], log["start_time"], "to", log["end_time"], log["status"],
              log["duration_ms"], "ms,", log["findings_count"], "findings", log["error"] or "")
    if report["monitoring_results"]:
        print("Resource findings", report["monitoring_results"]["issue_counts"])
        for r in report["monitoring_results"]["findings"]:
            print(r["resource_id"], r["issue"], r["severity"],
                  "mean CPU %", r["average_cpu"], "unattached days", r["unattached_days"])
    if report["billing_results"]:
        costs = report["billing_results"]
        print("Billing USD", costs["summary"]["last_30_days_cost"], "over the last 30 days",
              costs["summary"]["service_costs"])
        print("Spending spikes", costs["anomalies"])
    if report["forecasting_results"]:
        forecast = report["forecasting_results"]
        print("Forecast USD for 7 and 30 days", forecast["next_7_days_usd"],
              forecast["next_30_days_usd"], forecast["evaluation"])
    for rec in report["recommendations"]:
        print(rec["recommendation_id"], rec["recommendation"], rec["risk_level"],
              rec["priority_score"], rec["approval_status"], rec["estimated_monthly_savings"], "USD/month")
    print("Potential savings USD per month and year", report["total_estimated_monthly_savings"],
          report["total_estimated_annual_savings"])
    print(report["explanation_source"], report["fallback_reason"] or "")
    print(report["executive_summary"])
    for section, text in report["explanations"].items():
        if section != "executive_summary":
            print(text)
    if report["errors"]:
        print(report["errors"])
        raise SystemExit(1)


if __name__ == "__main__":
    main()
