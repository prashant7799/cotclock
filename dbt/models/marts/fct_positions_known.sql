-- One row per version of a report. known_at is the moment from which a backtest may use it.
-- Version 1 is the first copy that was fetched. It counts from the release time in the calendar.
-- A later copy with other numbers is a new version. It counts from the fetch that showed it.
WITH changes AS (
    SELECT
        *,
        (open_interest, noncomm_long, noncomm_short, comm_long, comm_short) AS numbers
    FROM {{ ref('stg_legacy_fo') }}
    QUALIFY numbers IS DISTINCT FROM LAG(numbers) OVER (PARTITION BY code, report_date ORDER BY fetched_at)
),
versions AS (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY code, report_date ORDER BY fetched_at) AS version
    FROM changes
)
SELECT
    v.code,
    v.market,
    v.report_date,
    v.version,
    CASE WHEN v.version = 1 THEN c.release_at ELSE v.fetched_at END AS known_at,
    v.fetched_at,
    v.open_interest,
    v.noncomm_long,
    v.noncomm_short,
    v.comm_long,
    v.comm_short
FROM versions AS v
LEFT JOIN {{ ref('stg_release_calendar') }} AS c
    ON c.report_date = v.report_date
