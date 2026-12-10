"""Fetch CFTC Commitments of Traders rows from the public API."""

import csv
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import duckdb
import httpx

URL = "https://publicreporting.cftc.gov/resource/6dca-aqww.json"  # Legacy report, futures only
PAGE_SIZE = 1000
CODE_PATTERN = re.compile(r"[0-9A-Z]{6}")

Row = dict[str, Any]


@dataclass(frozen=True)
class Market:
    code: str
    short_name: str
    asset_class: str


def load_markets(path: Path) -> list[Market]:
    with path.open(newline="") as f:
        return [Market(**line) for line in csv.DictReader(f)]


def where_clause(codes: list[str], since: date) -> str:
    for code in codes:
        if not CODE_PATTERN.fullmatch(code):
            raise ValueError(f"not a CFTC contract code: {code!r}")
    quoted = ",".join(f"'{code}'" for code in codes)
    return f"cftc_contract_market_code in({quoted}) AND report_date_as_yyyy_mm_dd >= '{since.isoformat()}'"


def fetch_pages(client: httpx.Client, where: str, page_size: int = PAGE_SIZE) -> Iterator[list[Row]]:
    offset = 0
    while True:
        params: dict[str, str | int] = {"$where": where, "$order": "id", "$limit": page_size, "$offset": offset}
        response = client.get(URL, params=params)
        response.raise_for_status()
        page: list[Row] = response.json()
        if page:
            yield page
        if len(page) < page_size:
            return
        offset += page_size


def save_raw(rows: list[Row], out_dir: Path, fetched_at: datetime) -> Path:
    if fetched_at.tzinfo is None:
        raise ValueError("fetched_at needs a time zone")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"fetched_{fetched_at.astimezone(UTC):%Y%m%dT%H%M%SZ}.parquet"
    con = duckdb.connect()
    con.execute("CREATE TABLE raw (fetched_at TIMESTAMPTZ, row JSON)")
    con.executemany("INSERT INTO raw VALUES (?, ?)", [(fetched_at, json.dumps(row)) for row in rows])
    con.table("raw").write_parquet(str(path))
    con.close()
    return path
