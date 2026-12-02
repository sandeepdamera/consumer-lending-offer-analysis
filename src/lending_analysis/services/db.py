"""SQLite persistence: study aggregates and saved pilot scenarios."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

from lending_analysis.data import validate_inputs

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB = ROOT / "data" / "lending_analytics.db"
INPUT_DIR = ROOT / "data" / "input"
APP_SCHEMA = ROOT / "sql" / "app_schema.sql"


def get_db_path() -> Path:
    return DEFAULT_DB


@contextmanager
def connection(db_path: Path | None = None):
    path = Path(db_path or DEFAULT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_database(db_path: Path | None = None, *, refresh_study: bool = True) -> Path:
    """Create app schema, load verified study strata, preserve saved scenarios."""
    path = Path(db_path or DEFAULT_DB)
    validate_inputs(INPUT_DIR)
    with connection(path) as conn:
        conn.executescript(APP_SCHEMA.read_text(encoding="utf-8"))
        if refresh_study:
            strata = _build_strata_frame()
            conn.execute("DELETE FROM study_strata")
            strata.to_sql("study_strata", conn, if_exists="append", index=False)
    return path


def _build_strata_frame() -> pd.DataFrame:
    cells = pd.read_csv(INPUT_DIR / "rate_shown_cells.csv")
    arms = (
        cells.groupby(["risk", "wave", "example_count"])[
            ["mailed", "applications", "funded_loans", "collection_events"]
        ]
        .sum()
        .reset_index()
    )
    return arms


def load_strata(db_path: Path | None = None) -> pd.DataFrame:
    with connection(db_path) as conn:
        return pd.read_sql("SELECT * FROM study_strata ORDER BY risk, wave, example_count", conn)