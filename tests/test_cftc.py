import json
from datetime import date
from pathlib import Path

import pytest

from cotclock.cftc import load_markets, where_clause

FIXTURE = Path(__file__).parent / "fixtures" / "legacy_fo_sample.json"
MARKETS = Path(__file__).parent.parent / "config" / "markets.csv"


def load_fixture() -> list[dict[str, str]]:
    return json.loads(FIXTURE.read_text())


def test_fixture_has_25_weeks_of_gold_and_wti() -> None:
    rows = load_fixture()
    assert len(rows) == 50
    assert {row["cftc_contract_market_code"] for row in rows} == {"088691", "067651"}


def test_the_api_sends_every_value_as_text() -> None:
    rows = load_fixture()
    assert all(isinstance(value, str) for row in rows for value in row.values())


def test_markets_file_has_30_unique_codes_with_leading_zeros() -> None:
    codes = [market.code for market in load_markets(MARKETS)]
    assert len(codes) == 30
    assert len(set(codes)) == 30
    assert "088691" in codes


def test_where_clause_quotes_each_code_and_the_date() -> None:
    where = where_clause(["088691", "067651"], date(2022, 1, 1))
    assert where == "cftc_contract_market_code in('088691','067651') AND report_date_as_yyyy_mm_dd >= '2022-01-01'"


def test_where_clause_refuses_a_code_that_could_change_the_query() -> None:
    with pytest.raises(ValueError, match="not a CFTC contract code"):
        where_clause(["088691') OR ('1'='1"], date(2022, 1, 1))
