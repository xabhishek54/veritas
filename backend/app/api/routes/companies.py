"""Company discovery and historical price routes."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.company import (
    CompanyDetailResponse,
    CompanyListResponse,
    PriceSeriesResponse,
)
from app.schemas.evidence import CompanyAnalyticsResponse
from app.services import analytics_service, company_service

router = APIRouter(prefix="/api/v1/companies", tags=["companies"])


@router.get("", response_model=CompanyListResponse)
def list_companies(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    search: Annotated[str | None, Query()] = None,
    sector: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CompanyListResponse:
    """List available anonymised companies."""
    return company_service.list_companies(
        db, settings, search=search, sector=sector, limit=limit, offset=offset
    )


@router.get("/{company_code}", response_model=CompanyDetailResponse)
def get_company(
    company_code: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CompanyDetailResponse:
    """Return anonymised company metadata and cutoff-aware data coverage."""
    return company_service.get_company_detail(db, settings, company_code)


@router.get("/{company_code}/prices", response_model=PriceSeriesResponse)
def get_company_prices(
    company_code: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    from_dt: Annotated[datetime | None, Query(alias="from")] = None,
    to_dt: Annotated[datetime | None, Query(alias="to")] = None,
    interval: Annotated[str, Query()] = "1d",
) -> PriceSeriesResponse:
    """Return historical prices within the permitted cutoff window."""
    return company_service.get_company_prices(
        db,
        settings,
        company_code,
        date_from=from_dt,
        date_to=to_dt,
        interval=interval,
    )


@router.get("/{company_code}/analytics", response_model=CompanyAnalyticsResponse)
def get_company_analytics(
    company_code: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CompanyAnalyticsResponse:
    """Return deterministic technical and fundamental analytics within cutoff."""
    return analytics_service.get_company_analytics(db, settings, company_code)
