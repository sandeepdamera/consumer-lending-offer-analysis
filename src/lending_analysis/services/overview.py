"""Overview metrics: raw and risk-adjusted layout comparisons."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from lending_analysis.analysis import OUTCOMES, analyze_tables, stratified_effect
from lending_analysis.data import validate_inputs

from .db import INPUT_DIR, load_strata

LAYOUT_LABELS = {1: "One example", 4: "Four examples"}
OUTCOME_LABELS = {
    "applications": "Applications",
    "funded_loans": "Funded loans",
    "collection_events": "Collections events",
}


def _analysis_tables() -> dict[str, pd.DataFrame]:
    validate_inputs(INPUT_DIR)
    cells = pd.read_csv(INPUT_DIR / "rate_shown_cells.csv")
    support = pd.read_csv(INPUT_DIR / "assignment_support.csv")
    published = pd.read_csv(INPUT_DIR / "published_benchmark.csv")
    return analyze_tables(cells, support, published)


def build_overview(outcome: str = "funded_loans", mode: str = "adjusted") -> dict:
    if outcome not in (*OUTCOMES, "collection_events"):
        raise ValueError(f"Unknown outcome: {outcome}")
    if mode not in ("raw", "adjusted"):
        raise ValueError("mode must be raw or adjusted")

    tables = _analysis_tables()
    arms = tables["strata"]
    observed = tables["observed_arms"].set_index("example_count")
    effects = tables["effects"]
    guardrail = tables["risk_guardrail"].iloc[0]

    effect_row = (
        effects[effects["outcome"] == outcome].iloc[0]
        if outcome in OUTCOMES
        else guardrail
    )

    strata = load_strata()
    risk_distribution = (
        strata.groupby(["risk", "example_count"])["mailed"].sum().unstack(fill_value=0)
    )

    if mode == "raw":
        rates = {
            int(layout): float(observed.loc[layout, f"{outcome}_rate"])
            if outcome in OUTCOMES
            else float(observed.loc[layout, "collection_events"] / observed.loc[layout, "mailed"])
            for layout in (1, 4)
        }
        counts = {
            int(layout): {
                "mailed": int(observed.loc[layout, "mailed"]),
                "events": int(
                    observed.loc[layout, outcome]
                    if outcome in OUTCOMES
                    else observed.loc[layout, "collection_events"]
                ),
            }
            for layout in (1, 4)
        }
        diff_per_1000 = 1000 * (rates[1] - rates[4])
        ci = None
        interpretation = (
            "Raw rates divide events by all assigned offers in each layout arm, "
            "without reweighting risk or mailing wave."
        )
    else:
        rates = {
            1: float(effect_row["one_rate"]),
            4: float(effect_row["four_rate"]),
        }
        counts = None
        diff_per_1000 = float(effect_row["effect_per_1000"])
        ci = {
            "low": float(effect_row["ci95_low_per_1000"]),
            "high": float(effect_row["ci95_high_per_1000"]),
        }
        interpretation = (
            "Risk-adjusted rates standardize both layouts to the same combined "
            "risk and mailing-wave distribution across eligible offers."
        )

    collections_effect = guardrail
    risk_bars = []
    for risk in sorted(risk_distribution.index.unique()):
        row = risk_distribution.loc[risk] if risk in risk_distribution.index else {}
        one = int(row.get(1, 0))
        four = int(row.get(4, 0))
        total = one + four
        risk_bars.append(
            {
                "risk": risk,
                "one_example_mailed": one,
                "four_examples_mailed": four,
                "one_share_pct": 100 * one / total if total else 0,
                "four_share_pct": 100 * four / total if total else 0,
            }
        )

    return {
        "eligible_offers": int(effect_row["sample_size"]),
        "outcome": outcome,
        "outcome_label": OUTCOME_LABELS.get(outcome, outcome),
        "mode": mode,
        "layout_rates": [
            {
                "example_count": layout,
                "label": LAYOUT_LABELS[layout],
                "rate": rates[layout],
                "rate_pct": 100 * rates[layout],
            }
            for layout in (1, 4)
        ],
        "difference_per_1000": diff_per_1000,
        "confidence_interval_per_1000": ci,
        "underlying_counts": counts,
        "interpretation": interpretation,
        "analysis_basis": str(effect_row["analysis_basis"]),
        "collections": {
            "outcome_label": OUTCOME_LABELS["collection_events"],
            "period": str(collections_effect["period"]),
            "effect_per_1000": float(collections_effect["effect_per_1000"]),
            "ci95_low_per_1000": float(collections_effect["ci95_low_per_1000"]),
            "ci95_high_per_1000": float(collections_effect["ci95_high_per_1000"]),
            "one_rate_pct": 100 * float(collections_effect["one_rate"]),
            "four_rate_pct": 100 * float(collections_effect["four_rate"]),
            "profitability_note": (
                "A higher funding rate does not imply higher profit. Collections "
                "events are measured on a different follow-up horizon and remain uncertain."
            ),
        },
        "risk_distribution": risk_bars,
        "high_risk_shares": {
            int(row["example_count"]): float(row["high_risk_share"])
            for _, row in tables["observed_arms"].iterrows()
        },
    }


def build_adjusted_decomposition(outcome: str = "funded_loans") -> dict:
    """Show how stratum weights and rates produce the adjusted estimate."""
    strata = load_strata()
    grouped = strata.groupby(["risk", "wave", "example_count"]).sum().reset_index()
    arms = grouped.groupby(["risk", "wave", "example_count"]).sum()
    pivot_mailed = arms["mailed"].unstack("example_count")
    pivot_events = arms[outcome].unstack("example_count")
    total = pivot_mailed.sum().sum()
    weights = (pivot_mailed[1] + pivot_mailed[4]) / total
    rate1 = pivot_events[1] / pivot_mailed[1]
    rate4 = pivot_events[4] / pivot_mailed[4]
    weighted_one = (rate1 * weights).sum()
    weighted_four = (rate4 * weights).sum()
    return {
        "outcome": outcome,
        "total_offers": int(total),
        "weighted_one_rate": float(weighted_one),
        "weighted_four_rate": float(weighted_four),
        "effect_per_1000": 1000 * float(weighted_one - weighted_four),
        "steps": [
            {
                "risk": risk,
                "wave": int(wave),
                "weight": float(weights.loc[(risk, wave)]),
                "rate_one": float(rate1.loc[(risk, wave)]),
                "rate_four": float(rate4.loc[(risk, wave)]),
                "rate_diff": float(rate1.loc[(risk, wave)] - rate4.loc[(risk, wave)]),
                "contribution_per_1000": 1000
                * float(weights.loc[(risk, wave)] * (rate1.loc[(risk, wave)] - rate4.loc[(risk, wave)])),
            }
            for risk, wave in weights.index
        ],
    }