"""Health check route."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    response: Response, db: Annotated[Session, Depends(get_db)]
) -> HealthResponse:
    """Verify application and PostgreSQL database readiness."""
    try:
        db.execute(text("SELECT 1"))
        return HealthResponse(status="ok", database="ok")
    except Exception:
        response.status_code = 503
        return HealthResponse(status="degraded", database="unavailable")
