"""Fetch CFTC Commitments of Traders rows from the public API."""

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

URL = "https://publicreporting.cftc.gov/resource/6dca-aqww.json"  # Legacy report, futures only
CODE_PATTERN = re.compile(r"[0-9A-Z]{6}")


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
