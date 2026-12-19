-- Every raw row, typed, with known_at: the moment its report became public.
-- It reads two views: raw (the Parquet files) and calendar (the seed CSV).
CREATE OR REPLACE VIEW positions_known AS
SELECT
    CAST(r.row->>'report_date_as_yyyy_mm_dd' AS DATE) AS report_date,
    r.row->>'cftc_contract_market_code' AS code,
    r.row->>'market_and_exchange_names' AS market,
    CAST(r.row->>'open_interest_all' AS BIGINT) AS open_interest,
    CAST(r.row->>'noncomm_positions_long_all' AS BIGINT) AS noncomm_long,
    CAST(r.row->>'noncomm_positions_short_all' AS BIGINT) AS noncomm_short,
    CAST(r.row->>'comm_positions_long_all' AS BIGINT) AS comm_long,
    CAST(r.row->>'comm_positions_short_all' AS BIGINT) AS comm_short,
    timezone('America/New_York', c.release_at_et) AS known_at,
    r.fetched_at
FROM raw AS r
LEFT JOIN calendar AS c
    ON c.report_date = CAST(r.row->>'report_date_as_yyyy_mm_dd' AS DATE)
    AND c.superseded_by IS NULL;
