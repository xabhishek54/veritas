"""Controlled Market Shock Lab REST routes (docs/10 §10)."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db, get_session_factory
from app.schemas.shock_eval import (
    CreateShockRequest,
    CreateShockResponse,
    ShockRunListResponse,
    ShockRunResponse,
    ShockScenarioDefinition,
)
from app.services import shock_service

router = APIRouter(prefix="/api/v1/shocks", tags=["shocks"])


@router.get("/scenarios", response_model=list[ShockScenarioDefinition])
def list_shock_scenarios() -> list[ShockScenarioDefinition]:
    """Return predefined controlled Market Shock Lab scenarios."""
    return shock_service.list_scenarios()


@router.get("", response_model=ShockRunListResponse)
def list_shocks(
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ShockRunListResponse:
    """List recent Market Shock Lab runs."""
    return shock_service.list_shock_runs(db, limit=limit)


@router.post("", response_model=CreateShockResponse, status_code=202)
def start_shock_run(
    payload: CreateShockRequest,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CreateShockResponse:
    """Queue a controlled shock scenario against a completed research run."""
    res = shock_service.create_shock_run(db, settings, payload)
    session_factory = get_session_factory(settings.database_url)
    background_tasks.add_task(
        shock_service.execute_shock_run,
        shock_run_id=res.shock_run_id,
        session_factory=session_factory,
        settings=settings,
    )
    return res


@router.get("/{shock_run_id}", response_model=ShockRunResponse)
def get_shock_run(
    shock_run_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> ShockRunResponse:
    """Return classification, explanation, changed claims, and forecast delta."""
    return shock_service.get_shock_run(db, shock_run_id)
