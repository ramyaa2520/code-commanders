# CloudWise AI

Local cloud cost and resource analysis for the Code Commanders team. The Review 1 backend reads simulated AWS data from PostgreSQL. The existing CloudOpt React prototype still displays its own mock data. Use [Swagger](http://127.0.0.1:8000/docs) for measured results.

| Folder | Contents |
| --- | --- |
| [frontend](frontend/) | Original React and Vite application, including its [setup notes](frontend/README.md) |
| [backend](backend/) | FastAPI, PostgreSQL import, monitoring, billing, forecasting, recommendations and tests |
| [datasets](datasets/START_HERE.md) | Synthetic account, generator, evaluation labels and independent public samples |

## Run on Windows

Start in the cloned repository. Use Python 3.11 and a local PostgreSQL server. For an existing server, copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL` for a dedicated local database named `cloudwise`. Use a role with schema creation rights. Keep credentials local.

If you have no PostgreSQL installation, the following optional Windows x64 setup downloads portable PostgreSQL into the ignored `.local` folder. It generates a random password and writes the connection string to `backend/.env` on first start. Skip this step if you already configured a server.

```powershell
npm.cmd install --prefix .local --ignore-scripts --no-audit --no-fund @embedded-postgres/windows-x64@19.0.0-beta.20
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\backend\local-db.ps1 start
```

The portable server listens on 127.0.0.1 port 55432. Use the same script with `status` or `stop` to manage it. The execution policy flag applies only to that process.

### Backend

```powershell
Set-Location backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.database.import_data --create-db
.\.venv\Scripts\python.exe -m unittest -v test_review1
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Omit `--create-db` for an existing database. The importer updates matching rows in one transaction, checks daily totals and refuses to discard extra rows. Use this importer for the API. The standalone `datasets/import.sql` is a separate one-time demo. Public samples go to `cloudwise_public`, simulation records to `cloudwise_demo`. Use the full import for the test suite.

### Frontend

Run from the repository root in another terminal with Node 22.16 or compatible.

```powershell
Set-Location frontend
npm.cmd install
npm.cmd run build
npm.cmd run dev
```

Open [the prototype](http://localhost:5173). The frontend uses its own dependency lockfile. The backend permits local browser requests on port 5173.

## Review 1 demo

Open [API documentation](http://127.0.0.1:8000/docs). All listed GET routes also support the `/api/v1` prefix. [API_CONTRACT.md](API_CONTRACT.md) describes the proposed expanded interface. Agent runs, login, approvals and execution are future work.

1. Check `/health`, `/dashboard/summary`, `/billing/summary`, `/billing/history` and `/billing/services`. Costs are USD. Spending compares the latest 30 dataset days with the preceding 30. Set `MONTHLY_BUDGET_USD` to change the default $3,000 rolling budget.
2. Inspect `/resources`, `/resources/idle`, `/resources/oversized`, `/resources/unused-storage` and `/resources/high-cpu`. Thresholds use seven complete daily observations or the EBS attachment snapshot.
3. Compare `/billing/anomalies` with `/resources/cpu-anomalies`. Isolation Forest flags unusual costs above a robust threshold. CPU results rank unusual normalized levels and changes with a 1% contamination assumption. These are candidates for investigation.
4. Use `/forecast?days=7` or `/forecast?days=30`. Linear regression uses time, weekday and trailing seven-day mean. The last 14 days are held out for recursive evaluation. Training caps large spikes. MAE uses USD and MAPE excludes zero actuals.
5. Review `/recommendations`. Potential savings use 30 days of base charges, 100% for idle compute or removable storage and 50% for resizing. Separate storage, variable charges and investigation-only items add no savings. Annual estimates multiply by 12. Priority weights are 50% relative savings, 30% performance safety and 20% business safety. Production and unknown environments require manual review. No infrastructure changes are made.
6. Explore the unrelated public samples separately via `/public/focus` and `/public/cloudwatch/ec2_cpu_utilization_24ae8d`. [Attributions](datasets/START_HERE.md), [FOCUS license](datasets/raw/FOCUS-LICENSE.md) and [NAB license](datasets/raw/NAB-LICENSE.txt) accompany the samples.

See the [four-review team plan](TEAM_PLAN.md) and [progress](PROGRESS.md).
