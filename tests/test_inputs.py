"""Trust boundary and SQL selection checks. Tests never download customer records."""

import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from lending_analysis.data import prepare_inputs, validate_inputs


ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "data" / "input"


class InputIntegrityTests(unittest.TestCase):
    def test_snapshot_passes_but_even_one_changed_byte_is_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "input"
            shutil.copytree(INPUTS, copy)
            validate_inputs(copy)
            table = copy / "rate_shown_cells.csv"
            table.write_bytes(table.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "checksum"):
                validate_inputs(copy)

    def test_incorrect_raw_source_leaves_existing_inputs_intact(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "input"
            shutil.copytree(INPUTS, copy)
            before = {f.name: f.read_bytes() for f in copy.glob("*.csv")}
            bad = Path(folder) / "incorrect.csv"
            bad.write_text("unrecognized file\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "checksum"):
                prepare_inputs(copy, ROOT / "sql", source_csv=bad)
            self.assertEqual(before, {f.name: f.read_bytes() for f in copy.glob("*.csv")})

    def test_sql_excludes_pilot_and_preserves_zero_support(self):
        # A pilot customer, two replicate eligible offers, and a hidden-rate
        # offer form a hand-checkable fixture using the source ingestion schema.
        records = [
            (1, "HIGH", None, None, None, None, None, None, 0, 0, 0),
            (2, "HIGH", 1, 1, 5.0, 0, 1, 0, 1, 1, 0),
            (2, "HIGH", 1, 1, 5.0, 0, 1, 0, 0, 0, 0),
            (2, "HIGH", 0, 1, 8.0, 1, 0, 0, 1, 1, 1),
        ]
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
            db.executemany("INSERT INTO mailers VALUES (?,?,?,?,?,?,?,?,?,?,?)", records)
            db.executescript((ROOT / "sql" / "aggregate.sql").read_text(encoding="utf-8"))
            counts = db.execute(
                "SELECT rate_shown, example_count, mailed FROM assignment_support "
                "ORDER BY rate_shown, example_count"
            ).fetchall()
            self.assertEqual(counts, [(0, 1, 1), (0, 4, 0), (1, 1, 2), (1, 4, 0)])
            shown = db.execute(
                "SELECT deadline, mailed, applications, funded_loans, collection_events "
                "FROM rate_shown_cells"
            ).fetchall()
            self.assertEqual(shown, [("medium", 2, 1, 1, 0)])
