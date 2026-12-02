"""Exercise the installed CLI, result exports, and portable dashboard together."""

import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from lending_analysis.dashboard import build_dashboard


ROOT = Path(__file__).resolve().parents[1]


class DashboardMarkup(HTMLParser):
    """Read the embedded analysis data and record external asset references."""

    def __init__(self):
        super().__init__()
        self.inside_data = False
        self.data_chunks = []
        self.external_assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("id") == "study-data":
            self.inside_data = True
        if tag in ("img", "script", "link"):
            url = attrs.get("src") or attrs.get("href", "")
            if url.startswith(("http:", "https:", "//")):
                self.external_assets.append(url)

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside_data = False

    def handle_data(self, text):
        if self.inside_data:
            self.data_chunks.append(text)


class WorkflowTests(unittest.TestCase):
    def test_cli_rebuilds_a_portable_dashboard_and_repeats_its_results(self):
        env = os.environ.copy()
        # Optional source refresh is intentionally absent from a normal run.
        # Existing proxy settings must not accidentally permit such a download.
        env.update({key: "http://127.0.0.1:1" for key in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY")})
        env.update({"no_proxy": "", "NO_PROXY": ""})
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "results with spaces"
            command = [sys.executable, "-m", "lending_analysis", "run", "--output-dir", str(output)]

            def run_cli():
                result = subprocess.run(
                    command, cwd=ROOT, env=env, capture_output=True, text=True, timeout=75
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            run_cli()
            html = output / "dashboard.html"
            markup = DashboardMarkup()
            markup.feed(html.read_text(encoding="utf-8"))
            self.assertFalse(markup.external_assets)
            payload = json.loads("".join(markup.data_chunks))
            with (output / "tables" / "effects.csv").open(encoding="utf-8", newline="") as stream:
                by_outcome = {row["outcome"]: float(row["effect_per_1000"]) for row in csv.DictReader(stream)}
            shown = {row["outcome"]: row["effect_per_1000"] for row in payload["effects"]}
            self.assertEqual(shown, by_outcome)
            self.assertLess(payload["collections"][0]["ci95_low_per_1000"], 0)
            self.assertGreater(payload["collections"][0]["ci95_high_per_1000"], 0)
            manifest_path = output / "manifest.json"
            checksums = json.loads(manifest_path.read_text(encoding="utf-8"))["sha256"]
            exports = list((output / "tables").glob("*.csv"))
            self.assertCountEqual(
                checksums, [f"tables/{p.name}" for p in exports] + ["dashboard.html", "findings.md"]
            )
            before = {path: path.read_bytes() for path in [html, manifest_path, output / "findings.md", *exports]}
            for path, expected in checksums.items():
                self.assertEqual(hashlib.sha256(before[output / path]).hexdigest(), expected)
            run_cli()
            for path, contents in before.items():
                self.assertEqual(path.read_bytes(), contents, path.name)

    def test_invalid_snapshot_does_not_overwrite_an_existing_cli_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad_inputs = folder / "input"
            shutil.copytree(ROOT / "data" / "input", bad_inputs)
            table = bad_inputs / "assignment_support.csv"
            table.write_bytes(table.read_bytes() + b"\n")
            output = folder / "reports"
            output.mkdir()
            report = output / "findings.md"
            report.write_text("previous result", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "lending_analysis", "run", "--input-dir", str(bad_inputs),
                 "--output-dir", str(output)],
                cwd=ROOT, capture_output=True, text=True, timeout=75,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("checksum", result.stderr.lower())
            self.assertEqual(report.read_text(encoding="utf-8"), "previous result")
            self.assertEqual(list(output.iterdir()), [report])

    def test_missing_dashboard_input_preserves_previous_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            existing = folder / "report.html"
            existing.write_text("previous valid report", encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                build_dashboard(folder, existing)
            self.assertEqual(existing.read_text(encoding="utf-8"), "previous valid report")
