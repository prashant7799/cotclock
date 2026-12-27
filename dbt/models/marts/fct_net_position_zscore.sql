-- How unusual is the net position of the non-commercial traders, compared with the last 52 weeks?
-- z-score = (net position - mean) / standard deviation. The window ends at the report itself: nothing from the future.
WITH net AS (
    SELECT
        code,
        market,
        report_date,
        known_at,
        noncomm_long - noncomm_short AS net_position
    FROM {{ ref('fct_positions_known') }}
    WHERE version = 1 AND known_at IS NOT NULL
),
stats AS (
    SELECT
        code,
        market,
        report_date,
        max(known_at) OVER last_52_weeks AS known_at, -- a z-score is known when the last of its reports is known
        net_position,
        count(net_position) OVER last_52_weeks AS reports_in_window,
        avg(net_position) OVER last_52_weeks AS mean,
        stddev_samp(net_position) OVER last_52_weeks AS deviation
    FROM net
    -- 360 days hold exactly 52 weekly reports. Since December 2026 they hold more: the report comes twice a week.
    WINDOW last_52_weeks AS (
        PARTITION BY code
        ORDER BY report_date
        RANGE BETWEEN INTERVAL 360 DAYS PRECEDING AND CURRENT ROW
    )
)
SELECT
    code,
    market,
    report_date,
    known_at,
    net_position,
    reports_in_window,
    CASE WHEN reports_in_window >= 52 THEN (net_position - mean) / NULLIF(deviation, 0) END AS zscore
FROM stats
