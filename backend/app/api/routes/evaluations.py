"""Evaluation summary REST API route (docs/10 §11)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.shock_eval import EvaluationSummaryResponse
from app.services import evaluation_service

router = APIRouter(prefix="/api/v1/evaluations", tags=["evaluations"])


@router.get("/summary", response_model=EvaluationSummaryResponse)
def evaluation_summary(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> EvaluationSummaryResponse:
    """Return computed forecast, citation, manipulation, portfolio, and engineering metrics."""
    return evaluation_service.get_evaluation_summary(db, settings)
