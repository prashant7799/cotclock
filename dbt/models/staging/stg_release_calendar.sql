-- The plan in force for each report: one row per report date.
SELECT
    report_date,
    timezone('America/New_York', release_at_et) AS release_at
FROM {{ source('raw', 'release_calendar') }}
WHERE superseded_by IS NULL
