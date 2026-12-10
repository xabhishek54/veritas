"""Cutoff-aware passage retrieval and source integrity lookup."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import SourceDocumentModel, SourcePassageModel
from app.documents.chunker import sha256_text
from app.evidence.security import assess_source_security, compute_duplicate_cluster_sizes
from app.schemas.evidence import (
    PassageDetailResponse,
    PassageListItem,
    PassageListResponse,
)
from app.services.context_policy import get_active_manifest, resolve_effective_cutoff


def list_eligible_passages(
    db: Session,
    settings: Settings,
    *,
    company_code: str | None = None,
    include_macro: bool = True,
    source_type: str | None = None,
    query_text: str | None = None,
    limit: int = 50,
    offset: int = 0,
    extra_dataset_versions: Sequence[str] | None = None,
) -> PassageListResponse:
    """List passages belonging to temporally eligible documents (available_at <= cutoff)."""
    manifest = get_active_manifest(db, settings)
    if manifest is None:
        return PassageListResponse(items=[], total=0, limit=limit, offset=offset)

    cutoff_at = resolve_effective_cutoff(manifest, settings)
    allowed_versions = [manifest.dataset_version, *(extra_dataset_versions or ())]

    filters = [
        SourcePassageModel.dataset_version.in_(allowed_versions),
        SourceDocumentModel.dataset_version.in_(allowed_versions),
        SourceDocumentModel.available_at.is_not(None),
    ]
    if cutoff_at is not None:
        filters.append(SourceDocumentModel.available_at <= cutoff_at)
    if company_code:
        if include_macro:
            filters.append(
                or_(
                    SourceDocumentModel.company_code == company_code,
                    SourceDocumentModel.company_code.is_(None),
                )
            )
        else:
            filters.append(SourceDocumentModel.company_code == company_code)
    if source_type:
        filters.append(SourceDocumentModel.source_type == source_type)
    if query_text:
        pattern = f"%{query_text.strip()}%"
        filters.append(
            or_(
                SourcePassageModel.text.ilike(pattern),
                SourceDocumentModel.title.ilike(pattern),
                SourcePassageModel.heading.ilike(pattern),
            )
        )

    base_join = select(SourcePassageModel, SourceDocumentModel).join(
        SourceDocumentModel, SourcePassageModel.source_id == SourceDocumentModel.source_id
    )

    total = (
        db.execute(
            select(func.count(SourcePassageModel.passage_id))
            .select_from(SourcePassageModel)
            .join(
                SourceDocumentModel,
                SourcePassageModel.source_id == SourceDocumentModel.source_id,
            )
            .where(*filters)
        ).scalar_one()
        or 0
    )

    rows = db.execute(
        base_join.where(*filters)
        .order_by(
            SourceDocumentModel.available_at.desc(),
            SourcePassageModel.source_id.asc(),
            SourcePassageModel.passage_index.asc(),
        )
        .limit(limit)
        .offset(offset)
    ).all()

    cluster_inputs = [
        (p.passage_id, p.content_hash, p.text) for p, _ in rows
    ]
    cluster_sizes = compute_duplicate_cluster_sizes(cluster_inputs)

    items: list[PassageListItem] = []
    for passage, doc in rows:
        security = assess_source_security(
            source_id=doc.source_id,
            source_type=doc.source_type,
            text=passage.text,
            available_at=doc.available_at,
            cutoff_at=cutoff_at,
            duplicate_cluster_size=cluster_sizes.get(passage.passage_id, 1),
        )
        items.append(
            PassageListItem(
                source_id=doc.source_id,
                passage_id=passage.passage_id,
                company_code=doc.company_code,
                source_type=doc.source_type,
                source_tier=doc.source_tier,
                title=doc.title,
                heading=passage.heading,
                page_number=passage.page_number,
                row_reference=passage.row_reference,
                published_at=doc.published_at,
                available_at=doc.available_at,
                passage_text=passage.text,
                content_hash=passage.content_hash,
                integrity_ok=(sha256_text(passage.text) == passage.content_hash),
                risk_flags=security.risk_flags,
                recommended_action=security.recommended_action,
            )
        )

    return PassageListResponse(items=items, total=int(total), limit=limit, offset=offset)


def get_passage_detail(
    db: Session,
    settings: Settings,
    source_id: str,
    passage_id: str,
) -> PassageDetailResponse:
    """Return exact passage text and metadata if it exists and is eligible at cutoff."""
    manifest = get_active_manifest(db, settings)
    if manifest is None:
        raise AppError(
            code="SOURCE_NOT_FOUND",
            message="No dataset has been ingested yet.",
            status_code=404,
        )

    cutoff_at = resolve_effective_cutoff(manifest, settings)

    doc = (
        db.execute(
            select(SourceDocumentModel).where(
                SourceDocumentModel.source_id == source_id,
                SourceDocumentModel.dataset_version == manifest.dataset_version,
            )
        )
        .scalars()
        .first()
    )
    if doc is None:
        raise AppError(
            code="SOURCE_NOT_FOUND",
            message=f"Source '{source_id}' was not found.",
            status_code=404,
        )

    # Enforce cutoff boundary before returning passage text.
    if doc.available_at is None:
        raise AppError(
            code="INVALID_CUTOFF",
            message=(
                f"Source '{source_id}' has no verified availability timestamp and is quarantined."
            ),
            status_code=403,
        )
    if cutoff_at is not None and doc.available_at.replace(
        tzinfo=doc.available_at.tzinfo or cutoff_at.tzinfo
    ) > cutoff_at:
        raise AppError(
            code="INVALID_CUTOFF",
            message=f"Source '{source_id}' is post-cutoff and cannot be accessed in research.",
            status_code=403,
        )

    passage = (
        db.execute(
            select(SourcePassageModel).where(
                SourcePassageModel.source_id == source_id,
                SourcePassageModel.passage_id == passage_id,
                SourcePassageModel.dataset_version == manifest.dataset_version,
            )
        )
        .scalars()
        .first()
    )
    if passage is None:
        raise AppError(
            code="PASSAGE_NOT_FOUND",
            message=f"Passage '{passage_id}' was not found under source '{source_id}'.",
            status_code=404,
        )

    security = assess_source_security(
        source_id=doc.source_id,
        source_type=doc.source_type,
        text=passage.text,
        available_at=doc.available_at,
        cutoff_at=cutoff_at,
    )

    return PassageDetailResponse(
        source_id=doc.source_id,
        passage_id=passage.passage_id,
        company_code=doc.company_code,
        source_type=doc.source_type,
        source_tier=doc.source_tier,
        title=doc.title,
        heading=passage.heading,
        page_number=passage.page_number,
        row_reference=passage.row_reference,
        published_at=doc.published_at,
        available_at=doc.available_at,
        passage_text=passage.text,
        content_hash=passage.content_hash,
        integrity_ok=(sha256_text(passage.text) == passage.content_hash),
        temporally_eligible=security.temporally_eligible,
        risk_flags=security.risk_flags,
        recommended_action=security.recommended_action,
    )
