from pathlib import Path

from cotclock.calendar import load_calendar

SEED = Path(__file__).parent.parent / "seeds" / "release_calendar.csv"


def test_every_exception_row_cites_an_https_source() -> None:
    rows = load_calendar(SEED)
    assert len(rows) >= 150
    bad = [row.report_date for row in rows if row.rule != "normal" and not row.source_url.startswith("https://")]
    assert bad == []


def test_every_release_comes_after_its_report_date() -> None:
    rows = load_calendar(SEED)
    bad = [row.report_date for row in rows if row.release_at.date() <= row.report_date]
    assert bad == []
