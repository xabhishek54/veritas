"""Immutable forecast commitment, revisioning, and evaluation service (docs/08)."""

from __future__ import annotations

import math
import uuid
from collections import defaultdict
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import (
    AuditEventModel,
    ForecastModel,
    PriceObservationModel,
    ResearchRunModel,
    SealedOutcomeModel,
)
from app.forecasting.baseline import run_walk_forward_baseline
from app.forecasting.metrics import brier_score
from app.schemas.forecast_portfolio import (
    ForecastEvaluationResponse,
    ForecastListResponse,
    ForecastResponse,
    ForecastRevisionRequest,
)


def _validate_prob(value: float | None, label: str = "probability") -> float | None:
    if value is None:
        return None
    if not math.isfinite(value) or value < 0.0 or value > 1.0:
        raise AppError(
            code="DATA_VALIDATION_FAILED",
            message=f"{label} must be finite and in [0, 1], got {value!r}.",
            status_code=422,
        )
    return float(value)


def _to_forecast_response(model: ForecastModel) -> ForecastResponse:
    return ForecastResponse(
        forecast_id=model.id,
        research_run_id=model.research_run_id,
        company_code=model.company_code,
        forecast_type=model.forecast_type,
        horizon_days=model.horizon_days,
        forecast_version=model.forecast_version,
        previous_forecast_id=model.previous_forecast_id,
        probability=model.probability,
        statistical_probability=model.statistical_probability,
        research_probability=model.research_probability,
        event_definition=model.event_definition,
        benchmark_definition=model.benchmark_definition,
        return_convention=model.return_convention,
        origin_at=model.origin_at,
        dataset_version=model.dataset_version,
        cutoff_at=model.cutoff_at,
        model_version=model.model_version,
        prompt_version=model.prompt_version,
        evidence_snapshot_hash=model.evidence_snapshot_hash,
        calibration_status=model.calibration_status,
        limitations=list(model.limitations_json or []),
        committed_at=model.committed_at,
    )


def _build_precutoff_series_for_baseline(
    db: Session,
    *,
    company_code: str,
    dataset_version: str,
    cutoff_at: datetime | None,
) -> tuple[list[float], list[float], list[datetime]]:
    """Load pre-cutoff company closes and equal-weight universe benchmark closes."""
    stmt = (
        select(PriceObservationModel)
        .where(PriceObservationModel.dataset_version == dataset_version)
        .order_by(PriceObservationModel.observed_at.asc())
    )
    if cutoff_at is not None:
        stmt = stmt.where(PriceObservationModel.available_at <= cutoff_at)
    rows = db.execute(stmt).scalars().all()

    company_by_dt: dict[datetime, float] = {}
    universe_by_dt: dict[datetime, list[float]] = defaultdict(list)

    for row in rows:
        universe_by_dt[row.observed_at].append(row.close)
        if row.company_code == company_code:
            company_by_dt[row.observed_at] = row.close

    ordered_dates = sorted(company_by_dt.keys())
    if not ordered_dates:
        return [], [], []

    # Build simple equal-weight universe index aligned with company dates (strictly pre-cutoff).
    comp_closes: list[float] = []
    bench_closes: list[float] = []
    timestamps: list[datetime] = []

    for dt in ordered_dates:
        comp_closes.append(company_by_dt[dt])
        univ_vals = universe_by_dt[dt]
        bench_closes.append(sum(univ_vals) / len(univ_vals))
        timestamps.append(dt)

    return comp_closes, bench_closes, timestamps


def commit_forecast_for_run(
    db: Session,
    settings: Settings,
    run_id: str,
    *,
    forecast_type: str = "OUTPERFORM_BENCHMARK",
) -> ForecastResponse:
    """Create an immutable forecast commitment for a completed research run (idempotent)."""
    run = db.get(ResearchRunModel, run_id)
    if run is None:
        raise AppError(
            code="RESEARCH_NOT_FOUND",
            message=f"Research run '{run_id}' was not found.",
            status_code=404,
        )
    if run.status not in {"COMPLETED", "COMPLETED_WITH_WARNINGS"} or run.thesis_json is None:
        raise AppError(
            code="RESEARCH_NOT_READY",
            message=f"Cannot commit forecast while research run status is '{run.status}'.",
            status_code=409,
        )

    horizon_days = run.horizon_days or settings.default_horizon_days
    forecast_version = 1
    idem_key = f"{run.id}:{forecast_type}:{horizon_days}:{forecast_version}"

    existing = (
        db.execute(select(ForecastModel).where(ForecastModel.idempotency_key == idem_key))
        .scalars()
        .first()
    )
    if existing is not None:
        return _to_forecast_response(existing)

    research_prob = _validate_prob(
        run.thesis_json.get("research_probability"), "research_probability"
    )
    comp_closes, bench_closes, timestamps = _build_precutoff_series_for_baseline(
        db,
        company_code=run.company_code,
        dataset_version=run.dataset_version,
        cutoff_at=run.cutoff_at,
    )
    wf = run_walk_forward_baseline(
        company_closes=comp_closes,
        benchmark_closes=bench_closes,
        timestamps=timestamps,
        horizon_steps=horizon_days,
    )

    limitations = list(wf.limitations)
    if settings.benchmark_definition.startswith("PROVISIONAL_"):
        limitations.append(
            f"Benchmark '{settings.benchmark_definition}' is provisional "
            "pending Phase 0 official rules."
        )
    if wf.statistical_probability is not None:
        limitations.append(
            "Statistical probability is reported alongside qualitative research "
            "probability without unvalidated blending."
        )

    direction = run.thesis_json.get("direction", "INCONCLUSIVE")
    committed_prob = None if direction == "INCONCLUSIVE" else research_prob
    origin_at = run.cutoff_at or run.completed_at or datetime.now(UTC)

    forecast = ForecastModel(
        id=str(uuid.uuid4()),
        research_run_id=run.id,
        company_code=run.company_code,
        forecast_type=forecast_type,
        horizon_days=horizon_days,
        forecast_version=forecast_version,
        previous_forecast_id=None,
        idempotency_key=idem_key,
        probability=committed_prob,
        statistical_probability=wf.statistical_probability,
        research_probability=research_prob,
        event_definition=(
            f"Company {run.company_code} {settings.return_convention} > "
            f"{settings.benchmark_definition} over {horizon_days} days"
        ),
        benchmark_definition=settings.benchmark_definition,
        return_convention=settings.return_convention,
        origin_at=origin_at,
        dataset_version=run.dataset_version,
        cutoff_at=run.cutoff_at,
        model_version=f"{run.llm_model}+{wf.model_version}",
        prompt_version=run.prompt_bundle_version,
        evidence_snapshot_hash=run.input_snapshot_hash or "",
        calibration_status=wf.calibration_status,
        limitations_json=limitations,
    )
    db.add(forecast)
    db.flush()
    db.add(
        AuditEventModel(
            research_run_id=run.id,
            event_type="FORECAST_COMMITTED",
            stage="FORECAST",
            payload_json={
                "forecast_id": forecast.id,
                "probability": forecast.probability,
                "statistical_probability": forecast.statistical_probability,
                "horizon_days": horizon_days,
            },
        )
    )
    db.commit()
    return _to_forecast_response(forecast)


def create_forecast_revision(
    db: Session,
    forecast_id: str,
    req: ForecastRevisionRequest,
) -> ForecastResponse:
    """Create a new versioned forecast linked to an existing immutable commitment."""
    prior = db.get(ForecastModel, forecast_id)
    if prior is None:
        raise AppError(
            code="FORECAST_NOT_FOUND",
            message=f"Forecast '{forecast_id}' was not found.",
            status_code=404,
        )

    new_prob = _validate_prob(req.probability, "probability")
    max_version = (
        db.execute(
            select(func.max(ForecastModel.forecast_version)).where(
                ForecastModel.research_run_id == prior.research_run_id,
                ForecastModel.forecast_type == prior.forecast_type,
                ForecastModel.horizon_days == prior.horizon_days,
            )
        ).scalar_one()
        or prior.forecast_version
    )
    next_version = int(max_version) + 1
    idem_key = f"{prior.research_run_id}:{prior.forecast_type}:{prior.horizon_days}:{next_version}"

    revised = ForecastModel(
        id=str(uuid.uuid4()),
        research_run_id=prior.research_run_id,
        company_code=prior.company_code,
        forecast_type=prior.forecast_type,
        horizon_days=prior.horizon_days,
        forecast_version=next_version,
        previous_forecast_id=prior.id,
        idempotency_key=idem_key,
        probability=new_prob,
        statistical_probability=prior.statistical_probability,
        research_probability=new_prob,
        event_definition=prior.event_definition,
        benchmark_definition=prior.benchmark_definition,
        return_convention=prior.return_convention,
        origin_at=prior.origin_at,
        dataset_version=prior.dataset_version,
        cutoff_at=prior.cutoff_at,
        model_version=prior.model_version,
        prompt_version=prior.prompt_version,
        evidence_snapshot_hash=prior.evidence_snapshot_hash,
        calibration_status=prior.calibration_status,
        limitations_json=[*list(prior.limitations_json or []), f"Revision reason: {req.reason}"],
    )
    db.add(revised)
    db.flush()
    db.add(
        AuditEventModel(
            research_run_id=prior.research_run_id,
            event_type="FORECAST_REVISED",
            stage="FORECAST",
            payload_json={
                "previous_forecast_id": prior.id,
                "new_forecast_id": revised.id,
                "forecast_version": next_version,
            },
        )
    )
    db.commit()
    return _to_forecast_response(revised)


def list_forecasts(
    db: Session,
    *,
    company_code: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> ForecastListResponse:
    """List committed forecasts in reverse chronological order."""
    filters = []
    if company_code:
        filters.append(ForecastModel.company_code == company_code)

    total = db.execute(select(func.count(ForecastModel.id)).where(*filters)).scalar_one() or 0
    rows = (
        db.execute(
            select(ForecastModel)
            .where(*filters)
            .order_by(ForecastModel.committed_at.desc(), ForecastModel.forecast_version.desc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )
    return ForecastListResponse(
        items=[_to_forecast_response(r) for r in rows],
        total=int(total),
        limit=limit,
        offset=offset,
    )


def get_forecast(db: Session, forecast_id: str) -> ForecastResponse:
    """Return a single committed forecast."""
    model = db.get(ForecastModel, forecast_id)
    if model is None:
        raise AppError(
            code="FORECAST_NOT_FOUND",
            message=f"Forecast '{forecast_id}' was not found.",
            status_code=404,
        )
    return _to_forecast_response(model)


def get_forecast_evaluation(db: Session, forecast_id: str) -> ForecastEvaluationResponse:
    """Evaluate a forecast strictly against authorised sealed outcomes only."""
    model = db.get(ForecastModel, forecast_id)
    if model is None:
        raise AppError(
            code="FORECAST_NOT_FOUND",
            message=f"Forecast '{forecast_id}' was not found.",
            status_code=404,
        )

    outcome_row = (
        db.execute(
            select(SealedOutcomeModel).where(
                SealedOutcomeModel.company_code == model.company_code,
                SealedOutcomeModel.dataset_version == model.dataset_version,
                SealedOutcomeModel.horizon_days == model.horizon_days,
                SealedOutcomeModel.is_authorized.is_(True),
            )
        )
        .scalars()
        .first()
    )
    if outcome_row is None:
        return ForecastEvaluationResponse(
            forecast_id=model.id,
            company_code=model.company_code,
            horizon_days=model.horizon_days,
            predicted_probability=model.probability,
            evaluation_status="OUTCOMES_NOT_RELEASED",
        )

    if model.probability is None:
        return ForecastEvaluationResponse(
            forecast_id=model.id,
            company_code=model.company_code,
            horizon_days=model.horizon_days,
            predicted_probability=None,
            actual_outcome=outcome_row.outcome,
            company_return=outcome_row.company_return,
            benchmark_return=outcome_row.benchmark_return,
            evaluation_status="INCONCLUSIVE_FORECAST",
        )

    bs = round(brier_score([model.probability], [outcome_row.outcome]), 6)
    return ForecastEvaluationResponse(
        forecast_id=model.id,
        company_code=model.company_code,
        horizon_days=model.horizon_days,
        predicted_probability=model.probability,
        actual_outcome=outcome_row.outcome,
        company_return=outcome_row.company_return,
        benchmark_return=outcome_row.benchmark_return,
        brier_score=bs,
        evaluation_status="EVALUATED",
    )
