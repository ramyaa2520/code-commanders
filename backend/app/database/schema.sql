CREATE SCHEMA IF NOT EXISTS cloudwise_demo;
CREATE SCHEMA IF NOT EXISTS cloudwise_public;
SET LOCAL search_path TO cloudwise_demo;
CREATE TABLE IF NOT EXISTS resources (
    resource_id text PRIMARY KEY, service text NOT NULL, resource_type text NOT NULL,
    environment text NOT NULL, state text NOT NULL, capacity_gb integer,
    nominal_monthly_usd numeric NOT NULL CHECK (nominal_monthly_usd >= 0),
    unattached_days integer CHECK (unattached_days >= 0)
);
CREATE TABLE IF NOT EXISTS resource_metrics (
    day date, resource_id text REFERENCES resources,
    cpu_pct numeric CHECK (cpu_pct BETWEEN 0 AND 100),
    memory_pct numeric CHECK (memory_pct BETWEEN 0 AND 100),
    network_mb numeric CHECK (network_mb >= 0), storage_used_gb numeric,
    PRIMARY KEY(day,resource_id)
);
CREATE TABLE IF NOT EXISTS billing_records (
    day date, resource_id text REFERENCES resources,
    base_usd numeric NOT NULL, usage_usd numeric NOT NULL,
    cost_usd numeric NOT NULL CHECK (base_usd + usage_usd = cost_usd),
    PRIMARY KEY(day,resource_id)
);
CREATE OR REPLACE VIEW daily_costs AS
    SELECT day, sum(cost_usd) AS cost_usd FROM billing_records GROUP BY day;
CREATE TABLE IF NOT EXISTS cloudwise_public.focus_billing (
    sample_row integer PRIMARY KEY, provider text, service text, charge_start timestamp,
    currency text, billed_cost numeric
);
CREATE TABLE IF NOT EXISTS cloudwise_public.cloudwatch_metrics (
    series text, observed_at timestamp, cpu_pct numeric,
    PRIMARY KEY(series, observed_at)
);
