"""HTTP API for overview, segments, pilot planning, scenarios, and exports."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from lending_analysis.services.db import init_database
from lending_analysis.services.exports import (
    build_decision_brief,
    build_workbook,
    offline_html_path,
)
from lending_analysis.services.overview import build_adjusted_decomposition, build_overview
from lending_analysis.services.pilot import calculate_pilot, sensitivity_grid, validate_pilot_inputs
from lending_analysis.services.sample_size import calculate_sample_size, parse_rate_input
from lending_analysis.services.scenarios import (
    create_scenario,
    duplicate_scenario,
    delete_scenario,
    get_scenario,
    list_scenarios,
    update_scenario,
)
from lending_analysis.services.segments import list_segments, segment_detail, segments_csv

app = FastAPI(title="Lending Offer Analytics API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_database()


class PilotRequest(BaseModel):
    offer_volume: int = Field(ge=0)
    contribution_per_loan: float = Field(ge=0)
    loss_per_collection: float = Field(ge=0)
    rollout_cost: float = Field(ge=0)


class SampleSizeRequest(BaseModel):
    baseline_rate: float
    absolute_lift: float
    baseline_unit: str = "proportion"
    lift_unit: str = "proportion"
    alpha: float = Field(default=0.05, gt=0, lt=1)
    power: float = Field(default=0.8, gt=0, lt=1)


class ScenarioCreate(BaseModel):
    name: str
    offer_volume: int = Field(ge=0)
    contribution_per_loan: float = Field(ge=0)
    loss_per_collection: float = Field(ge=0)
    rollout_cost: float = Field(ge=0)
    notes: str | None = None


class ScenarioUpdate(BaseModel):
    name: str | None = None
    offer_volume: int | None = Field(default=None, ge=0)
    contribution_per_loan: float | None = Field(default=None, ge=0)
    loss_per_collection: float | None = Field(default=None, ge=0)
    rollout_cost: float | None = Field(default=None, ge=0)
    notes: str | None = None


class DuplicateRequest(BaseModel):
    name: str | None = None


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/overview")
def overview(
    outcome: str = Query("funded_loans"),
    mode: str = Query("adjusted", pattern="^(raw|adjusted)$"),
):
    try:
        return build_overview(outcome=outcome, mode=mode)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/overview/decomposition")
def decomposition(outcome: str = Query("funded_loans")):
    try:
        return build_adjusted_decomposition(outcome)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/segments")
def segments(
    outcome: str = Query("funded_loans"),
    risk: Annotated[list[str] | None, Query()] = None,
    wave: Annotated[list[int] | None, Query()] = None,
):
    try:
        return list_segments(risk=risk, wave=wave, outcome=outcome)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/segments/{risk}/{wave}")
def segment_row(risk: str, wave: int, outcome: str = Query("funded_loans")):
    try:
        return segment_detail(risk, wave, outcome)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/segments/export.csv")
def segments_export_csv(
    outcome: str = Query("funded_loans"),
    risk: Annotated[list[str] | None, Query()] = None,
    wave: Annotated[list[int] | None, Query()] = None,
):
    data = list_segments(risk=risk, wave=wave, outcome=outcome)
    return Response(
        content=segments_csv(data["rows"]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=segments.csv"},
    )


@app.post("/api/pilot/calculate")
def pilot_calculate(body: PilotRequest):
    try:
        return calculate_pilot(validate_pilot_inputs(body.model_dump()))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/pilot/sensitivity")
def pilot_sensitivity(body: PilotRequest):
    contrib = [80, 100, 120, 140, 160]
    losses = [400, 600, 800, 1000, 1200]
    return {
        "contribution_values": contrib,
        "loss_values": losses,
        "grid": sensitivity_grid(
            body.offer_volume, body.rollout_cost, contrib, losses
        ),
    }


@app.post("/api/sample-size")
def sample_size(body: SampleSizeRequest):
    try:
        baseline = parse_rate_input(body.baseline_rate, body.baseline_unit)
        if body.lift_unit == "percent":
            if body.absolute_lift <= 0 or body.absolute_lift >= 100:
                raise ValueError("Lift in percentage points must be between 0 and 100 exclusive")
            lift = body.absolute_lift / 100
        else:
            lift = parse_rate_input(body.absolute_lift, "proportion")
        return calculate_sample_size(baseline, lift, body.alpha, body.power)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/scenarios")
def scenarios_list():
    return list_scenarios()


@app.post("/api/scenarios", status_code=201)
def scenarios_create(body: ScenarioCreate):
    return create_scenario(**body.model_dump())


@app.get("/api/scenarios/{scenario_id}")
def scenarios_get(scenario_id: int):
    try:
        return get_scenario(scenario_id)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.patch("/api/scenarios/{scenario_id}")
def scenarios_patch(scenario_id: int, body: ScenarioUpdate):
    try:
        return update_scenario(scenario_id, **body.model_dump(exclude_unset=True))
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.delete("/api/scenarios/{scenario_id}", status_code=204)
def scenarios_delete(scenario_id: int):
    delete_scenario(scenario_id)


@app.post("/api/scenarios/{scenario_id}/duplicate", status_code=201)
def scenarios_duplicate(scenario_id: int, body: DuplicateRequest | None = None):
    try:
        name = body.name if body else None
        return duplicate_scenario(scenario_id, name)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/exports/workbook.xlsx")
def export_workbook(
    offer_volume: int = Query(50000),
    contribution_per_loan: float = Query(120),
    loss_per_collection: float = Query(800),
    rollout_cost: float = Query(25000),
    outcome: str = Query("funded_loans"),
    risk: Annotated[list[str] | None, Query()] = None,
    wave: Annotated[list[int] | None, Query()] = None,
):
    payload = {
        "offer_volume": offer_volume,
        "contribution_per_loan": contribution_per_loan,
        "loss_per_collection": loss_per_collection,
        "rollout_cost": rollout_cost,
    }
    content = build_workbook(
        pilot_payload=payload,
        segment_filters={"outcome": outcome, "risk": risk, "wave": wave},
    )
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=lending_offer_analytics.xlsx"},
    )


@app.get("/api/exports/brief.md")
def export_brief(scenario_id: int | None = None):
    scenario = None
    if scenario_id is not None:
        try:
            scenario = get_scenario(scenario_id)
        except ValueError as exc:
            raise HTTPException(404, str(exc)) from exc
    return Response(
        content=build_decision_brief(scenario),
        media_type="text/markdown",
        headers={"Content-Disposition": "attachment; filename=decision_brief.md"},
    )


@app.get("/api/exports/dashboard.html")
def export_dashboard():
    try:
        path = offline_html_path()
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    return FileResponse(path, media_type="text/html", filename="dashboard.html")