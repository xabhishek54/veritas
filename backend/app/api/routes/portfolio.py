"""Paper portfolio and risk engine REST API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.forecast_portfolio import PortfolioResponse
from app.services import portfolio_service

router = APIRouter(prefix="/api/v1/portfolio", tags=["portfolio"])


@router.get("", response_model=PortfolioResponse)
def get_latest_portfolio(
    db: Annotated[Session, Depends(get_db)],
) -> PortfolioResponse:
    """Return the latest valid paper portfolio."""
    return portfolio_service.get_latest_portfolio(db)


@router.post("/construct", response_model=PortfolioResponse, status_code=201)
def construct_portfolio(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    research_run_id: Annotated[str | None, Query()] = None,
) -> PortfolioResponse:
    """Construct and validate a paper portfolio from eligible researched companies."""
    return portfolio_service.construct_paper_portfolio(
        db, settings, research_run_id=research_run_id
    )


@router.get("/{portfolio_id}", response_model=PortfolioResponse)
def get_portfolio_by_id(
    portfolio_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> PortfolioResponse:
    """Return allocations, cash, constraints, risk metrics, and rationale."""
    return portfolio_service.get_portfolio_by_id(db, portfolio_id)
