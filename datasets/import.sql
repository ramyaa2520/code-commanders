\set ON_ERROR_STOP on
BEGIN;
CREATE SCHEMA cloudwise_demo;
SET search_path TO cloudwise_demo;
CREATE TABLE resources(resource_id text primary key, service text, resource_type text, environment text, state text, capacity_gb int, nominal_monthly_usd numeric, unattached_days int);
CREATE TABLE resource_metrics(day date, resource_id text references resources, cpu_pct numeric, memory_pct numeric, network_mb numeric, storage_used_gb numeric, primary key(day,resource_id));
CREATE TABLE billing_records(day date, resource_id text references resources, base_usd numeric, usage_usd numeric, cost_usd numeric, primary key(day,resource_id));
\copy resources FROM 'synthetic/resources.csv' CSV HEADER
\copy resource_metrics FROM 'synthetic/resource_metrics.csv' CSV HEADER
\copy billing_records FROM 'synthetic/billing_records.csv' CSV HEADER
CREATE VIEW daily_costs AS SELECT day,sum(cost_usd) AS cost_usd FROM billing_records GROUP BY day;
CREATE VIEW idle_candidates AS SELECT resource_id FROM resource_metrics JOIN resources USING(resource_id) WHERE service='EC2' AND day>(SELECT max(day)-7 FROM resource_metrics) GROUP BY resource_id HAVING count(cpu_pct)=7 AND count(network_mb)=7 AND avg(cpu_pct)<5 AND avg(network_mb)<10;
SELECT * FROM idle_candidates;
COMMIT;
