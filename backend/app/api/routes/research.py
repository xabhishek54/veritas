"""Research workflow REST API routes (docs/10-api-contracts.md)."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db, get_session_factory
from app.schemas.research import (
    CreateResearchRequest,
    CreateResearchResponse,
    ResearchAgentsResponse,
    ResearchEvidenceResponse,
    ResearchReportResponse,
    ResearchRunListResponse,
    ResearchRunStatusResponse,
)
from app.schemas.shock_eval import DecisionReplayResponse
from app.services import evaluation_service, research_service

router = APIRouter(prefix="/api/v1/research", tags=["research"])


@router.post("", response_model=CreateResearchResponse, status_code=202)
def start_research(
    payload: CreateResearchRequest,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CreateResearchResponse:
    """Create a QUEUED research run and dispatch LangGraph execution asynchronously."""
    response, is_new = research_service.create_research_run(db, settings, payload)
    if is_new:
        session_factory = get_session_factory(settings.database_url)
        background_tasks.add_task(
            research_service.execute_research_run,
            run_id=response.research_run_id,
            session_factory=session_factory,
            settings=settings,
        )
    return response


@router.get("", response_model=ResearchRunListResponse)
def list_research_runs(
    db: Annotated[Session, Depends(get_db)],
    company_code: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ResearchRunListResponse:
    """List recent research runs."""
    return research_service.list_research_runs(
        db, company_code=company_code, limit=limit, offset=offset
    )


@router.get("/{run_id}", response_model=ResearchRunStatusResponse)
def get_research_status(
    run_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> ResearchRunStatusResponse:
    """Poll research run execution state and completed stages."""
    return research_service.get_research_status(db, run_id)


@router.get("/{run_id}/report", response_model=ResearchReportResponse)
def get_research_report(
    run_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> ResearchReportResponse:
    """Return completed research synthesis, debate, threat flags, and evidence summary."""
    return research_service.get_research_report(db, run_id)


@router.get("/{run_id}/evidence", response_model=ResearchEvidenceResponse)
def get_research_evidence(
    run_id: str,
    db: Annotated[Session, Depends(get_db)],
    status: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ResearchEvidenceResponse:
    """Return claim verification results linked to exact stored passages."""
    return research_service.get_research_evidence(
        db, run_id, status_filter=status, limit=limit, offset=offset
    )


@router.get("/{run_id}/agents", response_model=ResearchAgentsResponse)
def get_research_agents(
    run_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> ResearchAgentsResponse:
    """Return structured per-agent outputs and model/prompt provenance."""
    return research_service.get_research_agents(db, run_id)


@router.get("/{run_id}/replay", response_model=DecisionReplayResponse)
def get_research_replay(
    run_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> DecisionReplayResponse:
    """Return full audit timeline, snapshot hash, forecast, and linked shocks for replay."""
    return evaluation_service.get_decision_replay(db, run_id)
