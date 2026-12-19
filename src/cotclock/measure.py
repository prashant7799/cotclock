"""Measure how often a naive release rule uses a COT report before it was public."""

from datetime import datetime
from pathlib import Path
from typing import Any

from cotclock.asof import as_dicts, connect, naive_vs_real
from cotclock.calendar import NEW_YORK

RULE = "report date + 3 days at 15:30 New York time"
RAW_FILES = "data/raw/legacy_fo/*.parquet"
SEED = Path("seeds/release_calendar.csv")
RESULT = Path("results/naive_lag.md")


def new_york(moment: datetime) -> str:
    return f"{moment.astimezone(NEW_YORK):%a %d %b %Y %H:%M %Z}"


def report(summary: dict[str, Any], early: list[dict[str, Any]]) -> str:
    worst = next(week for week in early if week["report_date"] == summary["worst_week"])
    days, hours = divmod(round(worst["hours_early"]), 24)
    lines = [
        "# How often a naive release rule looks ahead",
        "",
        f"**{summary['early_weeks']} of {summary['weeks']} weekly reports:** a backtest that treats each CFTC "
        f'Commitments of Traders report as public at "{RULE}" uses the report before it was public.',
        "",
        f"- Data: Legacy Futures-Only report, report dates {summary['first_week']} to {summary['last_week']} "
        f"({summary['weeks']} weekly reports).",
        "- Real release times: `seeds/release_calendar.csv`, the active row of each report date.",
        f"- The naive rule is late in {summary['late_weeks']} weeks and right in {summary['same_weeks']} weeks.",
        f"- Worst case: the report of {worst['report_date']}. Naive: {new_york(worst['naive_at'])}. "
        f"Real: {new_york(worst['known_at'])}. {round(worst['hours_early'])} hours ({days} d {hours} h) early.",
        "",
        "## Every week where the naive rule is early",
        "",
        "| report date | naive rule | real release | hours early |",
        "|---|---|---|---|",
    ]
    for week in early:
        lines.append(
            f"| {week['report_date']} | {new_york(week['naive_at'])} | {new_york(week['known_at'])} "
            f"| {round(week['hours_early'])} |"
        )
    lines += ["", "Made by `make measure` from `sql/03_naive_vs_real.sql`. The same data gives the same file."]
    return "\n".join(lines) + "\n"


def write_report() -> str:
    con = connect(RAW_FILES, SEED)
    summary = naive_vs_real(con)
    if summary["no_release"]:
        raise ValueError(f"{summary['no_release']} report weeks have no calendar row")
    early = as_dicts(con.execute("SELECT * FROM naive_vs_real WHERE hours_early > 0 ORDER BY report_date"))
    RESULT.parent.mkdir(exist_ok=True)
    RESULT.write_text(report(summary, early))
    return f"{summary['early_weeks']} of {summary['weeks']} weekly reports early; wrote {RESULT}"
