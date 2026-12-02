"""Excel workbook, CSV, Markdown brief, and static HTML exports."""

from __future__ import annotations

import io
from pathlib import Path

import xlsxwriter

from ..data import validate_inputs
from .db import INPUT_DIR, ROOT
from .overview import build_overview
from .pilot import calculate_pilot, validate_pilot_inputs
from .segments import list_segments

SHEETS = ("Read Me", "Offer Summary", "Segment Detail", "Pilot Economics", "Data Dictionary")


def build_workbook(
    pilot_payload: dict | None = None,
    segment_filters: dict | None = None,
) -> bytes:
    validate_inputs(INPUT_DIR)
    overview = build_overview("funded_loans", "adjusted")
    raw = build_overview("funded_loans", "raw")
    outcome = (segment_filters or {}).get("outcome", "funded_loans")
    risk = (segment_filters or {}).get("risk")
    wave = (segment_filters or {}).get("wave")
    segments = list_segments(
        risk=risk,
        wave=[int(w) for w in wave] if wave else None,
        outcome=outcome,
    )
    if pilot_payload is None:
        pilot_payload = {
            "offer_volume": 50000,
            "contribution_per_loan": 120,
            "loss_per_collection": 800,
            "rollout_cost": 25000,
        }
    pilot = calculate_pilot(validate_pilot_inputs(pilot_payload))

    buffer = io.BytesIO()
    wb = xlsxwriter.Workbook(buffer, {"in_memory": True})
    pct = wb.add_format({"num_format": "0.00%"})
    num = wb.add_format({"num_format": "#,##0.00"})
    money = wb.add_format({"num_format": "$#,##0.00"})
    header = wb.add_format({"bold": True, "bg_color": "#1e293b", "font_color": "#ffffff"})

    readme = wb.add_worksheet("Read Me")
    readme.write("A1", "Lending Offer Analytics Workbook")
    readme.write("A3", "Source: Bertrand et al. consumer lending offer experiment (rate-shown sample)")
    readme.write("A4", f"Eligible offers: {overview['eligible_offers']:,}")
    readme.write("A6", "Sheets document observed vs risk-adjusted funding and pilot projections.")

    summary = wb.add_worksheet("Offer Summary")
    summary.freeze_panes(1, 0)
    summary.write_row("A1", ["Metric", "One example", "Four examples", "Notes"], header)
    summary.write("A2", "Raw funded rate")
    summary.write("B2", raw["layout_rates"][0]["rate"], pct)
    summary.write("C2", raw["layout_rates"][1]["rate"], pct)
    summary.write("A3", "Adjusted funded rate")
    summary.write("B3", overview["layout_rates"][0]["rate"], pct)
    summary.write("C3", overview["layout_rates"][1]["rate"], pct)
    summary.write("A4", "Adjusted difference per 1,000")
    summary.write("B4", overview["difference_per_1000"], num)

    detail = wb.add_worksheet("Segment Detail")
    detail.freeze_panes(1, 0)
    cols = [
        "risk",
        "wave",
        "mailed_one",
        "mailed_four",
        "events_one",
        "events_four",
        "rate_one",
        "rate_four",
        "rate_diff",
        "population_weight",
        "contribution_per_1000",
    ]
    detail.write_row(0, 0, cols, header)
    for i, row in enumerate(segments["rows"], start=1):
        detail.write_row(i, 0, [row.get(c) for c in cols])
    detail.autofilter(0, 0, max(len(segments["rows"]), 1), len(cols) - 1)

    pilot_ws = wb.add_worksheet("Pilot Economics")
    pilot_ws.write("A1", "Assumption", header)
    pilot_ws.write("B1", "Value", header)
    pilot_ws.write("A2", "Offer volume")
    pilot_ws.write("B2", pilot["inputs"]["offer_volume"])
    pilot_ws.write("A3", "Contribution per funded loan ($)")
    pilot_ws.write("B3", pilot["inputs"]["contribution_per_loan"], money)
    pilot_ws.write("A4", "Loss per collections event ($)")
    pilot_ws.write("B4", pilot["inputs"]["loss_per_collection"], money)
    pilot_ws.write("A5", "Rollout cost ($)")
    pilot_ws.write("B5", pilot["inputs"]["rollout_cost"], money)
    pilot_ws.write("A7", "Funding lift per 1,000 (historical, adjusted)")
    pilot_ws.write("B7", pilot["historical_estimates"]["funding_diff_per_1000"])
    pilot_ws.write("A8", "Collections lift per 1,000 (historical, adjusted)")
    pilot_ws.write("B8", pilot["historical_estimates"]["collections_diff_per_1000"])
    pilot_ws.write("A10", "Additional fundings", header)
    pilot_ws.write_formula("B10", "=B2*B7/1000", num)
    pilot_ws.write("A11", "Incremental collections")
    pilot_ws.write_formula("B11", "=B2*B8/1000", num)
    pilot_ws.write("A12", "Gross contribution")
    pilot_ws.write_formula("B12", "=B10*B3", money)
    pilot_ws.write("A13", "Collection cost")
    pilot_ws.write_formula("B13", "=B11*B4", money)
    pilot_ws.write("A14", "Net contribution")
    pilot_ws.write_formula("B14", "=B12-B13-B5", money)
    pilot_ws.write("A15", "Break-even rollout cost")
    pilot_ws.write_formula("B15", "=B12-B13", money)

    dictionary = wb.add_worksheet("Data Dictionary")
    dictionary.write_row(
        "A1",
        ["Field", "Definition"],
        header,
    )
    dict_rows = [
        ("mailed", "Assigned offers (denominator includes non-responders)"),
        ("funded_loans", "Loans funded by assigned mailer deadline"),
        ("collection_events", "Adverse account status on study loan (follow-up horizon)"),
        ("effect_per_1000", "Layout difference per 1,000 assigned offers"),
        ("population_weight", "Segment share of eligible rate-shown offers"),
    ]
    for i, (field, definition) in enumerate(dict_rows, start=1):
        dictionary.write(i, 0, field)
        dictionary.write(i, 1, definition)

    wb.close()
    buffer.seek(0)
    return buffer.read()


def build_decision_brief(scenario: dict | None = None) -> str:
    overview = build_overview("funded_loans", "adjusted")
    raw = build_overview("funded_loans", "raw")
    lines = [
        "# Lending Offer Analytics — Decision Brief",
        "",
        "## Executive summary",
        f"- Eligible offers (rate shown): **{overview['eligible_offers']:,}**",
        f"- Raw funded rate: one example {raw['layout_rates'][0]['rate_pct']:.2f}% vs "
        f"four examples {raw['layout_rates'][1]['rate_pct']:.2f}%",
        f"- Risk-adjusted difference: **{overview['difference_per_1000']:.2f}** funded loans "
        f"per 1,000 offers (95% CI {overview['confidence_interval_per_1000']['low']:.2f} "
        f"to {overview['confidence_interval_per_1000']['high']:.2f})",
        "",
        "## Profitability",
        overview["collections"]["profitability_note"],
        "",
    ]
    if scenario:
        pilot = calculate_pilot(validate_pilot_inputs(scenario))
        lines.extend(
            [
                "## Pilot projection (assumptions)",
                f"- Net contribution: ${pilot['projections']['net_contribution']:,.2f}",
                f"- Break-even rollout: ${pilot['projections']['break_even_rollout_cost']:,.2f}",
                "",
            ]
        )
    lines.append("## Citation")
    lines.append("Bertrand, Karlan, Mullainathan, Shafir, & Thornton (2010). QJE.")
    return "\n".join(lines)


def offline_html_path() -> Path:
    for candidate in (ROOT / "outputs" / "dashboard.html", ROOT / "reports" / "dashboard.html"):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Offline dashboard not found. Run: python -m lending_analysis run")