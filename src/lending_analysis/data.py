"""Prepare aggregate experiment inputs from the pinned public campaign CSV."""

import csv
import hashlib
import io
import sqlite3
import tempfile
import urllib.request
from contextlib import closing
from pathlib import Path

SOURCE_URL = (
    "https://raw.githubusercontent.com/gsbDBI/ExperimentData/"
    "97a11199ba559f01c7b3803a1493ffa08631732e/Advertising/adcontentworth_qje.csv"
)
SOURCE_SHA256 = "6491a4e5b816f1efdf2b55b43924465582a16301181cdfac2580fc9d0440b3c9"
INPUT_SHA256 = {
    "assignment_support.csv": "a594e43d42346bfcf0b2b96d2a6a3e4aaa8f530a91169cbfe815e520196f9043",
    "rate_shown_cells.csv": "0ba189e5a7006b095738fe3f44b813ecf037c27cef3c863782a5c1210246dca3",
    "published_benchmark.csv": "d5009a3f33089f21a2bd32d634874d3b246799050511e7fdfb96b6631757670d",
}
EXPORT_QUERIES = {
    "assignment_support.csv": """
        SELECT * FROM assignment_support
        ORDER BY risk, wave, rate_shown, example_count
    """,
    "rate_shown_cells.csv": """
        SELECT * FROM rate_shown_cells
        ORDER BY risk, wave, example_count, monthly_rate_pct, deadline
    """,
}


def validate_inputs(input_dir: Path) -> None:
    """Verify the three curated inputs, including headers, counts and row order."""
    for name, expected in INPUT_SHA256.items():
        path = Path(input_dir) / name
        if not path.is_file():
            raise FileNotFoundError(f"Missing research input: {path}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Input checksum mismatch: {name}. Use the pinned study snapshot.")


def _mailer_values(row: dict[str, str]) -> tuple:
    wave = int(row["wave"])
    applied, funded = int(row["applied"]), int(row["tookup"])
    if not 0 <= funded <= applied <= 1:
        raise ValueError("Inconsistent application or funding flags")
    status = row["badacct_last"]
    if (funded and status not in ("0", "1")) or (not funded and status):
        raise ValueError("Collections flag inconsistent with receipt of study loan")
    # The adverse event concerns the study loan. A recipient who did not take it
    # contributes no event to a per-mailed-recipient denominator.
    adverse = int(status) if funded else 0
    if wave == 1:
        if row["oneln_trt"] or row["intshown"]:
            raise ValueError("Unexpected creative assignment in pilot")
        return wave, row["risk"], None, None, None, None, None, None, applied, funded, adverse

    if wave not in (2, 3) or row["risk"] not in {"LOW", "MEDIUM", "HIGH"}:
        raise ValueError("Unknown campaign wave or baseline risk")
    shown, one_example = int(row["intshown"]), int(row["oneln_trt"])
    deadlines = tuple(int(row[k]) for k in ("deadlinelong", "deadlinemed", "deadlineshortext"))
    if any(flag not in (0, 1) for flag in (shown, one_example, *deadlines)) or sum(deadlines) > 1:
        raise ValueError("Invalid display, layout or deadline assignment")
    price = float(row["offer4"])
    if not 3.25 <= price <= 11.75:
        raise ValueError("Monthly offer outside the published price range")
    return wave, row["risk"], shown, 1 if one_example else 4, price, *deadlines, applied, funded, adverse


def prepare_inputs(input_dir: Path, sql_dir: Path, *, source_csv: Path | None = None) -> None:
    """Rebuild both derived tables. A local raw CSV skips all network access.

    With source_csv omitted this explicitly requested operation downloads the
    pinned mirror file. The transcribed journal benchmark ships separately.
    """
    input_dir, sql_dir = Path(input_dir), Path(sql_dir)
    if source_csv is None:
        with urllib.request.urlopen(SOURCE_URL, timeout=90) as response:
            raw = response.read()
    else:
        raw = Path(source_csv).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Raw campaign CSV checksum mismatch")

    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    input_dir.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(":memory:")) as db, tempfile.TemporaryDirectory(dir=input_dir) as tmp:
        db.executescript((sql_dir / "schema.sql").read_text(encoding="utf-8"))
        db.executemany("INSERT INTO mailers VALUES (?,?,?,?,?,?,?,?,?,?,?)", map(_mailer_values, reader))
        db.executescript((sql_dir / "aggregate.sql").read_text(encoding="utf-8"))
        waves = db.execute("SELECT wave, COUNT(*) FROM mailers GROUP BY wave ORDER BY wave").fetchall()
        if waves != [(1, 4974), (2, 20996), (3, 32198)]:
            raise ValueError(f"Unexpected wave counts: {waves}")
        totals = db.execute("SELECT COUNT(*), SUM(application), SUM(funded) FROM creative").fetchone()
        if totals != (53194, 4522, 3944):
            raise ValueError(f"Unexpected full creative campaign totals: {totals}")

        for name, query in EXPORT_QUERIES.items():
            path = Path(tmp) / name
            cursor = db.execute(query)
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow([column[0] for column in cursor.description])
                writer.writerows(cursor)
            if hashlib.sha256(path.read_bytes()).hexdigest() != INPUT_SHA256[name]:
                raise ValueError(f"Rebuilt aggregate does not match the pinned research input: {name}")
        for name in EXPORT_QUERIES:
            (Path(tmp) / name).replace(input_dir / name)
