"""Cutoff-aware deterministic analytics orchestration service."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.fundamentals import compute_fundamental_metrics
from app.analytics.technical import compute_technical_metrics
from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import CompanyModel, FinancialFactModel, PriceObservationModel
from app.schemas.evidence import CompanyAnalyticsResponse
from app.services.context_policy import get_active_manifest, resolve_effective_cutoff


def get_company_analytics(
    db: Session, settings: Settings, company_code: str
) -> CompanyAnalyticsResponse:
    """Compute deterministic technical and fundamental analytics within cutoff."""
    manifest = get_active_manifest(db, settings)
    if manifest is None:
        raise AppError(
            code="COMPANY_NOT_FOUND",
            message="No dataset has been ingested yet.",
            status_code=404,
        )

    company = (
        db.execute(
            select(CompanyModel).where(
                CompanyModel.dataset_version == manifest.dataset_version,
                CompanyModel.company_code == company_code,
            )
        )
        .scalars()
        .first()
    )
    if company is None:
        raise AppError(
            code="COMPANY_NOT_FOUND",
            message=f"Company '{company_code}' was not found in the active dataset.",
            status_code=404,
        )

    cutoff_at = resolve_effective_cutoff(manifest, settings)

    price_stmt = (
        select(PriceObservationModel)
        .where(
            PriceObservationModel.dataset_version == manifest.dataset_version,
            PriceObservationModel.company_code == company.company_code,
        )
        .order_by(PriceObservationModel.observed_at.asc())
    )
    if cutoff_at is not None:
        price_stmt = price_stmt.where(PriceObservationModel.available_at <= cutoff_at)
    prices = db.execute(price_stmt).scalars().all()

    fact_stmt = select(FinancialFactModel).where(
        FinancialFactModel.dataset_version == manifest.dataset_version,
        FinancialFactModel.company_code == company.company_code,
        FinancialFactModel.available_at.is_not(None),
    )
    if cutoff_at is not None:
        fact_stmt = fact_stmt.where(FinancialFactModel.available_at <= cutoff_at)
    facts = db.execute(fact_stmt).scalars().all()

    return CompanyAnalyticsResponse(
        company_code=company.company_code,
        dataset_version=manifest.dataset_version,
        cutoff_at=cutoff_at,
        is_synthetic=manifest.is_synthetic,
        technical=compute_technical_metrics(prices),
        fundamentals=compute_fundamental_metrics(facts),
    )
