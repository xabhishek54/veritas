"""Source and passage retrieval routes (cutoff-enforced)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.documents import retrieval
from app.schemas.evidence import PassageDetailResponse, PassageListResponse

router = APIRouter(prefix="/api/v1/sources", tags=["sources"])


@router.get("/passages", response_model=PassageListResponse)
def list_passages(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    company_code: Annotated[str | None, Query()] = None,
    include_macro: Annotated[bool, Query()] = True,
    source_type: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PassageListResponse:
    """List temporally eligible source passages with security/trust metadata."""
    return retrieval.list_eligible_passages(
        db,
        settings,
        company_code=company_code,
        include_macro=include_macro,
        source_type=source_type,
        query_text=q,
        limit=limit,
        offset=offset,
    )


@router.get("/{source_id}/passages/{passage_id}", response_model=PassageDetailResponse)
def get_passage(
    source_id: str,
    passage_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PassageDetailResponse:
    """Return exact stored passage and metadata, subject to cutoff access policy."""
    return retrieval.get_passage_detail(db, settings, source_id, passage_id)
