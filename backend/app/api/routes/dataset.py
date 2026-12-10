"""Dataset status routes."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.common import DatasetStatusResponse
from app.services import company_service

router = APIRouter(prefix="/api/v1/dataset", tags=["dataset"])


@router.get("/status", response_model=DatasetStatusResponse)
def dataset_status(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DatasetStatusResponse:
    """Return active dataset version, cutoff, counts, and honest warnings."""
    return company_service.get_dataset_status(db, settings)
