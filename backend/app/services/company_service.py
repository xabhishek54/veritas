"""Company discovery, dataset status, and cutoff-enforced price query service."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import (
    CompanyModel,
    FinancialFactModel,
    IngestionQuarantineModel,
    NewsItemModel,
    PriceObservationModel,
    SourceDocumentModel,
)
from app.schemas.common import DatasetStatusResponse
from app.schemas.company import (
    CompanyDetailResponse,
    CompanyListResponse,
    CompanySummary,
    DataCoverage,
    PriceSeriesPoint,
    PriceSeriesResponse,
)
from app.services.context_policy import get_active_manifest, resolve_effective_cutoff


def get_dataset_status(db: Session, settings: Settings) -> DatasetStatusResponse:
    """Return dataset manifest metadata, record counts, and honest environment warnings."""
    manifest = get_active_manifest(db, settings)
    warnings: list[str] = []

    if manifest is None:
        warnings.append(
            "No dataset ingested yet. Place organiser files in DATASET_PATH "
            "and run inspect_dataset."
        )
        if settings.llm_provider == "mock":
            warnings.append("LLM_PROVIDER=mock (deterministic mock mode active).")
        return DatasetStatusResponse(
            has_dataset=False,
            llm_provider=settings.llm_provider,
            warnings=warnings,
        )

    cutoff_at = resolve_effective_cutoff(manifest, settings)
    company_count = (
        db.execute(
            select(func.count(CompanyModel.company_code)).where(
                CompanyModel.dataset_version == manifest.dataset_version
            )
        ).scalar_one()
        or 0
    )

    price_stmt = select(func.count(PriceObservationModel.id)).where(
        PriceObservationModel.dataset_version == manifest.dataset_version
    )
    if cutoff_at is not None:
        price_stmt = price_stmt.where(PriceObservationModel.available_at <= cutoff_at)
    price_count = db.execute(price_stmt).scalar_one() or 0

    quarantined_count = (
        db.execute(
            select(func.count(IngestionQuarantineModel.id)).where(
                IngestionQuarantineModel.dataset_version == manifest.dataset_version
            )
        ).scalar_one()
        or 0
    )

    if manifest.is_synthetic:
        warnings.append(
            "Synthetic vertical-slice fixture dataset is active — not official competition data."
        )
    if cutoff_at is None:
        warnings.append("MARKET_CUTOFF_AT is not configured; confirm official competition cutoff.")
    if quarantined_count > 0:
        warnings.append(f"{quarantined_count} invalid or duplicate rows were quarantined.")
    if settings.llm_provider == "mock":
        warnings.append("LLM_PROVIDER=mock (deterministic mock mode active).")

    return DatasetStatusResponse(
        has_dataset=True,
        dataset_version=manifest.dataset_version,
        cutoff_at=cutoff_at,
        is_synthetic=manifest.is_synthetic,
        company_count=int(company_count),
        price_observation_count=int(price_count),
        quarantined_count=int(quarantined_count),
        llm_provider=settings.llm_provider,
        warnings=warnings,
    )


def list_companies(
    db: Session,
    settings: Settings,
    *,
    search: str | None = None,
    sector: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> CompanyListResponse:
    """List imported anonymised companies with cutoff-eligible price counts."""
    manifest = get_active_manifest(db, settings)
    if manifest is None:
        return CompanyListResponse(items=[], total=0, limit=limit, offset=offset)

    cutoff_at = resolve_effective_cutoff(manifest, settings)

    base_filter = [CompanyModel.dataset_version == manifest.dataset_version]
    if search:
        pattern = f"%{search.strip()}%"
        base_filter.append(CompanyModel.company_code.ilike(pattern))
    if sector:
        base_filter.append(CompanyModel.sector == sector.strip())

    total = (
        db.execute(select(func.count(CompanyModel.company_code)).where(*base_filter)).scalar_one()
        or 0
    )

    companies = (
        db.execute(
            select(CompanyModel)
            .where(*base_filter)
            .order_by(CompanyModel.company_code.asc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )

    codes = [c.company_code for c in companies]
    stats_by_code: dict[str, tuple[int, datetime | None]] = {}
    if codes:
        stats_stmt = (
            select(
                PriceObservationModel.company_code,
                func.count(PriceObservationModel.id),
                func.max(PriceObservationModel.observed_at),
            )
            .where(
                PriceObservationModel.dataset_version == manifest.dataset_version,
                PriceObservationModel.company_code.in_(codes),
            )
            .group_by(PriceObservationModel.company_code)
        )
        if cutoff_at is not None:
            stats_stmt = stats_stmt.where(PriceObservationModel.available_at <= cutoff_at)

        for code, count_val, latest_dt in db.execute(stats_stmt).all():
            stats_by_code[code] = (int(count_val), latest_dt)

    items = [
        CompanySummary(
            company_code=c.company_code,
            sector=c.sector,
            price_count=stats_by_code.get(c.company_code, (0, None))[0],
            latest_observed_at=stats_by_code.get(c.company_code, (0, None))[1],
        )
        for c in companies
    ]
    return CompanyListResponse(items=items, total=int(total), limit=limit, offset=offset)


def _get_company_or_404(
    db: Session, manifest_version: str, company_code: str
) -> CompanyModel:
    company = (
        db.execute(
            select(CompanyModel).where(
                CompanyModel.dataset_version == manifest_version,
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
    return company


def get_company_detail(
    db: Session, settings: Settings, company_code: str
) -> CompanyDetailResponse:
    """Return anonymised company metadata and cutoff-aware data coverage."""
    manifest = get_active_manifest(db, settings)
    if manifest is None:
        raise AppError(
            code="COMPANY_NOT_FOUND",
            message="No dataset has been ingested yet.",
            status_code=404,
        )

    company = _get_company_or_404(db, manifest.dataset_version, company_code)
    cutoff_at = resolve_effective_cutoff(manifest, settings)

    eligible_stmt = select(
        func.count(PriceObservationModel.id),
        func.min(PriceObservationModel.observed_at),
        func.max(PriceObservationModel.observed_at),
    ).where(
        PriceObservationModel.dataset_version == manifest.dataset_version,
        PriceObservationModel.company_code == company.company_code,
    )
    if cutoff_at is not None:
        eligible_stmt = eligible_stmt.where(PriceObservationModel.available_at <= cutoff_at)

    count_val, min_dt, max_dt = db.execute(eligible_stmt).one()

    excluded_count = 0
    if cutoff_at is not None:
        excluded_count = (
            db.execute(
                select(func.count(PriceObservationModel.id)).where(
                    PriceObservationModel.dataset_version == manifest.dataset_version,
                    PriceObservationModel.company_code == company.company_code,
                    PriceObservationModel.available_at > cutoff_at,
                )
            ).scalar_one()
            or 0
        )

    doc_stmt = select(func.count(SourceDocumentModel.source_id)).where(
        SourceDocumentModel.dataset_version == manifest.dataset_version,
        SourceDocumentModel.company_code == company.company_code,
        SourceDocumentModel.available_at.is_not(None),
    )
    fact_stmt = select(func.count(FinancialFactModel.id)).where(
        FinancialFactModel.dataset_version == manifest.dataset_version,
        FinancialFactModel.company_code == company.company_code,
        FinancialFactModel.available_at.is_not(None),
    )
    news_stmt = select(func.count(NewsItemModel.item_id)).where(
        NewsItemModel.dataset_version == manifest.dataset_version,
        NewsItemModel.company_code == company.company_code,
        NewsItemModel.available_at.is_not(None),
    )
    if cutoff_at is not None:
        doc_stmt = doc_stmt.where(SourceDocumentModel.available_at <= cutoff_at)
        fact_stmt = fact_stmt.where(FinancialFactModel.available_at <= cutoff_at)
        news_stmt = news_stmt.where(NewsItemModel.available_at <= cutoff_at)

    docs_count = int(db.execute(doc_stmt).scalar_one() or 0)
    facts_count = int(db.execute(fact_stmt).scalar_one() or 0)
    news_count = int(db.execute(news_stmt).scalar_one() or 0)

    return CompanyDetailResponse(
        company_code=company.company_code,
        sector=company.sector,
        metadata=company.metadata_json,
        dataset_version=manifest.dataset_version,
        is_synthetic=manifest.is_synthetic,
        cutoff_at=cutoff_at,
        coverage=DataCoverage(
            price_observations=int(count_val or 0),
            earliest_price_at=min_dt,
            latest_price_at=max_dt,
            excluded_post_cutoff_prices=int(excluded_count),
            documents_count=docs_count,
            financial_facts_count=facts_count,
            news_items_count=news_count,
        ),
    )


def get_company_prices(
    db: Session,
    settings: Settings,
    company_code: str,
    *,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    interval: str = "1d",
) -> PriceSeriesResponse:
    """Return historical prices strictly eligible at or before the configured cutoff."""
    if interval != "1d":
        raise AppError(
            code="DATA_VALIDATION_FAILED",
            message=f"Unsupported price interval '{interval}'. Only '1d' is currently supported.",
            status_code=422,
        )

    manifest = get_active_manifest(db, settings)
    if manifest is None:
        raise AppError(
            code="COMPANY_NOT_FOUND",
            message="No dataset has been ingested yet.",
            status_code=404,
        )

    company = _get_company_or_404(db, manifest.dataset_version, company_code)
    cutoff_at = resolve_effective_cutoff(manifest, settings)

    stmt = (
        select(PriceObservationModel)
        .where(
            PriceObservationModel.dataset_version == manifest.dataset_version,
            PriceObservationModel.company_code == company.company_code,
        )
        .order_by(PriceObservationModel.observed_at.asc())
    )
    if cutoff_at is not None:
        stmt = stmt.where(PriceObservationModel.available_at <= cutoff_at)
    if date_from is not None:
        stmt = stmt.where(PriceObservationModel.observed_at >= date_from)
    if date_to is not None:
        stmt = stmt.where(PriceObservationModel.observed_at <= date_to)

    rows = db.execute(stmt).scalars().all()
    points = [
        PriceSeriesPoint(
            observed_at=row.observed_at,
            open=row.open,
            high=row.high,
            low=row.low,
            close=row.close,
            volume=row.volume,
        )
        for row in rows
    ]

    return PriceSeriesResponse(
        company_code=company.company_code,
        dataset_version=manifest.dataset_version,
        cutoff_at=cutoff_at,
        interval=interval,
        is_synthetic=manifest.is_synthetic,
        points=points,
    )
