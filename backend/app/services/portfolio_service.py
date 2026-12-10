"""Paper portfolio construction, constraint validation, and persistence service."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.technical import compute_technical_metrics
from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import (
    AuditEventModel,
    CompanyModel,
    ForecastModel,
    PortfolioModel,
    PortfolioPositionModel,
    PriceObservationModel,
    ResearchRunModel,
)
from app.portfolio.allocator import (
    ALLOCATION_POLICY_VERSION,
    PortfolioCandidate,
    build_inverse_volatility_portfolio,
)
from app.portfolio.risk import compute_portfolio_risk_metrics
from app.schemas.forecast_portfolio import (
    PortfolioConstraints,
    PortfolioPositionSchema,
    PortfolioResponse,
    PortfolioRiskMetrics,
)
from app.services.context_policy import get_active_manifest, resolve_effective_cutoff


def _to_portfolio_response(model: PortfolioModel) -> PortfolioResponse:
    positions = [
        PortfolioPositionSchema(
            company_code=p.company_code,
            sector=p.sector,
            weight=p.weight,
            allocation_amount=p.allocation_amount,
            annualised_volatility=p.annualised_volatility,
            risk_contribution=p.risk_contribution,
            rationale=p.rationale,
            source_forecast_id=p.source_forecast_id,
        )
        for p in sorted(model.positions, key=lambda x: x.weight, reverse=True)
    ]
    return PortfolioResponse(
        portfolio_id=model.id,
        research_run_id=model.research_run_id,
        dataset_version=model.dataset_version,
        cutoff_at=model.cutoff_at,
        capital_assumption=model.capital_assumption,
        benchmark_definition=model.benchmark_definition,
        allocation_policy_version=model.allocation_policy_version,
        status=model.status,  # type: ignore[arg-type]
        cash_weight=model.cash_weight,
        cash_amount=round(model.cash_weight * model.capital_assumption, 2),
        positions=positions,
        constraints=PortfolioConstraints.model_validate(model.constraints_json),
        risk_metrics=PortfolioRiskMetrics.model_validate(model.risk_metrics_json),
        warnings=list(model.warnings_json or []),
        created_at=model.created_at,
    )


def construct_paper_portfolio(
    db: Session,
    settings: Settings,
    *,
    research_run_id: str | None = None,
) -> PortfolioResponse:
    """Build and validate a constrained paper portfolio from eligible researched companies."""
    manifest = get_active_manifest(db, settings)
    if manifest is None:
        raise AppError(
            code="PORTFOLIO_INFEASIBLE",
            message="Cannot construct paper portfolio without an active dataset.",
            status_code=422,
        )

    cutoff_at = resolve_effective_cutoff(manifest, settings)
    companies = (
        db.execute(
            select(CompanyModel).where(CompanyModel.dataset_version == manifest.dataset_version)
        )
        .scalars()
        .all()
    )

    latest_runs = (
        db.execute(
            select(ResearchRunModel)
            .where(
                ResearchRunModel.dataset_version == manifest.dataset_version,
                ResearchRunModel.status.in_(["COMPLETED", "COMPLETED_WITH_WARNINGS"]),
            )
            .order_by(ResearchRunModel.created_at.desc())
        )
        .scalars()
        .all()
    )
    run_by_company: dict[str, ResearchRunModel] = {}
    for r in latest_runs:
        if r.company_code not in run_by_company:
            run_by_company[r.company_code] = r

    forecasts = (
        db.execute(
            select(ForecastModel)
            .where(ForecastModel.dataset_version == manifest.dataset_version)
            .order_by(ForecastModel.committed_at.desc(), ForecastModel.forecast_version.desc())
        )
        .scalars()
        .all()
    )
    forecast_by_run: dict[str, ForecastModel] = {}
    for fc in forecasts:
        if fc.research_run_id not in forecast_by_run:
            forecast_by_run[fc.research_run_id] = fc

    candidates: list[PortfolioCandidate] = []
    price_series_by_company: dict[str, list[tuple[str, float]]] = {}

    for comp in companies:
        run = run_by_company.get(comp.company_code)
        if run is None or run.thesis_json is None:
            continue

        price_stmt = (
            select(PriceObservationModel)
            .where(
                PriceObservationModel.dataset_version == manifest.dataset_version,
                PriceObservationModel.company_code == comp.company_code,
            )
            .order_by(PriceObservationModel.observed_at.asc())
        )
        if cutoff_at is not None:
            price_stmt = price_stmt.where(PriceObservationModel.available_at <= cutoff_at)
        prices = db.execute(price_stmt).scalars().all()
        price_series_by_company[comp.company_code] = [
            (p.observed_at.isoformat(), p.close) for p in prices
        ]

        tech = compute_technical_metrics(prices)
        fc = forecast_by_run.get(run.id)
        direction = str(run.thesis_json.get("direction", "INCONCLUSIVE"))
        prob = fc.probability if fc else run.thesis_json.get("research_probability")
        prob_txt = f"{prob:.2%}" if prob is not None else "N/A"
        rationale = (
            f"Research direction={direction}, forecast_prob={prob_txt}, "
            f"inverse-volatility sizing (not expected-return optimisation)."
        )

        candidates.append(
            PortfolioCandidate(
                company_code=comp.company_code,
                sector=comp.sector,
                annualised_volatility=tech.annualised_volatility_20d,
                research_direction=direction,
                probability=prob,
                source_forecast_id=fc.id if fc else None,
                rationale=rationale,
            )
        )

    alloc = build_inverse_volatility_portfolio(
        candidates=candidates,
        capital_assumption=settings.portfolio_capital,
        max_position_weight=settings.portfolio_max_position_weight,
        max_sector_weight=settings.portfolio_max_sector_weight,
    )

    risk_metrics = compute_portfolio_risk_metrics(
        positions=alloc.positions,
        cash_weight=alloc.cash_weight,
        price_series_by_company=price_series_by_company,
        risk_free_rate_annual=settings.portfolio_risk_free_rate_annual,
    )

    portfolio_id = str(uuid.uuid4())
    portfolio = PortfolioModel(
        id=portfolio_id,
        research_run_id=research_run_id,
        dataset_version=manifest.dataset_version,
        cutoff_at=cutoff_at,
        capital_assumption=settings.portfolio_capital,
        benchmark_definition=settings.benchmark_definition,
        allocation_policy_version=ALLOCATION_POLICY_VERSION,
        status=alloc.status,
        cash_weight=alloc.cash_weight,
        constraints_json=alloc.constraints.model_dump(mode="json"),
        risk_metrics_json=risk_metrics.model_dump(mode="json"),
        warnings_json=alloc.warnings,
    )
    db.add(portfolio)
    db.flush()

    for pos in alloc.positions:
        db.add(
            PortfolioPositionModel(
                portfolio_id=portfolio_id,
                company_code=pos.company_code,
                sector=pos.sector,
                weight=pos.weight,
                allocation_amount=pos.allocation_amount,
                annualised_volatility=pos.annualised_volatility,
                risk_contribution=pos.risk_contribution,
                rationale=pos.rationale,
                source_forecast_id=pos.source_forecast_id,
            )
        )

    db.add(
        AuditEventModel(
            research_run_id=research_run_id,
            event_type="PORTFOLIO_CONSTRUCTED",
            stage="PORTFOLIO",
            payload_json={
                "portfolio_id": portfolio_id,
                "status": alloc.status,
                "position_count": len(alloc.positions),
                "cash_weight": alloc.cash_weight,
            },
        )
    )
    db.commit()
    db.refresh(portfolio)
    return _to_portfolio_response(portfolio)


def get_latest_portfolio(db: Session) -> PortfolioResponse:
    """Return the most recently constructed valid paper portfolio."""
    row = (
        db.execute(
            select(PortfolioModel)
            .where(PortfolioModel.status.in_(["VALID", "FALLBACK_VALID"]))
            .order_by(PortfolioModel.created_at.desc())
        )
        .scalars()
        .first()
    )
    if row is None:
        raise AppError(
            code="PORTFOLIO_NOT_FOUND",
            message="No paper portfolio has been constructed yet.",
            status_code=404,
        )
    return _to_portfolio_response(row)


def get_portfolio_by_id(db: Session, portfolio_id: str) -> PortfolioResponse:
    """Return a specific paper portfolio by ID."""
    row = db.get(PortfolioModel, portfolio_id)
    if row is None:
        raise AppError(
            code="PORTFOLIO_NOT_FOUND",
            message=f"Portfolio '{portfolio_id}' was not found.",
            status_code=404,
        )
    return _to_portfolio_response(row)
