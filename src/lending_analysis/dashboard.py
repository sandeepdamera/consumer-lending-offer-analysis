"""Render the experiment's aggregate results as a self-contained HTML document."""

import csv
from importlib.resources import files
import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile


def _read_records(path: Path, fields: dict[str, type]) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        missing = fields.keys() - set(rows.fieldnames or ())
        if missing:
            raise ValueError(f"{path.name} is missing columns: {', '.join(sorted(missing))}")
        records = []
        for line, row in enumerate(rows, start=2):
            try:
                record = {name: parse(row[name]) for name, parse in fields.items()}
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{path.name}: invalid value on line {line}") from exc
            if any(isinstance(value, float) and not math.isfinite(value) for value in record.values()):
                raise ValueError(f"{path.name}: nonfinite number on line {line}")
            records.append(record)
        if not records:
            raise ValueError(f"{path.name} has no data rows")
        return records


def build_dashboard(results_dir: Path, destination: Path) -> Path:
    """Embed the five analysis result tables and replace the report atomically."""
    results_dir, destination = Path(results_dir), Path(destination)
    stats = {
        "outcome": str, "effect_per_1000": float, "ci95_low_per_1000": float,
        "ci95_high_per_1000": float, "sample_size": int,
    }
    rates = {**stats, "one_rate": float, "four_rate": float}
    counts = {"example_count": int, "mailed": int, "applications": int, "funded_loans": int}
    tables = {
        "effects": _read_records(results_dir / "effects.csv", rates),
        "arms": _read_records(results_dir / "observed_arms.csv", {**counts, "high_risk_share": float}),
        "sensitivity": _read_records(results_dir / "adjusted_sensitivity.csv", {**stats, "contrast": str}),
        "collections": _read_records(results_dir / "risk_guardrail.csv", rates),
        "strata": _read_records(results_dir / "strata.csv", {**counts, "risk": str, "wave": int}),
    }
    outcomes = {"applications", "funded_loans"}
    if len(tables["effects"]) != 2 or {row["outcome"] for row in tables["effects"]} != outcomes:
        raise ValueError("Expected one application and one funded loan effect")
    if len(tables["arms"]) != 2 or {row["example_count"] for row in tables["arms"]} != {1, 4}:
        raise ValueError("Expected both observed treatment arms")
    if len(tables["collections"]) != 1 or tables["collections"][0]["outcome"] != "collection_events":
        raise ValueError("Expected one collections estimate")
    contrasts = sorted(row["outcome"] for row in tables["sensitivity"] if row["contrast"] == "one versus four examples")
    if contrasts != sorted(outcomes):
        raise ValueError("Expected sensitivity estimates for applications and funded loans")

    # A data script element is raw text in HTML. Escape the delimiter characters
    # so data strings cannot close the element or become HTML markup.
    encoded = json.dumps(tables, allow_nan=False, separators=(",", ":"))
    encoded = encoded.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    template = files(__package__).joinpath("templates", "dashboard.html").read_text(encoding="utf-8")
    placeholder = "__LENDING_DATA__"
    if template.count(placeholder) != 1:
        raise RuntimeError("Dashboard template requires a single payload placeholder")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent, delete=False)
    temporary = Path(temp.name)
    try:
        with temp:
            temp.write(template.replace(placeholder, encoded))
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination
