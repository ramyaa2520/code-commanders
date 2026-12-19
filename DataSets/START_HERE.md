# CloudWise | Review 1
Extract first. No cloud account or paid API needed. All costs in USD.

1. For immediate React charts, copy synthetic/dashboard.json to public/dashboard.json and fetch('/dashboard.json').then(r=>r.json()). daily_costs contains [date, total] pairs. services covers the final 30 days. Display a Simulation badge.
2. From the extracted directory containing import.sql, run once with PostgreSQL installed and an existing database (replace postgres credentials as needed)
   
   psql -U postgres -d postgres -f import.sql

   This creates a separate cloudwise_demo schema and fails safely if it already exists. Use psql, not the pgAdmin query editor. In FastAPI query cloudwise_demo.resources and cloudwise_demo.daily_costs. SELECT * FROM cloudwise_demo.idle_candidates should return five IDs.
3. Join billing_records and resource_metrics on BOTH day and resource_id. Join resources by resource_id. Null means unavailable. Daily CPU and memory are averages. Network is MB/day. Capacity for S3 is a simulated planning limit. EBS attachment state is a final snapshot. Base plus usage equals daily cost. Nominal monthly rates and budget are illustrative, not AWS quotes.
4. Use daily_costs for forecasting (reserve last 14 days for testing). Keep expected_* files out of training. Five idle EC2s have mean CPU below 5% and network below 10 MB/day over the last week. Four oversized EC2s have CPU below 20% and memory below 30% after excluding idle. One high CPU server exceeds 85%. Three volumes are unattached over seven days. Three S3 spikes were injected. Findings are review candidates only.
5. Optional python generate.py rebuilds simulation files with seed 15. Dates are 2026-09-20 through 2026-12-18. No live API calls or infrastructure changes.

## Independent public inputs
Never join these to the simulation or each other by row number. They cover unrelated accounts and periods. Retain upstream attribution and check terms before redistribution.
- FinOps Foundation FOCUS 1.0 anonymized 10,000-row sample renamed focus.csv. Filter ProviderName = AWS (9441 rows), group BilledCost by ServiceName and ChargePeriodStart date. Sample totals are partial.
https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data/blob/main/FOCUS-1.0/focus_sample_10000.csv
- Numenta Anomaly Benchmark (NAB), timestamp,value CPU series. Two EC2 traces and one cluster incident. See included NAB license.
https://github.com/numenta/NAB/tree/master/data/realAWSCloudwatch
https://github.com/numenta/NAB/blob/master/data/realKnownCause/cpu_utilization_asg_misconfiguration.csv
