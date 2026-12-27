-- Every row of the report with known_at: the moment it became public.
SELECT
    p.code,
    p.market,
    p.report_date,
    c.release_at AS known_at,
    p.fetched_at,
    p.open_interest,
    p.noncomm_long,
    p.noncomm_short,
    p.comm_long,
    p.comm_short
FROM {{ ref('stg_legacy_fo') }} AS p
LEFT JOIN {{ ref('stg_release_calendar') }} AS c
    ON c.report_date = p.report_date
