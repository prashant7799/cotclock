-- The naive rule against the real release, one row per report week.
-- Naive rule: report date + 3 days at 15:30 New York time.
-- hours_early > 0: the naive rule uses the report before it was public (look-ahead).
CREATE OR REPLACE VIEW naive_vs_real AS
WITH weeks AS (
    SELECT DISTINCT
        report_date,
        timezone('America/New_York', (report_date + 3) + TIME '15:30') AS naive_at,
        known_at
    FROM positions_known
)
SELECT
    *,
    (epoch(known_at) - epoch(naive_at)) / 3600 AS hours_early
FROM weeks;

-- The summary: one row.
SELECT
    count(*) AS weeks,
    count(*) FILTER (WHERE hours_early > 0) AS early_weeks,
    count(*) FILTER (WHERE hours_early < 0) AS late_weeks,
    count(*) FILTER (WHERE hours_early = 0) AS same_weeks,
    count(*) FILTER (WHERE known_at IS NULL) AS no_release,
    min(report_date) AS first_week,
    max(report_date) AS last_week,
    arg_max(report_date, hours_early) AS worst_week,
    max(hours_early) AS worst_hours
FROM naive_vs_real;
