-- The newest row per market that was already public at $as_of.
-- Filter on known_at first, then rank: a row from the future must never compete.
WITH known AS (
    SELECT *
    FROM positions_known
    WHERE known_at <= $as_of
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY code ORDER BY report_date DESC) AS rn
    FROM known
)
SELECT code, market, report_date, known_at, open_interest, noncomm_long, noncomm_short, comm_long, comm_short
FROM ranked
WHERE rn = 1
ORDER BY code;
