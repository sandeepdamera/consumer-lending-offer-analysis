"""Prospective sample size for a balanced two-arm proportion test."""

from __future__ import annotations

import math
from statistics import NormalDist


def _z(alpha_two_sided: float, power: float) -> tuple[float, float]:
    z_alpha = NormalDist().inv_cdf(1 - alpha_two_sided / 2)
    z_beta = NormalDist().inv_cdf(power)
    return z_alpha, z_beta


def _sample_size_core(
    baseline_rate: float,
    absolute_lift: float,
    alpha: float,
    power: float,
) -> dict:
    """
    Two independent proportions under balanced random assignment.

    baseline_rate and absolute_lift are proportions (not percentage points typed
    as 0-100). absolute_lift is added to baseline to form the treatment rate.
    """
    treatment_rate = baseline_rate + absolute_lift
    z_alpha, z_beta = _z(alpha, power)
    p_bar = (baseline_rate + treatment_rate) / 2
    numerator = (
        z_alpha * math.sqrt(2 * p_bar * (1 - p_bar))
        + z_beta * math.sqrt(
            baseline_rate * (1 - baseline_rate) + treatment_rate * (1 - treatment_rate)
        )
    ) ** 2
    denominator = (treatment_rate - baseline_rate) ** 2
    per_arm = math.ceil(numerator / denominator)
    total = 2 * per_arm
    return {
        "baseline_rate": baseline_rate,
        "baseline_rate_pct": 100 * baseline_rate,
        "absolute_lift": absolute_lift,
        "absolute_lift_pct_points": 100 * absolute_lift,
        "treatment_rate": treatment_rate,
        "alpha_two_sided": alpha,
        "power": power,
        "required_per_arm": per_arm,
        "total_offers": total,
        "method": (
            "Balanced two-sample comparison of independent proportions; "
            "normal approximation (Schoenfeld/Fleiss)."
        ),
        "endpoint_note": (
            "Funding and collections endpoints can require different decision "
            "dates; this calculation is prospective, separate from the historical experiment."
        ),
    }


def calculate_sample_size(
    baseline_rate: float,
    absolute_lift: float,
    alpha: float = 0.05,
    power: float = 0.8,
) -> dict:
    if not 0 < baseline_rate < 1:
        raise ValueError("baseline_rate must be strictly between 0 and 1")
    if absolute_lift <= 0:
        raise ValueError("absolute_lift must be positive")
    treatment_rate = baseline_rate + absolute_lift
    if treatment_rate >= 1:
        raise ValueError("baseline_rate + absolute_lift must be less than 1")
    if not 0 < alpha < 1 or not 0 < power < 1:
        raise ValueError("alpha and power must be between 0 and 1")

    core = _sample_size_core(baseline_rate, absolute_lift, alpha, power)
    half_lift = absolute_lift / 2
    half_result = _sample_size_core(baseline_rate, half_lift, alpha, power)
    return {
        **core,
        "half_lift_comparison": {
            "absolute_lift": half_lift,
            "required_per_arm": half_result["required_per_arm"],
            "total_offers": half_result["total_offers"],
        },
    }


def parse_rate_input(value: float, unit: str) -> float:
    """Convert percentage (0-100) inputs to proportion when unit is 'percent'."""
    if unit == "percent":
        if value <= 0 or value >= 100:
            raise ValueError("Percentage must be between 0 and 100 exclusive")
        return value / 100
    if unit == "proportion":
        if value <= 0 or value >= 1:
            raise ValueError("Proportion must be between 0 and 1 exclusive")
        return value
    raise ValueError("unit must be 'percent' or 'proportion'")