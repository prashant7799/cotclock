import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import duckdb
import httpx
import pytest

from cotclock.cftc import fetch_pages, load_markets, save_raw, where_clause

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


def fake_client(pages: list[list[dict[str, str]]], offsets: list[int]) -> httpx.Client:
    def answer(request: httpx.Request) -> httpx.Response:
        offsets.append(int(request.url.params["$offset"]))
        return httpx.Response(200, json=pages[len(offsets) - 1])

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_paging_stops_after_a_short_page() -> None:
    offsets: list[int] = []
    client = fake_client([[{"id": "a"}] * 3, [{"id": "b"}] * 3, [{"id": "c"}]], offsets)
    pages = list(fetch_pages(client, "any filter", page_size=3))
    assert [len(page) for page in pages] == [3, 3, 1]
    assert offsets == [0, 3, 6]


def test_an_empty_page_ends_the_loop() -> None:
    offsets: list[int] = []
    client = fake_client([[{"id": "a"}] * 3, []], offsets)
    pages = list(fetch_pages(client, "any filter", page_size=3))
    assert [len(page) for page in pages] == [3]
    assert offsets == [0, 3]


def test_save_raw_keeps_each_row_exactly_as_sent(tmp_path: Path) -> None:
    rows = load_fixture()
    india = timezone(timedelta(hours=5, minutes=30))
    path = save_raw(rows, tmp_path, datetime(2026, 12, 4, 15, 30, tzinfo=india))
    assert path.name == "fetched_20261204T100000Z.parquet"
    table = duckdb.read_parquet(str(path))
    assert table.columns == ["fetched_at", "row"]
    assert [str(t) for t in table.types] == ["TIMESTAMP WITH TIME ZONE", "JSON"]
    assert [json.loads(text) for (text,) in table.select("row").fetchall()] == rows


def test_save_raw_refuses_a_time_without_a_zone(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="time zone"):
        save_raw([], tmp_path, datetime(2026, 12, 4, 10, 0))
