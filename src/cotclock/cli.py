"""Command line: uv run cotclock fetch --since 2022-01-01"""

import argparse
from datetime import UTC, date, datetime
from pathlib import Path

import httpx

from cotclock.calendar import normal_release, report_dates
from cotclock.cftc import fetch_pages, load_markets, save_raw, where_clause
from cotclock.measure import write_report


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="cotclock")
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", help="download Legacy futures-only rows and save them as raw Parquet")
    fetch.add_argument("--since", type=date.fromisoformat, default=date(2022, 1, 1), help="first report date")
    normal = commands.add_parser("normal-rows", help="print a normal calendar row for each report date in data/")
    normal.add_argument("--since", type=date.fromisoformat, required=True, help="first report date")
    normal.add_argument("--until", type=date.fromisoformat, required=True, help="last report date")
    commands.add_parser("measure", help="compare the naive release rule with the calendar; write results/naive_lag.md")
    args = parser.parse_args(argv)

    if args.command == "measure":
        print(write_report())
        return

    if args.command == "normal-rows":
        for report_date in report_dates(args.since, args.until):
            print(f"{report_date},{normal_release(report_date):%Y-%m-%d %H:%M},normal,,,,")
        return

    markets = load_markets(Path("config/markets.csv"))
    where = where_clause([market.code for market in markets], args.since)
    with httpx.Client(timeout=60) as client:
        rows = [row for page in fetch_pages(client, where) for row in page]
    path = save_raw(rows, Path("data/raw/legacy_fo"), datetime.now(UTC))
    print(f"saved {len(rows)} rows for {len(markets)} markets to {path}")
