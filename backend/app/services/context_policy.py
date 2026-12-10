"""Central cutoff-aware context policy (ADR-012)."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import DatasetManifestModel


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def get_active_manifest(db: Session, settings: Settings) -> DatasetManifestModel | None:
    """Return the configured or most recently ingested dataset manifest."""
    stmt = select(DatasetManifestModel)
    if settings.dataset_version:
        stmt = stmt.where(DatasetManifestModel.dataset_version == settings.dataset_version)
    stmt = stmt.order_by(DatasetManifestModel.created_at.desc(), DatasetManifestModel.id.desc())
    return db.execute(stmt).scalars().first()


def resolve_effective_cutoff(
    manifest: DatasetManifestModel | None,
    settings: Settings,
    requested_cutoff: datetime | None = None,
) -> datetime | None:
    """Resolve the authoritative research cutoff; never allow moving cutoff forward."""
    manifest_cutoff = _to_utc(manifest.cutoff_at if manifest else None)
    settings_cutoff = _to_utc(settings.market_cutoff_at)
    candidates = [dt for dt in (settings_cutoff, manifest_cutoff) if dt is not None]
    authoritative = min(candidates) if candidates else None

    if requested_cutoff is not None:
        req_utc = _to_utc(requested_cutoff)
        if authoritative is not None and req_utc is not None and req_utc > authoritative:
            raise AppError(
                code="INVALID_CUTOFF",
                message="Requested cutoff_at cannot exceed the configured research cutoff.",
                status_code=422,
            )
        return req_utc
    return authoritative
