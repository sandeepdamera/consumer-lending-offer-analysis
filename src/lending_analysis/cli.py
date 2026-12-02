"""Local entry points for the lending study."""
import argparse
import hashlib
import json
import os
import shutil
import sysconfig
from pathlib import Path
from tempfile import TemporaryDirectory

from .analysis import run_analysis
from .dashboard import build_dashboard
from .data import prepare_inputs, validate_inputs
from .reporting import write_findings


def resource_root() -> Path:
    checkout = Path(__file__).resolve().parents[2]
    installed = Path(sysconfig.get_path("data")) / "share" / "consumer-lending-offer-analysis"
    for root in (checkout, installed):
        if (root / "data" / "provenance.json").is_file():
            return root
    raise FileNotFoundError("Missing study resources. Install from the complete project folder.")


def build_study(inputs: Path, output: Path) -> None:
    """Stage the complete run, then replace generated files. The manifest is published last."""
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output, prefix=".lending-run-") as temporary:
        staging = Path(temporary)
        tables = staging / "tables"
        tables.mkdir()
        results = run_analysis(inputs, tables)
        write_findings(results, staging / "findings.md")
        build_dashboard(tables, staging / "dashboard.html")
        files = sorted(path.relative_to(staging) for path in staging.rglob("*") if path.is_file())
        hashes = {path.as_posix(): hashlib.sha256((staging / path).read_bytes()).hexdigest() for path in files}
        manifest = Path("manifest.json")
        (staging / manifest).write_text(json.dumps({"sha256": hashes}, indent=2) + "\n", encoding="utf-8")
        for path in [*files, manifest]:
            destination = output / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staging / path, destination)
    print(f"Dashboard: {output.resolve() / 'dashboard.html'}")
    print(f"Decision brief: {output.resolve() / 'findings.md'}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate one versus four loan examples in a randomized mail campaign.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Rebuild results and dashboard from the bundled aggregate inputs.")
    run.add_argument("--output-dir", type=Path, default=Path("outputs"))
    run.add_argument("--input-dir", type=Path)
    commands.add_parser("validate", help="Verify the supplied reference inputs.")
    prep = commands.add_parser("prepare", help="Regenerate aggregate counts from the pinned raw study data.")
    prep.add_argument("--input-dir", type=Path, help="Destination for all three validated inputs (defaults to the bundled inputs).")
    source = prep.add_mutually_exclusive_group(required=True)
    source.add_argument("--source-csv", type=Path, help="Pinned raw CSV already downloaded to this computer.")
    source.add_argument("--download", action="store_true", help="Download the pinned CSV and check its SHA-256.")
    args = parser.parse_args()
    try:
        root = resource_root()
        inputs = getattr(args, "input_dir", None) or root / "data" / "input"
        if args.command == "run":
            build_study(inputs, args.output_dir)
        elif args.command == "prepare":
            inputs.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=inputs, prefix=".prepare-") as temporary:
                staging = Path(temporary)
                benchmark = "published_benchmark.csv"
                shutil.copyfile(root / "data" / "input" / benchmark, staging / benchmark)
                prepare_inputs(staging, root / "sql", source_csv=args.source_csv)
                validate_inputs(staging)
                for snapshot in sorted(staging.glob("*.csv")):
                    os.replace(snapshot, inputs / snapshot.name)
            print(f"Rebuilt and verified aggregate inputs in {inputs}")
        else:
            validate_inputs(inputs)
            print("Verified the aggregate input snapshot.")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    return 0
