-- "Is the net position 2 or more standard deviations away from the mean?"
-- How many answers change when the mean and the standard deviation also contain later reports?
-- Run: uv run dbt show --select look_ahead_in_the_mean --project-dir dbt --profiles-dir dbt
WITH both_ways AS (
    SELECT
        zscore,
        (net_position - avg(net_position) OVER past) / stddev_samp(net_position) OVER past AS z_past,
        (net_position - avg(net_position) OVER whole) / stddev_samp(net_position) OVER whole AS z_whole
    FROM {{ ref('fct_net_position_zscore') }}
    WINDOW
        past AS (PARTITION BY code ORDER BY report_date ROWS UNBOUNDED PRECEDING),
        whole AS (PARTITION BY code)
)
SELECT
    count(*) AS reports,
    count(*) FILTER (WHERE abs(z_past) >= 2) AS yes_past_only,
    count(*) FILTER (WHERE abs(z_whole) >= 2) AS yes_whole_history,
    count(*) FILTER (WHERE (abs(z_past) >= 2) <> (abs(z_whole) >= 2)) AS different
FROM both_ways
WHERE zscore IS NOT NULL -- only reports with at least 51 reports before them
