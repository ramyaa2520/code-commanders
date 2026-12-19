# CloudWise AI contributor guide

Work inside this Git checkout. Use [TEAM_PLAN.md](TEAM_PLAN.md) for ownership, handoffs and the four review deadlines. [PROGRESS.md](PROGRESS.md) records what is available. Run the setup and checks in [README.md](README.md).

- Keep the React prototype in frontend, Python and FastAPI in backend and source data in datasets. Preserve the existing frontend until the team requests integration. Coordinate interface changes through API_CONTRACT.md.
- Use PostgreSQL, scikit-learn, Linear Regression and Isolation Forest. Review 2 introduces five LangGraph nodes for monitoring, billing, forecasting, optimization and coordination. Only use organizer-approved models with a deterministic fallback.
- Run locally without paid services. Use simulation by default. Live AWS work requires explicit authorization. Never create infrastructure for the demo. Keep credentials, dependency trees and local clusters out of Git.
- Separate public samples from simulation and preserve attribution. Join daily records on day and resource_id. Null metrics represent unavailable measurements. Reserve expected_* and dashboard.json for evaluation. Use actual billing components for financial outputs.
- Report JSON in USD with ISO dates. Explain any savings assumptions. Require server-side administrator authorization, validation and audit records before simulated execution. Never let a model initiate changes.
