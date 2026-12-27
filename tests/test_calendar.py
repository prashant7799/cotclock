import json
from collections import Counter
from datetime import UTC, date
from pathlib import Path

from cotclock.calendar import active_rows, load_calendar, normal_release

SEED = Path(__file__).parent.parent / "seeds" / "release_calendar.csv"
FIXTURE = Path(__file__).parent / "fixtures" / "legacy_fo_sample.json"
TWICE_WEEKLY = {date(2026, 12, 14), date(2026, 12, 16), date(2026, 12, 21)}  # seen in the API on 25 Dec
CANCELLED = {date(2026, 12, 15), date(2026, 12, 22)}  # weekly reports that never came (press release 9336-26)


def test_every_exception_row_cites_an_https_source() -> None:
    rows = load_calendar(SEED)
    assert len(rows) >= 150
    bad = [row.report_date for row in rows if row.rule != "normal" and not row.source_url.startswith("https://")]
    assert bad == []


def test_every_release_comes_after_its_report_date() -> None:
    rows = load_calendar(SEED)
    bad = [row.report_date for row in rows if row.release_at.date() <= row.report_date]
    assert bad == []


def test_every_report_date_has_exactly_one_active_row() -> None:
    dates = {date.fromisoformat(row["report_date_as_yyyy_mm_dd"][:10]) for row in json.loads(FIXTURE.read_text())}
    assert len(dates) == 25
    rows = load_calendar(SEED)
    dates |= {row.report_date for row in rows}  # the fixture has no 2025 shutdown weeks
    dates |= TWICE_WEEKLY  # and no twice-weekly reports
    active = Counter(row.report_date for row in active_rows(rows))
    bad = [day for day in sorted(dates) if active[day] != (0 if day in CANCELLED else 1)]
    assert bad == []
    assert CANCELLED <= dates  # a cancelled report keeps its old rows in the seed


def test_every_old_row_was_replaced_by_a_later_notice() -> None:
    rows = load_calendar(SEED)
    notices = {row.announced_on for row in rows if row.announced_on is not None}
    old = [row for row in rows if row.superseded_by is not None]
    assert old  # a check over an empty list always passes
    bad = [
        row.report_date
        for row in old
        if row.announced_on is None or row.superseded_by not in notices or row.superseded_by <= row.announced_on
    ]
    assert bad == []


def test_normal_release_weekly_is_friday_1530_new_york_time() -> None:
    summer = normal_release(date(2026, 10, 27))  # a Tuesday; the clocks go back on Sun 1 Nov 2026
    winter = normal_release(date(2026, 11, 3))  # the next Tuesday
    monday = normal_release(date(2025, 11, 10))  # a Monday report date of the weekly era: still that Friday
    assert summer.isoformat() == "2026-10-30T15:30:00-04:00"
    assert winter.isoformat() == "2026-11-06T15:30:00-05:00"
    assert monday.isoformat() == "2025-11-14T15:30:00-05:00"
    assert [summer.astimezone(UTC).hour, winter.astimezone(UTC).hour] == [19, 20]


def test_normal_release_twice_weekly_is_two_days_later() -> None:
    monday = normal_release(date(2026, 12, 14))  # the first twice-weekly report (press release 9336-26)
    wednesday = normal_release(date(2026, 12, 16))
    assert monday.isoformat() == "2026-12-16T15:30:00-05:00"  # Monday data out on Wednesday
    assert wednesday.isoformat() == "2026-12-18T15:30:00-05:00"  # Wednesday data out on Friday


def test_a_row_is_normal_exactly_when_it_follows_the_rule() -> None:
    bad = []
    for row in active_rows(load_calendar(SEED)):
        follows_the_rule = row.release_at == normal_release(row.report_date)
        if follows_the_rule != (row.rule == "normal"):
            bad.append(row.report_date)
    assert bad == []
