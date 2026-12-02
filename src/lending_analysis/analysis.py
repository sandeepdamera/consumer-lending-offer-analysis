"""Estimate layout effects per 1,000 assigned recipients from grouped study data."""

from pathlib import Path
from statistics import NormalDist
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from .data import validate_inputs

STRATA = ["risk", "wave"]
OUTCOMES = ["applications", "funded_loans"]
COUNTS = ["mailed", *OUTCOMES, "collection_events"]
Z95 = NormalDist().inv_cdf(0.975)
LAYOUT_BASIS = "risk and wave standardized, rate shown"
MODEL_BASIS = "risk, wave, exact offer rate and deadline adjusted, rate shown"


def _effect_row(outcome, basis, estimate, se, sample_size):
    return {
        "outcome": outcome,
        "period": "By assigned mailer deadline",
        "effect_per_1000": 1000 * estimate,
        "ci95_low_per_1000": 1000 * (estimate - Z95 * se),
        "ci95_high_per_1000": 1000 * (estimate + Z95 * se),
        "sample_size": int(sample_size),
        "analysis_basis": basis,
        "se_per_1000": 1000 * se,
    }


def stratified_effect(arms: pd.DataFrame, outcome: str) -> dict:
    """Direct-standardize two binary event rates to the combined risk/wave mix.

    Input rows are indexed by risk, wave, and example_count. Variance is
    conditional on the target stratum weights; intervals are pointwise.
    """
    sizes = arms["mailed"].unstack("example_count")
    if set(sizes.columns) != {1, 4} or sizes.isna().any().any() or (sizes < 2).any().any():
        raise ValueError("Both layouts need at least two recipients in every target stratum")
    if not arms[outcome].between(0, arms["mailed"]).all():
        raise ValueError(f"Invalid {outcome} count")
    rates = (arms[outcome] / arms["mailed"]).unstack("example_count")
    sample_size = sizes.to_numpy().sum()
    weights = sizes.sum(axis=1) / sample_size
    target_rate = rates.mul(weights, axis=0).sum()
    # For a binary outcome, the unbiased variance of the mean is p(1-p)/(n-1).
    arm_variances = rates * (1 - rates) / (sizes - 1)
    se = np.sqrt((weights.pow(2) * arm_variances.sum(axis=1)).sum())
    row = _effect_row(outcome, LAYOUT_BASIS, target_rate[1] - target_rate[4], se, sample_size)
    row.update(one_rate=target_rate[1], four_rate=target_rate[4])
    return row


def adjusted_model(cells: pd.DataFrame) -> list[dict]:
    """Fit individual-level OLS and HC1 covariance from binary event counts.

    Each stratum has separate intercept and layout terms. Monthly offer rate has
    a common slope; the medium deadline is the omitted categorical reference.
    """
    stratum = cells["risk"] + "_" + cells["wave"].astype(str)
    indicators = pd.get_dummies(stratum, dtype=float)
    treatment_terms = indicators.mul(cells["example_count"].eq(1), axis=0)
    deadlines = pd.get_dummies(cells["deadline"], dtype=float).drop(columns="medium")
    design = np.column_stack([indicators, treatment_terms, cells["monthly_rate_pct"] - 8.0, deadlines])
    counts = cells["mailed"].to_numpy()
    sample_size = counts.sum()
    n_strata = len(indicators.columns)
    n_coefficients = design.shape[1]
    weighted_gram = design.T @ (counts[:, None] * design)
    if np.linalg.matrix_rank(weighted_gram) != n_coefficients or sample_size <= n_coefficients:
        raise ValueError("Insufficient variation to identify price and layout effects")
    gram_inverse = np.linalg.inv(weighted_gram)

    layout_contrast = np.zeros(n_coefficients)
    layout_contrast[n_strata:2 * n_strata] = indicators.to_numpy().T @ counts / sample_size
    price_contrast = np.zeros(n_coefficients)
    price_contrast[2 * n_strata] = 1.0
    contrasts = {
        "one versus four examples": layout_contrast,
        "one percentage point higher monthly offer rate": price_contrast,
    }
    rows = []
    for outcome in OUTCOMES:
        events = cells[outcome].to_numpy()
        beta = gram_inverse @ design.T @ events
        fitted = design @ beta
        # Each cell contains events observations at y=1 and counts-events at y=0.
        # A variance estimator on cell means alone would lose within-cell variation.
        residual_ss = events * (1 - fitted) ** 2 + (counts - events) * fitted ** 2
        score_covariance = design.T @ (residual_ss[:, None] * design)
        covariance = gram_inverse @ score_covariance @ gram_inverse * sample_size / (sample_size - n_coefficients)
        for name, contrast in contrasts.items():
            se = np.sqrt(contrast @ covariance @ contrast)
            row = _effect_row(outcome, MODEL_BASIS, contrast @ beta, se, sample_size)
            row["contrast"] = name
            rows.append(row)
    return rows


def analyze_tables(cells: pd.DataFrame, support: pd.DataFrame, published: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Audit the fixed study population and compute all report tables in memory."""
    keys = [*STRATA, "example_count", "monthly_rate_pct", "deadline"]
    support_keys = [*STRATA, "rate_shown", "example_count"]
    for data, required, unique in (
        (cells, [*keys, *COUNTS], keys),
        (support, [*support_keys, "mailed"], support_keys),
        (published, ["outcome", "study_n", "probit_marginal_effect", "robust_standard_error"], ["outcome"]),
    ):
        missing = set(required).difference(data.columns)
        if missing:
            raise ValueError(f"Missing columns: {sorted(missing)}")
        if data[required].isna().any().any() or data.duplicated(unique).any():
            raise ValueError(f"Missing values or duplicate rows for keys: {unique}")

    if not all(pd.api.types.is_integer_dtype(cells[col]) for col in COUNTS):
        raise ValueError("Counts must be integers")
    valid = (
        (cells["mailed"] > 0)
        & cells["applications"].between(0, cells["mailed"])
        & cells["funded_loans"].between(0, cells["applications"])
        & cells["collection_events"].between(0, cells["funded_loans"])
    )
    if not valid.all():
        raise ValueError("Event counts exceed their denominators or are negative")
    arms = cells.groupby([*STRATA, "example_count"])[COUNTS].sum()
    shown_counts = support.loc[support["rate_shown"].eq(1)].set_index([*STRATA, "example_count"])["mailed"]
    if not arms["mailed"].equals(shown_counts.sort_index()):
        raise ValueError("Layout denominators disagree with the assignment support table")
    if tuple(arms.sum()) != (42551, 3613, 3166, 388) or support["mailed"].sum() != 53194:
        raise ValueError("Population totals disagree with the source audit")

    effects = [stratified_effect(arms, outcome) for outcome in OUTCOMES]
    guardrail = stratified_effect(arms, "collection_events")
    guardrail["period"] = "By the last available repayment observation"
    observed_arms = arms.groupby("example_count").sum()
    for outcome in OUTCOMES:
        observed_arms[f"{outcome}_rate"] = observed_arms[outcome] / observed_arms["mailed"]
    high_risk_counts = arms.xs("HIGH", level="risk").groupby("example_count")["mailed"].sum()
    observed_arms["high_risk_share"] = high_risk_counts / observed_arms["mailed"]

    benchmark = [
        _effect_row(
            row.outcome, "published adjusted probit, full creative campaign",
            row.probit_marginal_effect, row.robust_standard_error, row.study_n,
        )
        for row in published.itertuples()
    ]
    return {
        "effects": pd.DataFrame(effects),
        "risk_guardrail": pd.DataFrame([guardrail]),
        "strata": arms.reset_index(),
        "observed_arms": observed_arms.reset_index(),
        "adjusted_sensitivity": pd.DataFrame(adjusted_model(cells)),
        "published_benchmark": pd.DataFrame(benchmark),
    }


def run_analysis(input_dir: Path, output_dir: Path) -> dict[str, pd.DataFrame]:
    """Verify the bundled inputs, compute effects and write six reproducible CSVs."""
    input_dir, output_dir = Path(input_dir), Path(output_dir)
    if input_dir.resolve() == output_dir.resolve():
        raise ValueError("Input and output directories must be distinct")
    validate_inputs(input_dir)
    tables = analyze_tables(
        pd.read_csv(input_dir / "rate_shown_cells.csv"),
        pd.read_csv(input_dir / "assignment_support.csv"),
        pd.read_csv(input_dir / "published_benchmark.csv"),
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir) as tmp:
        staging = Path(tmp)
        for name, frame in tables.items():
            frame.to_csv(staging / f"{name}.csv", index=False, float_format="%.8f", lineterminator="\n")
        for name in tables:
            (staging / f"{name}.csv").replace(output_dir / f"{name}.csv")
    return tables
