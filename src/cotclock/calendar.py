"""The CFTC release calendar: when each COT report became public (weekly, then twice a week)."""

import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import duckdb

NEW_YORK = ZoneInfo("America/New_York")  # the CFTC releases at 15:30 New York time, EST or EDT
RELEASE_TIME = time(15, 30)
FRIDAY = 4  # date.weekday(): Monday is 0, Friday is 4
TWICE_WEEKLY_FROM = date(2026, 12, 14)  # the first Monday report of the twice-weekly COT (press release 9336-26)


@dataclass(frozen=True)
class CalendarRow:
    report_date: date
    release_at: datetime
    rule: str
    source_url: str
    announced_on: date | None
    superseded_by: date | None
    notes: str


def normal_release(report_date: date) -> datetime:
    """15:30 New York time. Weekly reports: the Friday of the report's own week. Twice-weekly: two days later."""
    if report_date >= TWICE_WEEKLY_FROM:
        day = report_date + timedelta(days=2)  # Monday data out on Wednesday, Wednesday data out on Friday
    else:
        day = report_date + timedelta(days=FRIDAY - report_date.weekday())
    return datetime.combine(day, RELEASE_TIME, tzinfo=NEW_YORK)


def report_dates(since: date, until: date) -> list[date]:
    """The real report dates in data/, never a computed Tuesday."""
    query = (
        "SELECT DISTINCT CAST(row->>'report_date_as_yyyy_mm_dd' AS DATE) AS report_date "
        "FROM 'data/raw/legacy_fo/*.parquet' "
        "WHERE report_date BETWEEN ? AND ? ORDER BY report_date"
    )
    return [report_date for (report_date,) in duckdb.execute(query, [since, until]).fetchall()]


def optional_date(text: str) -> date | None:
    return date.fromisoformat(text) if text else None


def load_calendar(path: Path) -> list[CalendarRow]:
    with path.open(newline="") as f:
        return [
            CalendarRow(
                report_date=date.fromisoformat(line["report_date"]),
                release_at=datetime.strptime(line["release_at_et"], "%Y-%m-%d %H:%M").replace(tzinfo=NEW_YORK),
                rule=line["rule"],
                source_url=line["source_url"],
                announced_on=optional_date(line["announced_on"]),
                superseded_by=optional_date(line["superseded_by"]),
                notes=line["notes"],
            )
            for line in csv.DictReader(f)
        ]


def active_rows(rows: list[CalendarRow]) -> list[CalendarRow]:
    """The rows still in force. An old plan has a superseded_by date."""
    return [row for row in rows if row.superseded_by is None]
