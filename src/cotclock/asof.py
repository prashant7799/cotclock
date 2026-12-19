"""Run the SQL files in sql/ on raw Parquet files and the release calendar."""

from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"  # src/cotclock/asof.py -> the repo root


def read_sql(name: str) -> str:
    return (SQL_DIR / name).read_text()


def connect(raw_files: str, seed: Path) -> duckdb.DuckDBPyConnection:
    """An in-memory database with three views: raw, calendar and positions_known."""
    con = duckdb.connect()
    con.read_parquet(raw_files).create_view("raw")
    con.read_csv(str(seed)).create_view("calendar")
    con.execute(read_sql("01_positions_known.sql"))
    return con


def as_dicts(result: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    names = [column[0] for column in result.description]
    return [dict(zip(names, row, strict=True)) for row in result.fetchall()]


def as_of(con: duckdb.DuckDBPyConnection, when: datetime) -> list[dict[str, Any]]:
    """The newest row per market that was already public at that moment."""
    if when.tzinfo is None:
        raise ValueError("as_of needs a time zone")
    return as_dicts(con.execute(read_sql("02_as_of.sql"), {"as_of": when}))


def naive_vs_real(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """The summary row of sql/03. The view naive_vs_real stays for more queries."""
    return as_dicts(con.execute(read_sql("03_naive_vs_real.sql")))[0]
