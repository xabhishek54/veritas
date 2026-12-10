"""Tests for Brier score, walk-forward baseline, forecast immutability, and outcome boundary."""

from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.models import ForecastModel, SealedOutcomeModel
from app.forecasting.baseline import build_walk_forward_samples, run_walk_forward_baseline
from app.forecasting.metrics import brier_score, compute_calibration_buckets
from app.ingestion.ingest_dataset import build_synthetic_demo_rows, ingest_canonical_rows
from app.schemas.forecast_portfolio import ForecastRevisionRequest
from app.schemas.research import CreateResearchRequest
from app.services import forecast_service, research_service


def test_brier_score_exact_and_validation() -> None:
    assert brier_score([0.0, 1.0], [0, 1]) == 0.0
    assert brier_score([0.8, 0.2], [1, 0]) == pytest.approx(0.04, abs=1e-9)

    for bad_probs, bad_y in (
        ([], []),
        ([0.5], [0, 1]),
        ([-0.1], [0]),
        ([1.1], [1]),
        ([float("nan")], [1]),
        ([0.5], [2]),
    ):
        with pytest.raises(ValueError):
            brier_score(bad_probs, bad_y)

    buckets = compute_calibration_buckets([0.1, 0.15, 0.9], [0, 0, 1], n_bins=5)
    assert len(buckets) == 2
    assert buckets[0].sample_count == 2
    assert buckets[0].empirical_frequency == 0.0


def test_walk_forward_strict_maturation_and_small_sample_honesty() -> None:
    base = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    ts = [base + timedelta(days=i) for i in range(40)]
    comp = [100.0 + i * 0.5 for i in range(40)]
    bench = [100.0 + i * 0.2 for i in range(40)]

    samples = build_walk_forward_samples(
        company_closes=comp, benchmark_closes=bench, timestamps=ts, horizon_steps=28
    )
    # Only 40 - 20 - 28 = 0 matured samples for 28d horizon on 40 points!
    assert len(samples) == 0

    wf_short = run_walk_forward_baseline(
        company_closes=comp, benchmark_closes=bench, timestamps=ts, horizon_steps=28
    )
    assert wf_short.calibration_status == "UNAVAILABLE_SMALL_SAMPLE"
    assert wf_short.statistical_probability is None

    # Now 110 days with 10-day horizon and alternating excess return -> plenty of matured labels
    ts_long = [base + timedelta(days=i) for i in range(110)]
    rng = np.random.default_rng(42)
    comp_long = list(np.cumprod(1.0 + rng.normal(0.001, 0.015, size=110)) * 100.0)
    bench_long = list(np.cumprod(1.0 + rng.normal(0.0005, 0.008, size=110)) * 100.0)

    wf_long = run_walk_forward_baseline(
        company_closes=comp_long,
        benchmark_closes=bench_long,
        timestamps=ts_long,
        horizon_steps=10,
    )
    assert wf_long.statistical_probability is not None
    assert 0.0 <= wf_long.statistical_probability <= 1.0
    assert wf_long.walk_forward_brier is not None


async def test_forecast_immutability_revision_and_outcome_boundary(
    test_db_session: Session,
    test_session_factory: sessionmaker[Session],
    test_db_url: str,
) -> None:
    cutoff_at, companies, prices, docs, facts, news = build_synthetic_demo_rows()
    ingest_canonical_rows(
        test_db_session,
        dataset_version="fc-test-v1",
        cutoff_at=cutoff_at,
        company_rows=companies,
        price_rows=prices,
        document_rows=docs,
        financial_fact_rows=facts,
        news_rows=news,
        is_synthetic=True,
    )
    settings = Settings(
        app_env="test",
        database_url=test_db_url,
        llm_provider="mock",
        dataset_version="fc-test-v1",
        market_cutoff_at=cutoff_at,
    )
    created, _ = research_service.create_research_run(
        test_db_session, settings, CreateResearchRequest(company_code="SYNTH_A01", horizon_days=28)
    )
    await research_service.execute_research_run(
        run_id=created.research_run_id,
        session_factory=test_session_factory,
        settings=settings,
    )

    fc1 = forecast_service.commit_forecast_for_run(
        test_db_session, settings, created.research_run_id
    )
    # Idempotency retry returns same forecast ID
    fc1_retry = forecast_service.commit_forecast_for_run(
        test_db_session, settings, created.research_run_id
    )
    assert fc1_retry.forecast_id == fc1.forecast_id

    # Direct mutation of committed forecast must fail
    row = test_db_session.get(ForecastModel, fc1.forecast_id)
    assert row is not None
    row.probability = 0.99
    with pytest.raises(ValueError, match="immutable"):
        test_db_session.flush()
    test_db_session.rollback()

    # Revision creates v2 linked to v1 without altering v1
    fc2 = forecast_service.create_forecast_revision(
        test_db_session,
        fc1.forecast_id,
        ForecastRevisionRequest(probability=0.60, reason="Recalculated after review"),
    )
    assert fc2.forecast_version == 2
    assert fc2.previous_forecast_id == fc1.forecast_id
    orig_fc = forecast_service.get_forecast(test_db_session, fc1.forecast_id)
    assert orig_fc.probability == fc1.probability

    # Sealed outcome boundary: unauthorized outcome is not disclosed
    sealed = SealedOutcomeModel(
        company_code="SYNTH_A01",
        dataset_version="fc-test-v1",
        origin_at=cutoff_at,
        horizon_days=28,
        company_return=0.05,
        benchmark_return=0.02,
        outcome=1,
        is_authorized=False,
        source_label="sealed_test",
    )
    test_db_session.add(sealed)
    test_db_session.commit()

    eval_blocked = forecast_service.get_forecast_evaluation(test_db_session, fc2.forecast_id)
    assert eval_blocked.evaluation_status == "OUTCOMES_NOT_RELEASED"
    assert eval_blocked.actual_outcome is None

    # Once authorised, exact Brier score is computed
    sealed.is_authorized = True
    test_db_session.commit()
    eval_ok = forecast_service.get_forecast_evaluation(test_db_session, fc2.forecast_id)
    assert eval_ok.evaluation_status == "EVALUATED"
    assert eval_ok.actual_outcome == 1
    assert eval_ok.brier_score == pytest.approx((0.60 - 1.0) ** 2, abs=1e-6)
