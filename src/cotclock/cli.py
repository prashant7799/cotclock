"""Command line: uv run cotclock fetch --since 2022-01-01"""

import argparse
from datetime import UTC, date, datetime
from pathlib import Path

import httpx

from cotclock.cftc import fetch_pages, load_markets, save_raw, where_clause


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="cotclock")
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", help="download Legacy futures-only rows and save them as raw Parquet")
    fetch.add_argument("--since", type=date.fromisoformat, default=date(2022, 1, 1), help="first report date")
    args = parser.parse_args(argv)

    markets = load_markets(Path("config/markets.csv"))
    where = where_clause([market.code for market in markets], args.since)
    with httpx.Client(timeout=60) as client:
        rows = [row for page in fetch_pages(client, where) for row in page]
    path = save_raw(rows, Path("data/raw/legacy_fo"), datetime.now(UTC))
    print(f"saved {len(rows)} rows for {len(markets)} markets to {path}")
