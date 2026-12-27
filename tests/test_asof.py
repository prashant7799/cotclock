import json
from datetime import datetime
from pathlib import Path

import duckdb

from cotclock.asof import connect, naive_vs_real
from cotclock.calendar import NEW_YORK
from cotclock.cftc import save_raw

FIXTURE = Path(__file__).parent / "fixtures" / "legacy_fo_sample.json"
SEED = Path(__file__).parent.parent / "seeds" / "release_calendar.csv"


def fixture_db(tmp_path: Path) -> duckdb.DuckDBPyConnection:
    save_raw(json.loads(FIXTURE.read_text()), tmp_path, datetime(2026, 12, 1, 12, 0, tzinfo=NEW_YORK))
    return connect(str(tmp_path / "*.parquet"), SEED)


def test_every_fixture_row_gets_a_known_at(tmp_path: Path) -> None:
    con = fixture_db(tmp_path)
    counts = con.sql("SELECT count(*), count(known_at), count(DISTINCT code) FROM positions_known").fetchall()
    assert counts == [(50, 50, 2)]


def test_the_naive_rule_is_early_in_the_three_holiday_weeks_of_the_fixture(tmp_path: Path) -> None:
    summary = naive_vs_real(fixture_db(tmp_path))
    assert [summary["weeks"], summary["early_weeks"], summary["late_weeks"], summary["no_release"]] == [25, 3, 0, 0]


def test_an_old_plan_gives_no_second_row(tmp_path: Path) -> None:
    report = {"report_date_as_yyyy_mm_dd": "2025-11-18T00:00:00.000", "cftc_contract_market_code": "088691"}
    save_raw([report], tmp_path, datetime(2026, 12, 1, 12, 0, tzinfo=NEW_YORK))
    con = connect(str(tmp_path / "*.parquet"), SEED)
    rows = con.execute("SELECT code, known_at FROM positions_known").fetchall()
    # The plan of 9 Dec 2025 is in force. The plan of 18 Nov 2025 (release on 16 Dec 2025) is old.
    assert rows == [("088691", datetime(2025, 12, 12, 15, 30, tzinfo=NEW_YORK))]
