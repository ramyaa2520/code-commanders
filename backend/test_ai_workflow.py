"""Offline integration tests. All model calls use local mocks."""
import csv
import json
import os
import unittest
from datetime import datetime
from decimal import Decimal
from threading import Barrier
from unittest.mock import Mock, patch

import httpx

from app.llm.validator import validate
from app.monitoring.monitoring_service import run_monitoring
from app.workflows.graph import (billing_adapter, build_graph, forecasting_adapter,
                                 optimization_adapter)
from app.workflows.orchestrator import _record, run_cloud_analysis
from demo_ai_workflow import DATA, load_inputs

ENABLED = dict(LLM_ENABLED="true", LLM_PROVIDER="openai_compatible",
               LLM_MODEL="test-model", LLM_BASE_URL="https://example.invalid/v1",
               LLM_TIMEOUT_SECONDS="20", LLM_API_KEY="test-only")


def reply(content):
    return httpx.Response(200, request=httpx.Request("POST", ENABLED["LLM_BASE_URL"]),
                          json={"choices": [{"message": {"content": content}}]})


class AIWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = load_inputs()
        with patch.dict(os.environ, {"LLM_ENABLED": "false"}), patch("httpx.post") as post:
            cls.reference = run_cloud_analysis(*cls.inputs, 3000, run_id="reference")
            post.assert_not_called()

    def setUp(self):
        env = patch.dict(os.environ, {"LLM_ENABLED": "false"})
        env.start()
        self.addCleanup(env.stop)

    def analyze(self, **kwargs):
        return run_cloud_analysis(*self.inputs, Decimal(3000), **kwargs)

    def assert_values_preserved(self, result):
        for field in ("billing_results", "forecasting_results", "recommendations",
                      "total_estimated_monthly_savings", "total_estimated_annual_savings"):
            self.assertEqual(result[field], self.reference[field])

    def test_graph_and_join(self):
        graph = build_graph()
        names = {"monitoring_agent", "billing_agent", "forecasting_agent",
                 "optimization_agent", "coordinator_agent"}
        self.assertEqual(set(graph.get_graph().nodes) - {"__start__", "__end__"}, names)
        report = self.reference
        self.assertEqual(report["run_id"], "reference")
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["explanation_source"], "deterministic_fallback")
        self.assertEqual(json.loads(json.dumps(report, allow_nan=False)), report)
        self.assertEqual(len(report["agent_execution_logs"]), 5)
        logs = {log["agent"]: log for log in report["agent_execution_logs"]}
        self.assertEqual(set(logs), names)
        for name, log in logs.items():
            self.assertEqual(log["status"], "completed")
            self.assertGreaterEqual(log["duration_ms"], 0)
            self.assertGreaterEqual(datetime.fromisoformat(log["end_time"]),
                                    datetime.fromisoformat(log["start_time"]))
            if name not in ("optimization_agent", "coordinator_agent"):
                self.assertLessEqual(log["end_time"], logs["optimization_agent"]["start_time"])
        self.assertLessEqual(logs["optimization_agent"]["end_time"], logs["coordinator_agent"]["start_time"])
        self.assertEqual(logs["monitoring_agent"]["findings_count"], 13)

    def test_parallel_adapters_and_deduplication(self):
        ready = Barrier(2, timeout=10)

        def billing(state):
            ready.wait()
            return billing_adapter(state)

        def forecasting(state):
            ready.wait()
            return forecasting_adapter(state)

        def duplicate(state):
            self.assertEqual(len(state["forecasting_results"]["predictions"]), 30)
            update = optimization_adapter(state)
            rows = update["optimization_results"]
            rows.extend([rows[0], {**rows[0], "recommendation_id": "alternate-id"}, rows[-1]])
            return update

        report = self.analyze(billing_agent=billing, forecasting_agent=forecasting,
                              optimization_agent=duplicate)
        self.assertEqual(report["status"], "completed")
        self.assert_values_preserved(report)
        self.assertAlmostEqual(report["total_estimated_monthly_savings"],
                               sum(r["estimated_monthly_savings"] for r in report["recommendations"]))
        self.assertAlmostEqual(report["total_estimated_annual_savings"],
                               report["total_estimated_monthly_savings"] * 12)

    def test_review_one_evidence(self):
        resources, metrics, _ = self.inputs
        original = run_monitoring(list(map(_record, resources)), list(map(_record, metrics)))
        result = self.reference["monitoring_results"]
        self.assertEqual([(r["resource_id"], r["issue"], r["average_cpu"], r["severity"])
                          for r in result["inventory"]],
                         [(r["resource_id"], r["issue"], r["average_cpu"], r["severity"])
                          for r in original])
        with (DATA / "expected_findings.csv").open(newline="") as f:
            expected = {(r["resource_id"], r["issue"]) for r in csv.DictReader(f)}
        self.assertEqual(len(result["findings"]), 13)
        self.assertEqual(expected, {(r["resource_id"], r["issue"]) for r in result["findings"]})
        with (DATA / "expected_spikes.csv").open(newline="") as f:
            spikes = {(r["day"], r["service"]) for r in csv.DictReader(f)}
        self.assertEqual(spikes, {(r["day"], r["service"])
                                  for r in self.reference["billing_results"]["anomalies"]})

    def test_partial_failure_keeps_logs_and_blocks_optimization(self):
        optimizer = Mock()
        report = self.analyze(billing_agent=lambda state: {}, forecasting_agent=lambda state: {},
                              optimization_agent=optimizer)
        optimizer.assert_not_called()
        self.assertEqual(report["status"], "incomplete")
        self.assertIsNone(report["total_estimated_monthly_savings"])
        self.assertEqual(report["recommendations"], [])
        self.assertEqual(len(report["agent_execution_logs"]), 5)
        failed = {r["agent"] for r in report["agent_execution_logs"] if r["status"] == "failed"}
        self.assertEqual(failed, {"billing_agent", "forecasting_agent"})
        self.assertTrue(failed <= {error["agent"] for error in report["errors"]})

    def test_missing_metrics(self):
        resources, _, bills = self.inputs
        report = run_cloud_analysis(resources, [], bills, 3000)
        self.assertEqual(report["status"], "incomplete")
        self.assertTrue(report["monitoring_results"]["insufficient_data"])
        self.assertNotIn("idle", report["monitoring_results"]["issue_counts"])

    def test_incomplete_optimization_does_not_report_zero_savings(self):
        report = self.analyze(optimization_agent=lambda state: {"optimization_results": []})
        self.assertEqual(report["status"], "incomplete")
        self.assertIsNone(report["total_estimated_monthly_savings"])
        self.assertTrue(report["errors"])

    def test_duplicate_or_inconsistent_bills_cannot_inflate_savings(self):
        resources, metrics, bills = self.inputs
        for bad in (bills + [bills[-1]], [*bills[:-1], {**bills[-1], "cost_usd": "9000"}]):
            with self.assertRaises(ValueError):
                run_cloud_analysis(resources, metrics, bad, 3000)

    def test_missing_or_stale_evidence(self):
        resources, metrics, bills = self.inputs
        stale = [m for m in metrics if m["day"] < bills[-1]["day"]]
        for samples, charges in ((stale, bills), (metrics, bills[1:])):
            optimizer = Mock()
            report = run_cloud_analysis(resources, samples, charges, 3000, optimization_agent=optimizer)
            optimizer.assert_not_called()
            self.assertEqual(report["status"], "incomplete")
            self.assertIsNone(report["total_estimated_monthly_savings"])
            self.assertEqual(report["recommendations"], [])

    def test_omitted_metric_column_is_unknown_and_not_zero(self):
        resources, metrics, bills = self.inputs
        partial = [dict(m) for m in metrics]
        for row in partial:
            if row["resource_id"] == resources[0]["resource_id"]:
                row.pop("network_mb")
        report = run_cloud_analysis(resources, partial, bills, 3000)
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["monitoring_results"]["insufficient_data"], [resources[0]["resource_id"]])

    def test_non_reconciling_adapter_results_are_isolated(self):
        def bad_billing(state):
            result = billing_adapter(state)
            result["billing_results"]["summary"]["service_costs"] = {}
            return result

        def bad_forecast(state):
            result = forecasting_adapter(state)
            result["forecasting_results"]["predictions"][0]["cost_usd"] += 10
            return result

        report = self.analyze(billing_agent=bad_billing, forecasting_agent=bad_forecast)
        self.assertEqual(report["status"], "incomplete")
        self.assertIsNone(report["billing_results"])
        self.assertIsNone(report["forecasting_results"])
        self.assertEqual(len(report["monitoring_results"]["findings"]), 13)

    def test_no_misleading_month_comparison_with_short_history(self):
        resources, metrics, bills = self.inputs
        report = run_cloud_analysis(resources, metrics, bills[-40 * len(resources):], 3000)
        self.assertIsNone(report["billing_results"]["summary"]["change_pct"])
        self.assertNotIn("versus the previous 30 days", report["explanations"]["cost_change"])

    def test_bad_numbers_have_consistent_input_errors(self):
        for budget in ("NaN", None, "1e500", "bad"):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                run_cloud_analysis(*self.inputs, budget)

    def test_fabricated_savings_are_rejected_even_when_annual_matches(self):
        def inflated(state):
            result = optimization_adapter(state)
            result["optimization_results"][0].update(
                estimated_monthly_savings=999, estimated_annual_savings=11988)
            return result

        report = self.analyze(optimization_agent=inflated)
        self.assertEqual(report["status"], "incomplete")
        self.assertIsNone(report["total_estimated_monthly_savings"])

    def test_invalid_forecast_cannot_break_json_response(self):
        def bad_forecast(state):
            result = forecasting_adapter(state)
            result["forecasting_results"]["next_30_days_usd"] = float("nan")
            return result

        report = self.analyze(forecasting_agent=bad_forecast)
        self.assertEqual(report["status"], "incomplete")
        self.assertIsNone(report["forecasting_results"])
        self.assertTrue(report["billing_results"])
        json.dumps(report, allow_nan=False)

    def test_provider_transport_failure_preserves_financial_results(self):
        with patch.dict(os.environ, ENABLED), patch("httpx.post", side_effect=OSError("offline")):
            report = self.analyze()
        self.assertEqual(report["explanation_source"], "deterministic_fallback")
        self.assert_values_preserved(report)

    def test_administrator_gate_and_criticality(self):
        def unsafe(state):
            result = optimization_adapter(state)
            for row in result["optimization_results"]:
                row.update(approval_required=False, approval_status="approved", manual_review=False)
            return result

        resources, metrics, bills = self.inputs
        resources = [{**resources[0], "environment": "prod"}, *resources[1:]]
        with patch("httpx.post") as request:
            report = run_cloud_analysis(resources, metrics, bills, 3000, optimization_agent=unsafe)
            request.assert_not_called()
        rows = report["recommendations"]
        self.assertTrue(all(r["approval_required"] and r["approval_status"] == "pending" for r in rows))
        production = next(r for r in rows if r["resource_id"] == resources[0]["resource_id"])
        self.assertTrue(production["manual_review"])
        self.assertEqual(production["risk_level"], "high")

    def test_no_key(self):
        with patch.dict(os.environ, {**ENABLED, "LLM_API_KEY": ""}), patch("httpx.post") as post:
            report = self.analyze()
            post.assert_not_called()
        self.assertEqual(report["fallback_reason"], "missing_api_key")
        self.assert_values_preserved(report)

    def test_failure_and_invalid_response(self):
        for error in (httpx.ReadTimeout("timeout"), httpx.ConnectError("offline"),
                      reply('{"executive_summary": ["Save $999999 on fake-123"]}'), reply("invalid")):
            with self.subTest(case=str(error)), patch.dict(os.environ, ENABLED), patch("httpx.post") as post:
                if isinstance(error, Exception):
                    post.side_effect = error
                else:
                    post.return_value = error
                report = self.analyze()
                self.assertEqual(report["explanation_source"], "deterministic_fallback")
                self.assertEqual(report["executive_summary"], self.reference["executive_summary"])
                self.assert_values_preserved(report)

    def test_reject_changed_facts_and_instructions(self):
        choices = {"executive_summary": ["Cost $42.", "Idle resource ec2-001."]}
        for claim in ("Cost $43.", "Cost $42 on ec2-999.", "Approved.", "Execute now."):
            with self.assertRaises(ValueError):
                validate(json.dumps({"executive_summary": [claim, "Idle resource ec2-001."]}), choices)

    def test_configured_composition(self):
        def generate(url, **kwargs):
            self.assertEqual(url, ENABLED["LLM_BASE_URL"] + "/chat/completions")
            self.assertEqual(kwargs["timeout"], 20)
            payload = kwargs["json"]
            self.assertNotIn("tools", payload)
            options = json.loads(payload["messages"][1]["content"])
            return reply(json.dumps({k: v[::-1] for k, v in options.items()}))

        with patch.dict(os.environ, ENABLED), patch("httpx.post", side_effect=generate):
            report = self.analyze()
        self.assertEqual(report["explanation_source"], "configured_llm")
        self.assertNotEqual(report["executive_summary"], self.reference["executive_summary"])
        self.assertNotIn(ENABLED["LLM_API_KEY"], json.dumps(report))
        self.assert_values_preserved(report)


if __name__ == "__main__":
    unittest.main()
