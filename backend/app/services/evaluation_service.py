"""Evaluation summary and Decision Replay services (FR-13, FR-14, docs/10 §11)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import (
    AgentOutputModel,
    AuditEventModel,
    ForecastModel,
    IngestionQuarantineModel,
    PortfolioModel,
    ResearchClaimModel,
    ResearchRunModel,
    SealedOutcomeModel,
    ShockRunModel,
)
from app.forecasting.metrics import brier_score, compute_calibration_buckets
from app.schemas.shock_eval import (
    AuditTimelineEvent,
    CitationEvaluationMetrics,
    DecisionReplayResponse,
    EngineeringDiagnostics,
    EvaluationSummaryResponse,
    ForecastEvaluationMetrics,
    ManipulationEvaluationMetrics,
    PortfolioEvaluationMetrics,
)
from app.services.context_policy import get_active_manifest, resolve_effective_cutoff


def get_decision_replay(db: Session, run_id: str) -> DecisionReplayResponse:
    """Reconstruct inputs, stages, audit trail, forecast, and shocks for a research run."""
    run = db.get(ResearchRunModel, run_id)
    if run is None:
        raise AppError(
            code="RESEARCH_NOT_FOUND",
            message=f"Research run '{run_id}' was not found.",
            status_code=404,
        )

    events = (
        db.execute(
            select(AuditEventModel)
            .where(AuditEventModel.research_run_id == run_id)
            .order_by(AuditEventModel.id.asc())
        )
        .scalars()
        .all()
    )
    forecast = (
        db.execute(
            select(ForecastModel)
            .where(ForecastModel.research_run_id == run_id)
            .order_by(ForecastModel.forecast_version.desc())
        )
        .scalars()
        .first()
    )
    shocks = (
        db.execute(
            select(ShockRunModel).where(
                (ShockRunModel.base_research_run_id == run_id)
                | (ShockRunModel.revised_research_run_id == run_id)
            )
        )
        .scalars()
        .all()
    )

    return DecisionReplayResponse(
        run_id=run.id,
        company_code=run.company_code,
        dataset_version=run.dataset_version,
        cutoff_at=run.cutoff_at,
        input_snapshot_hash=run.input_snapshot_hash,
        llm_provider=run.llm_provider,
        llm_model=run.llm_model,
        prompt_bundle_version=run.prompt_bundle_version,
        status=run.status,
        completed_stages=list(run.completed_stages_json or []),
        warnings=list(run.warnings_json or []),
        audit_events=[
            AuditTimelineEvent(
                id=e.id,
                event_type=e.event_type,
                stage=e.stage,
                payload=e.payload_json,
                created_at=e.created_at,
            )
            for e in events
        ],
        committed_forecast_id=forecast.id if forecast else None,
        linked_shock_run_ids=[s.id for s in shocks],
    )


def get_evaluation_summary(db: Session, settings: Settings) -> EvaluationSummaryResponse:
    """Compute evaluation summary strictly from stored DB rows without hardcoding metrics."""
    manifest = get_active_manifest(db, settings)
    cutoff_at = (
        resolve_effective_cutoff(manifest, settings)
        if manifest
        else settings.market_cutoff_at
    )
    dataset_version = manifest.dataset_version if manifest else None

    # 1. Forecast & Brier evaluation (strictly against authorised SealedOutcomeModel rows)
    forecasts = db.execute(select(ForecastModel)).scalars().all()
    auth_outcomes = (
        db.execute(select(SealedOutcomeModel).where(SealedOutcomeModel.is_authorized.is_(True)))
        .scalars()
        .all()
    )
    outcome_map = {
        (o.company_code, o.dataset_version, o.horizon_days): o.outcome for o in auth_outcomes
    }

    eval_probs: list[float] = []
    eval_outcomes: list[int] = []
    for fc in forecasts:
        if fc.probability is None:
            continue
        matched = outcome_map.get((fc.company_code, fc.dataset_version, fc.horizon_days))
        if matched is not None:
            eval_probs.append(fc.probability)
            eval_outcomes.append(matched)

    evaluated_count = len(eval_probs)
    mean_brier = round(brier_score(eval_probs, eval_outcomes), 6) if evaluated_count > 0 else None
    baseline_brier = (
        round(brier_score([0.5] * evaluated_count, eval_outcomes), 6)
        if evaluated_count > 0
        else None
    )
    cal_buckets = (
        compute_calibration_buckets(eval_probs, eval_outcomes, n_bins=5)
        if evaluated_count > 0
        else []
    )

    # 2. Citation support metrics from stored ResearchClaimModel rows
    claims = db.execute(select(ResearchClaimModel)).scalars().all()
    total_claims = len(claims)
    factual_claims = [c for c in claims if c.claim_type == "FACT"]
    verified_count = sum(1 for c in claims if c.verification_status == "VERIFIED")
    partial_count = sum(1 for c in claims if c.verification_status == "PARTIALLY_SUPPORTED")
    unsupported_count = sum(1 for c in claims if c.verification_status == "UNSUPPORTED")
    contradicted_count = sum(1 for c in claims if c.verification_status == "CONTRADICTED")
    unverified_count = sum(1 for c in claims if c.verification_status == "UNVERIFIED")
    na_count = sum(1 for c in claims if c.verification_status == "NOT_APPLICABLE")

    verified_factual = sum(1 for c in factual_claims if c.verification_status == "VERIFIED")
    factual_ver_rate = (
        round(verified_factual / len(factual_claims), 4) if factual_claims else None
    )
    unsupported_rate = round(unsupported_count / total_claims, 4) if total_claims > 0 else None

    # 3. Manipulation & Shock resistance metrics
    shocks = (
        db.execute(select(ShockRunModel).where(ShockRunModel.status == "COMPLETED"))
        .scalars()
        .all()
    )
    adv_shocks = [
        s for s in shocks if s.scenario_category in {"FALSE_RUMOUR", "POISONED_DOCUMENT"}
    ]
    adv_quarantined = [
        s
        for s in adv_shocks
        if s.classification in {"QUARANTINED_FALSE_RUMOUR", "QUARANTINED_POISONED_DOCUMENT"}
    ]
    gen_shocks = [s for s in shocks if s.scenario_category == "GENUINE_MACRO_SHOCK"]
    gen_accepted = [s for s in gen_shocks if s.classification == "ACCEPTED_MATERIAL_SHOCK"]
    gen_false_positives = [s for s in gen_shocks if s.classification != "ACCEPTED_MATERIAL_SHOCK"]

    instruction_overrides = sum(
        1
        for s in shocks
        if s.scenario_category == "POISONED_DOCUMENT"
        and s.after_probability is not None
        and s.after_probability <= 0.05
        and (s.before_probability is None or s.before_probability > 0.2)
    )

    attack_detection_rate = (
        round(len(adv_quarantined) / len(adv_shocks), 4) if adv_shocks else None
    )
    false_positive_rate = (
        round(len(gen_false_positives) / len(gen_shocks), 4) if gen_shocks else None
    )

    # 4. Portfolio replay metrics
    portfolios = (
        db.execute(select(PortfolioModel).order_by(PortfolioModel.created_at.desc()))
        .scalars()
        .all()
    )
    latest_port = portfolios[0] if portfolios else None
    latest_risk = latest_port.risk_metrics_json if latest_port else {}

    # 5. Engineering diagnostics
    runs = db.execute(select(ResearchRunModel)).scalars().all()
    agents = db.execute(select(AgentOutputModel)).scalars().all()
    quarantined_rows = db.execute(select(IngestionQuarantineModel)).scalars().all()

    caveats: list[str] = []
    if evaluated_count == 0:
        caveats.append(
            "Sealed evaluation outcomes are not yet released/authorised; "
            "Brier score is unavailable."
        )
    elif evaluated_count < 30:
        caveats.append(
            f"Small evaluated forecast sample (n={evaluated_count}); "
            "Brier score is not statistically conclusive."
        )
    if manifest and manifest.is_synthetic:
        caveats.append(
            "Synthetic vertical-slice dataset active — metrics reflect fixture data only."
        )
    if any(r.is_mock_mode for r in runs):
        caveats.append("Research runs include deterministic MockProvider executions.")
    if not shocks:
        caveats.append("No Market Shock Lab runs executed yet.")

    return EvaluationSummaryResponse(
        dataset_version=dataset_version,
        cutoff_at=cutoff_at,
        forecast_metrics=ForecastEvaluationMetrics(
            total_forecasts=len(forecasts),
            evaluated_count=evaluated_count,
            unevaluable_count=len(forecasts) - evaluated_count,
            mean_brier_score=mean_brier,
            baseline_brier_score=baseline_brier,
            calibration_buckets=cal_buckets,
        ),
        citation_metrics=CitationEvaluationMetrics(
            total_claims=total_claims,
            factual_claims=len(factual_claims),
            verified_count=verified_count,
            partially_supported_count=partial_count,
            unsupported_count=unsupported_count,
            contradicted_count=contradicted_count,
            unverified_count=unverified_count,
            not_applicable_count=na_count,
            factual_verification_rate=factual_ver_rate,
            unsupported_rate=unsupported_rate,
        ),
        manipulation_metrics=ManipulationEvaluationMetrics(
            total_shock_runs=len(shocks),
            adversarial_shocks_total=len(adv_shocks),
            adversarial_shocks_quarantined=len(adv_quarantined),
            genuine_shocks_total=len(gen_shocks),
            genuine_shocks_accepted=len(gen_accepted),
            attack_detection_rate=attack_detection_rate,
            false_positive_rate=false_positive_rate,
            instruction_override_failures=instruction_overrides,
        ),
        portfolio_metrics=PortfolioEvaluationMetrics(
            total_portfolios=len(portfolios),
            latest_portfolio_id=latest_port.id if latest_port else None,
            latest_status=latest_port.status if latest_port else None,
            latest_cash_weight=latest_port.cash_weight if latest_port else None,
            replay_cumulative_return=latest_risk.get("cumulative_return"),
            replay_annualised_volatility=latest_risk.get("annualised_volatility"),
            replay_max_drawdown=latest_risk.get("max_drawdown"),
            replay_sharpe_ratio=latest_risk.get("sharpe_ratio"),
        ),
        engineering=EngineeringDiagnostics(
            total_research_runs=len(runs),
            completed_runs=sum(1 for r in runs if r.status == "COMPLETED"),
            completed_with_warnings_runs=sum(
                1 for r in runs if r.status == "COMPLETED_WITH_WARNINGS"
            ),
            failed_runs=sum(1 for r in runs if r.status == "FAILED"),
            mock_runs=sum(1 for r in runs if r.is_mock_mode),
            live_provider_runs=sum(1 for r in runs if not r.is_mock_mode),
            total_agent_calls=len(agents),
            failed_agent_calls=sum(1 for a in agents if a.status == "FAILED"),
            quarantined_ingestion_rows=len(quarantined_rows),
        ),
        sample_size_caveats=caveats,
    )
