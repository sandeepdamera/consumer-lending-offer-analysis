"""Segment worksheet: auditable strata with contributions."""

from __future__ import annotations

import csv
import io
from typing import Any

import pandas as pd

from lending_analysis.analysis import OUTCOMES

from .db import load_strata
from .overview import _analysis_tables

OUTCOME_FIELDS = {
    "applications": "applications",
    "funded_loans": "funded_loans",
    "collection_events": "collection_events",
}


def _full_study_effect(outcome: str) -> dict[str, float]:
    tables = _analysis_tables()
    if outcome in OUTCOMES:
        row = tables["effects"][tables["effects"]["outcome"] == outcome].iloc[0]
    else:
        row = tables["risk_guardrail"].iloc[0]
    return {
        "effect_per_1000": float(row["effect_per_1000"]),
        "ci_low": float(row["ci95_low_per_1000"]),
        "ci_high": float(row["ci95_high_per_1000"]),
        "sample_size": int(row["sample_size"]),
    }


def list_segments(
    *,
    risk: list[str] | None = None,
    wave: list[int] | None = None,
    outcome: str = "funded_loans",
) -> dict[str, Any]:
    if outcome not in OUTCOME_FIELDS:
        raise ValueError(f"Unknown outcome: {outcome}")

    strata = load_strata()
    if risk:
        strata = strata[strata["risk"].isin(risk)]
    if wave:
        strata = strata[strata["wave"].isin(wave)]

    field = OUTCOME_FIELDS[outcome]
    grouped = strata.groupby(["risk", "wave", "example_count"]).sum().reset_index()
    pivot_mailed = grouped.pivot_table(
        index=["risk", "wave"], columns="example_count", values="mailed", aggfunc="sum"
    )
    pivot_events = grouped.pivot_table(
        index=["risk", "wave"], columns="example_count", values=field, aggfunc="sum"
    )
    for col in (1, 4):
        if col not in pivot_mailed.columns:
            pivot_mailed[col] = 0
        if col not in pivot_events.columns:
            pivot_events[col] = 0

    all_strata = load_strata()
    total_mailed = all_strata["mailed"].sum()

    rows = []
    for idx in pivot_mailed.index:
        mailed1 = int(pivot_mailed.loc[idx, 1])
        mailed4 = int(pivot_mailed.loc[idx, 4])
        events1 = int(pivot_events.loc[idx, 1])
        events4 = int(pivot_events.loc[idx, 4])
        rate1 = events1 / mailed1 if mailed1 else None
        rate4 = events4 / mailed4 if mailed4 else None
        rate_diff = (rate1 - rate4) if rate1 is not None and rate4 is not None else None
        segment_weight = (mailed1 + mailed4) / total_mailed
        contribution = (
            1000 * segment_weight * rate_diff if rate_diff is not None else None
        )
        rows.append(
            {
                "risk": idx[0],
                "wave": int(idx[1]),
                "mailed_one": mailed1,
                "mailed_four": mailed4,
                "events_one": events1,
                "events_four": events4,
                "rate_one": rate1,
                "rate_four": rate4,
                "rate_diff": rate_diff,
                "population_weight": segment_weight,
                "contribution_per_1000": contribution,
            }
        )

    filtered_total = grouped["mailed"].sum()
    if filtered_total and len(rows) < len(pivot_mailed):
        pass

    # Filtered aggregate rate difference (within selection denominator)
    sel_mailed1 = int(pivot_mailed[1].sum())
    sel_mailed4 = int(pivot_mailed[4].sum())
    sel_events1 = int(pivot_events[1].sum())
    sel_events4 = int(pivot_events[4].sum())
    filtered_effect = None
    if sel_mailed1 and sel_mailed4:
        filtered_effect = 1000 * (
            sel_events1 / sel_mailed1 - sel_events4 / sel_mailed4
        )

    return {
        "outcome": outcome,
        "rows": rows,
        "full_study_reference": _full_study_effect(outcome),
        "filtered_summary": {
            "mailed_one": sel_mailed1,
            "mailed_four": sel_mailed4,
            "raw_diff_per_1000": filtered_effect,
            "row_count": len(rows),
        },
        "contribution_sum_per_1000": sum(
            r["contribution_per_1000"] for r in rows if r["contribution_per_1000"] is not None
        )
        if not (risk or wave)
        else None,
    }


def segment_detail(risk: str, wave: int, outcome: str = "funded_loans") -> dict:
    data = list_segments(risk=[risk], wave=[wave], outcome=outcome)
    if not data["rows"]:
        raise ValueError("Segment not found")
    row = data["rows"][0]
    mailed1, mailed4 = row["mailed_one"], row["mailed_four"]
    events1, events4 = row["events_one"], row["events_four"]
    rate1 = events1 / mailed1
    rate4 = events4 / mailed4
    return {
        **row,
        "outcome": outcome,
        "worked_calculation": {
            "rate_one_formula": f"{events1} / {mailed1} = {rate1:.6f}",
            "rate_four_formula": f"{events4} / {mailed4} = {rate4:.6f}",
            "diff_per_offer": rate1 - rate4,
            "diff_per_1000_formula": f"1000 × ({rate1:.6f} − {rate4:.6f}) = {1000 * (rate1 - rate4):.4f}",
        },
    }


def segments_csv(rows: list[dict]) -> str:
    if not rows:
        return "risk,wave\n"
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()