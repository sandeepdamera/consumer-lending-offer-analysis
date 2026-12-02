"""Pilot economics projections from adjusted historical estimates."""

from __future__ import annotations

from dataclasses import dataclass

from .overview import _analysis_tables

FUNDING_OUTCOME = "funded_loans"
COLLECTIONS_OUTCOME = "collection_events"


@dataclass
class PilotInputs:
    offer_volume: int
    contribution_per_loan: float
    loss_per_collection: float
    rollout_cost: float


def _adjusted_per_1000(outcome: str) -> float:
    tables = _analysis_tables()
    if outcome == COLLECTIONS_OUTCOME:
        row = tables["risk_guardrail"].iloc[0]
    else:
        row = tables["effects"][tables["effects"]["outcome"] == outcome].iloc[0]
    return float(row["effect_per_1000"])


def validate_pilot_inputs(data: dict) -> PilotInputs:
    volume = int(data["offer_volume"])
    contribution = float(data["contribution_per_loan"])
    loss = float(data["loss_per_collection"])
    rollout = float(data["rollout_cost"])
    if volume < 0:
        raise ValueError("offer_volume must be non-negative")
    if contribution < 0:
        raise ValueError("contribution_per_loan must be non-negative")
    if loss < 0:
        raise ValueError("loss_per_collection must be non-negative")
    if rollout < 0:
        raise ValueError("rollout_cost must be non-negative")
    return PilotInputs(volume, contribution, loss, rollout)


def calculate_pilot(inputs: PilotInputs) -> dict:
    funding_lift = _adjusted_per_1000(FUNDING_OUTCOME)
    collections_lift = _adjusted_per_1000(COLLECTIONS_OUTCOME)

    additional_fundings = inputs.offer_volume * funding_lift / 1000
    incremental_collections = inputs.offer_volume * collections_lift / 1000
    gross_contribution = additional_fundings * inputs.contribution_per_loan
    collection_cost = incremental_collections * inputs.loss_per_collection
    net_contribution = gross_contribution - collection_cost - inputs.rollout_cost

    break_even_rollout = gross_contribution - collection_cost

    return {
        "assumptions_labeled": True,
        "inputs": {
            "offer_volume": inputs.offer_volume,
            "contribution_per_loan": inputs.contribution_per_loan,
            "loss_per_collection": inputs.loss_per_collection,
            "rollout_cost": inputs.rollout_cost,
        },
        "historical_estimates": {
            "funding_diff_per_1000": funding_lift,
            "collections_diff_per_1000": collections_lift,
        },
        "projections": {
            "additional_fundings": additional_fundings,
            "incremental_collections": incremental_collections,
            "gross_contribution": gross_contribution,
            "collection_cost": collection_cost,
            "net_contribution": net_contribution,
            "break_even_rollout_cost": break_even_rollout,
        },
        "worked_calculation": {
            "additional_fundings": (
                f"{inputs.offer_volume} × {funding_lift:.4f} / 1000 = {additional_fundings:.4f}"
            ),
            "incremental_collections": (
                f"{inputs.offer_volume} × {collections_lift:.4f} / 1000 = {incremental_collections:.4f}"
            ),
            "net_contribution": (
                f"({additional_fundings:.4f} × {inputs.contribution_per_loan}) "
                f"− ({incremental_collections:.4f} × {inputs.loss_per_collection}) "
                f"− {inputs.rollout_cost} = {net_contribution:.2f}"
            ),
        },
        "collections_proxy_note": (
            "Collections events are an imperfect proxy for credit losses."
        ),
    }


def sensitivity_grid(
    offer_volume: int,
    rollout_cost: float,
    contribution_values: list[float],
    loss_values: list[float],
) -> list[list[dict]]:
    funding_lift = _adjusted_per_1000(FUNDING_OUTCOME)
    collections_lift = _adjusted_per_1000(COLLECTIONS_OUTCOME)
    additional_fundings = offer_volume * funding_lift / 1000
    incremental_collections = offer_volume * collections_lift / 1000
    grid = []
    for loss in loss_values:
        row = []
        for contrib in contribution_values:
            gross = additional_fundings * contrib
            cost = incremental_collections * loss
            net = gross - cost - rollout_cost
            row.append(
                {
                    "contribution_per_loan": contrib,
                    "loss_per_collection": loss,
                    "net_contribution": net,
                }
            )
        grid.append(row)
    return grid