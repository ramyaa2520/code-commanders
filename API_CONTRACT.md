# Suggested FastAPI contracts

Base URL during local development: `http://localhost:8000`

| Method | Endpoint | Frontend screen | Suggested response |
|---|---|---|---|
| GET | `/api/v1/dashboard/summary` | Overview | spend, savings, resource_count, anomaly_count |
| GET | `/api/v1/billing/trends?period=6m` | Billing / Forecast | [{period, actual_cost, forecast_cost}] |
| GET | `/api/v1/billing/services` | Billing | [{service, amount, share, region}] |
| GET | `/api/v1/resources` | Resources | [{resource_id, name, type, region, cpu, memory, monthly_cost, status}] |
| GET | `/api/v1/forecast` | Forecast | forecast values, confidence, model metadata |
| POST | `/api/v1/agents/analyze` | Agent center | run_id, agent statuses, findings, coordinator_summary |
| GET | `/api/v1/agents/runs/{run_id}` | Agent center | execution trace and result |
| GET | `/api/v1/recommendations` | Recommendations | recommendation records with evidence, savings, risk, confidence, status |
| POST | `/api/v1/approvals` | Approval center | recommendation_id, decision, reviewer, comment |
| GET | `/api/v1/approvals` | Approval center | approval requests and status history |
| POST | `/api/v1/optimizations/{recommendation_id}/execute` | Approval center | execution_id, validation_result, status |
| GET | `/api/v1/reports/{report_type}` | Reports | report metadata or downloadable export |

## Integration notes
- Keep provider credentials on the backend; never expose them in React.
- Require authenticated, role-checked approval endpoints.
- Treat approval and execution as separate operations.
- Re-check resource state, policy, permissions and rollback readiness immediately before execution.
- Return source timestamps and data provenance so the UI can distinguish live, imported and synthetic data.
- Use pagination and filters for resource and billing tables.
