# Four reviews for Code Commanders

Times are IST, December 19–20, 2026. Use one branch per assignment and coordinate changes to shared interfaces with Member 3. Each row is a task for one teammate. Read AGENTS.md first and test the handoff before merging.

## Review 1 · Dec 19, 1:30 PM · Core backend

| Owner | Work and handoff | Acceptance check |
| --- | --- | --- |
| 1 | In backend/app/monitoring, summarize seven days by resource_id, classify waste and flag CPU outliers. Return issue, severity and utilization. | Compare resource IDs and issues against evaluation labels. Test incomplete observations and each independent NAB trace. |
| 2 | In billing and forecasting, reconcile base and usage, aggregate services, detect spending spikes and forecast 7 and 30 days. | Reconcile all daily totals, compare spike dates and services, report 14-day MAE and MAPE. |
| 3 | In database and api, import the two schemas, expose read-only FastAPI routes and check Swagger. | Import twice, verify 50 resources and 4,500 rows per history table, then run the API tests. |
| 4 | In optimization, convert findings into pending recommendations with evidence, risk, priorities and savings. | Check deduplication, production review, annual totals and zero savings for investigations. |

Integrate by 1 PM. Demo the README route sequence with the simulated account clearly identified.

## Review 2 · Dec 19, 5 PM · Agents and controlled execution

| Owner | Work and handoff | Acceptance check |
| --- | --- | --- |
| 1 | Define workflows/state.py and graph.py, wrap monitoring and coordinator nodes, join the other three nodes and add approved LLM explanations. | Log the five nodes and verify numeric findings survive an unavailable model. |
| 2 | Wrap billing and forecasting in agents. Add a weekly baseline and a rolling budget crossing date to the shared state. | Compare both models on the same holdout. Return null when no breach occurs. |
| 3 | Add run IDs, status, persisted results and validated CSV ingestion. Keep AWS adapters disabled until authorized. | Reject malformed input atomically and retrieve a completed run after restart. |
| 4 | Wrap optimization, implement password hashing, role checks, admin decisions, simulation and audit records. | Viewer cannot run analysis. Analyst cannot approve. A rejected or repeated action cannot execute. |

Integrate by 4:15 PM. Demonstrate one analyzed account through a single administrator-approved simulated change.

## Review 3 · Dec 20, 3 AM · Frontend integration

| Owner | Work and handoff | Acceptance check |
| --- | --- | --- |
| 1 | Connect agent activity, assistant and executive summary to run IDs and grounded findings. | Show actual progress, model availability and a recoverable failure. |
| 2 | Own shared React layout and native CSS. Connect overview, trends, service totals and forecasts. | Reconcile chart totals with the API and label simulation on mobile and desktop. |
| 3 | Own frontend/src/services and resource views. Add a common API client, source selection, upload, search and filters. | Test loading, empty, error and retry states, and keep public data separate. |
| 4 | Connect login, role navigation, approvals, audit history, what-if savings and reports. | Compare selected savings with the API and prove a preview never changes stored state. |

Agree on response fields first. Integrate by 1:30 AM and freeze features at 3 AM.

## Review 4 · Dec 20, 5 AM · Validation and presentation

| Owner | Work and handoff | Acceptance check |
| --- | --- | --- |
| 1 | Validate all agent outputs, explain forecast error and check generated text against calculated evidence. | Provide a reproducible metrics sheet and offline fallback demo. |
| 2 | Verify responsive layouts and chart labels, then capture screenshots and a backup recording. | Replay a complete analyst and administrator walkthrough offline. |
| 3 | Check repository setup, dependencies, API tests, database integrity and documented demo reset. | Start from a clean checkout and repeat the demo twice. |
| 4 | Test authorization, rejection, duplicate execution and audit history. Prepare the architecture and eight slides. | Cover problem, solution, architecture, agents, ML, safeguards, measured demo and limitations. |

Rehearse by 4:40 AM. Distinguish modeled savings from realized savings and disclose any unavailable cloud or model access.
