"""Forecast commitment, versioning, and outcome evaluation routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.forecast_portfolio import (
    ForecastEvaluationResponse,
    ForecastListResponse,
    ForecastResponse,
    ForecastRevisionRequest,
)
from app.services import forecast_service

router = APIRouter(prefix="/api/v1/forecasts", tags=["forecasts"])


@router.get("", response_model=ForecastListResponse)
def list_forecasts(
    db: Annotated[Session, Depends(get_db)],
    company_code: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ForecastListResponse:
    """List immutable forecast commitments."""
    return forecast_service.list_forecasts(
        db, company_code=company_code, limit=limit, offset=offset
    )


@router.get("/{forecast_id}", response_model=ForecastResponse)
def get_forecast(
    forecast_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> ForecastResponse:
    """Get a single committed forecast and immutable metadata."""
    return forecast_service.get_forecast(db, forecast_id)


@router.post("/{forecast_id}/revisions", response_model=ForecastResponse, status_code=201)
def create_forecast_revision(
    forecast_id: str,
    payload: ForecastRevisionRequest,
    db: Annotated[Session, Depends(get_db)],
) -> ForecastResponse:
    """Create a new versioned forecast linked to the original immutable commitment."""
    return forecast_service.create_forecast_revision(db, forecast_id, payload)


@router.get("/{forecast_id}/evaluation", response_model=ForecastEvaluationResponse)
def get_forecast_evaluation(
    forecast_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> ForecastEvaluationResponse:
    """Return forecast evaluation only when sealed outcomes are authorised."""
    return forecast_service.get_forecast_evaluation(db, forecast_id)
