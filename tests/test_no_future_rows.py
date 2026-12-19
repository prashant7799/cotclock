import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb

from cotclock.asof import as_of, connect
from cotclock.calendar import NEW_YORK, active_rows, load_calendar
from cotclock.cftc import save_raw

FIXTURE = Path(__file__).parent / "fixtures" / "legacy_fo_sample.json"
SEED = Path(__file__).parent.parent / "seeds" / "release_calendar.csv"


def as_of_times() -> list[datetime]:
    """500 as-of times between 1 Jun and 31 Dec 2026, New York time. A fixed seed: the same 500 on every run."""
    rng = random.Random(2026)
    start = datetime(2026, 6, 1, tzinfo=NEW_YORK)
    return [start + timedelta(minutes=rng.randrange(214 * 24 * 60)) for _ in range(500)]


def fixture_db(tmp_path: Path) -> duckdb.DuckDBPyConnection:
    save_raw(json.loads(FIXTURE.read_text()), tmp_path, datetime(2026, 12, 1, 12, 0, tzinfo=NEW_YORK))
    return connect(str(tmp_path / "*.parquet"), SEED)


def test_no_as_of_query_returns_a_row_from_the_future(tmp_path: Path) -> None:
    con = fixture_db(tmp_path)
    future = []
    for when in as_of_times():
        future += [(when, row["report_date"]) for row in as_of(con, when) if row["known_at"] > when]
    assert future == []


def test_as_of_returns_the_newest_report_already_released(tmp_path: Path) -> None:
    con = fixture_db(tmp_path)
    weeks = {date.fromisoformat(row["report_date_as_yyyy_mm_dd"][:10]) for row in json.loads(FIXTURE.read_text())}
    calendar = [row for row in active_rows(load_calendar(SEED)) if row.report_date in weeks]
    wrong = []
    for when in as_of_times():
        released = [row.report_date for row in calendar if row.release_at <= when]
        expected = {max(released)} if released else set()
        if {row["report_date"] for row in as_of(con, when)} != expected:
            wrong.append(when)
    assert wrong == []
