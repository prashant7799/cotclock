-- One typed row for each raw row. Two fetches of the same report give two rows here.
SELECT
    row->>'cftc_contract_market_code' AS code,
    row->>'market_and_exchange_names' AS market,
    CAST(row->>'report_date_as_yyyy_mm_dd' AS DATE) AS report_date,
    fetched_at,
    CAST(row->>'open_interest_all' AS BIGINT) AS open_interest,
    CAST(row->>'noncomm_positions_long_all' AS BIGINT) AS noncomm_long,
    CAST(row->>'noncomm_positions_short_all' AS BIGINT) AS noncomm_short,
    CAST(row->>'comm_positions_long_all' AS BIGINT) AS comm_long,
    CAST(row->>'comm_positions_short_all' AS BIGINT) AS comm_short
FROM {{ source('raw', 'legacy_fo') }}
