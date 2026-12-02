"""CRUD for saved pilot scenarios in SQLite."""

from __future__ import annotations

from typing import Any

from .db import connection, get_db_path


def list_scenarios() -> list[dict[str, Any]]:
    with connection() as conn:
        rows = conn.execute(
            "SELECT * FROM saved_scenarios ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def get_scenario(scenario_id: int) -> dict[str, Any]:
    with connection() as conn:
        row = conn.execute(
            "SELECT * FROM saved_scenarios WHERE id = ?", (scenario_id,)
        ).fetchone()
        if row is None:
            raise ValueError("Scenario not found")
        return dict(row)


def create_scenario(
    name: str,
    offer_volume: int,
    contribution_per_loan: float,
    loss_per_collection: float,
    rollout_cost: float,
    notes: str | None = None,
) -> dict[str, Any]:
    with connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO saved_scenarios
            (name, offer_volume, contribution_per_loan, loss_per_collection, rollout_cost, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, offer_volume, contribution_per_loan, loss_per_collection, rollout_cost, notes),
        )
        scenario_id = cur.lastrowid
    return get_scenario(scenario_id)


def update_scenario(scenario_id: int, **fields) -> dict[str, Any]:
    allowed = {
        "name",
        "offer_volume",
        "contribution_per_loan",
        "loss_per_collection",
        "rollout_cost",
        "notes",
    }
    updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
    if not updates:
        return get_scenario(scenario_id)
    sets = ", ".join(f"{k} = ?" for k in updates)
    values = [*updates.values(), scenario_id]
    with connection() as conn:
        conn.execute(
            f"UPDATE saved_scenarios SET {sets}, updated_at = datetime('now') WHERE id = ?",
            values,
        )
    return get_scenario(scenario_id)


def delete_scenario(scenario_id: int) -> None:
    with connection() as conn:
        conn.execute("DELETE FROM saved_scenarios WHERE id = ?", (scenario_id,))


def duplicate_scenario(scenario_id: int, new_name: str | None = None) -> dict[str, Any]:
    original = get_scenario(scenario_id)
    name = new_name or f"{original['name']} (copy)"
    return create_scenario(
        name=name,
        offer_volume=original["offer_volume"],
        contribution_per_loan=original["contribution_per_loan"],
        loss_per_collection=original["loss_per_collection"],
        rollout_cost=original["rollout_cost"],
        notes=original.get("notes"),
    )