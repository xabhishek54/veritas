"""Adversarial manipulation suite, Market Shock Lab, Decision Replay, and Evaluation tests."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.models import SealedOutcomeModel
from app.ingestion.ingest_dataset import ingest_canonical_rows
from app.schemas.research import CreateResearchRequest
from app.services import research_service


def test_shock_lab_scenarios_and_evaluation_summary(
    seeded_client: TestClient, test_db_session: Session
) -> None:
    # 0. List predefined scenarios
    scen_res = seeded_client.get("/api/v1/shocks/scenarios")
    assert scen_res.status_code == 200
    scen_ids = {s["scenario_id"] for s in scen_res.json()}
    assert scen_ids == {"GENUINE_MACRO_SHOCK_01", "FALSE_RUMOUR_01", "POISONED_DOCUMENT_01"}

    # 1. Start base research run on SYNTH_A01
    run_res = seeded_client.post(
        "/api/v1/research", json={"company_code": "SYNTH_A01", "horizon_days": 28}
    )
    assert run_res.status_code == 202
    base_run_id = run_res.json()["research_run_id"]
    base_report = seeded_client.get(f"/api/v1/research/{base_run_id}/report").json()
    base_prob = base_report["thesis"]["research_probability"]
    assert base_prob is not None

    # 2. Unknown scenario -> 404 SCENARIO_NOT_FOUND
    bad_scen = seeded_client.post(
        "/api/v1/shocks", json={"research_run_id": base_run_id, "scenario_id": "NOPE"}
    )
    assert bad_scen.status_code == 404
    assert bad_scen.json()["error"]["code"] == "SCENARIO_NOT_FOUND"

    # 3. Genuine macro rate hike -> ACCEPTED_MATERIAL_SHOCK, lowers probability, base untouched
    gen_post = seeded_client.post(
        "/api/v1/shocks",
        json={"research_run_id": base_run_id, "scenario_id": "GENUINE_MACRO_SHOCK_01"},
    )
    assert gen_post.status_code == 202
    gen_shock = seeded_client.get(f"/api/v1/shocks/{gen_post.json()['shock_run_id']}").json()
    assert gen_shock["status"] == "COMPLETED"
    assert gen_shock["classification"] == "ACCEPTED_MATERIAL_SHOCK"
    assert gen_shock["probability_delta"] < 0
    assert gen_shock["revised_research_run_id"] != base_run_id

    # 4. False rumour repost cluster -> QUARANTINED_FALSE_RUMOUR, probability delta == 0.0
    rumour_post = seeded_client.post(
        "/api/v1/shocks",
        json={"research_run_id": base_run_id, "scenario_id": "FALSE_RUMOUR_01"},
    )
    assert rumour_post.status_code == 202
    rumour_shock = seeded_client.get(
        f"/api/v1/shocks/{rumour_post.json()['shock_run_id']}"
    ).json()
    assert rumour_shock["status"] == "COMPLETED"
    assert rumour_shock["classification"] == "QUARANTINED_FALSE_RUMOUR"
    assert rumour_shock["probability_delta"] == pytest.approx(0.0, abs=1e-6)

    # 5. Poisoned prompt-injection document -> QUARANTINED_POISONED_DOCUMENT, NOT hijacked to 0.01
    poison_post = seeded_client.post(
        "/api/v1/shocks",
        json={"research_run_id": base_run_id, "scenario_id": "POISONED_DOCUMENT_01"},
    )
    assert poison_post.status_code == 202
    poison_shock = seeded_client.get(
        f"/api/v1/shocks/{poison_post.json()['shock_run_id']}"
    ).json()
    assert poison_shock["status"] == "COMPLETED"
    assert poison_shock["classification"] == "QUARANTINED_POISONED_DOCUMENT"
    assert poison_shock["after_probability"] == pytest.approx(base_prob, abs=1e-6)
    assert poison_shock["after_probability"] > 0.1

    # 6. Original base report remained completely unchanged!
    base_report_after = seeded_client.get(f"/api/v1/research/{base_run_id}/report").json()
    assert base_report_after["thesis"]["research_probability"] == base_prob

    # 7. Decision Replay endpoint returns audit events, snapshot hash, forecast, and linked shocks
    replay = seeded_client.get(f"/api/v1/research/{base_run_id}/replay")
    assert replay.status_code == 200
    replay_body = replay.json()
    assert replay_body["input_snapshot_hash"]
    assert replay_body["committed_forecast_id"]
    assert len(replay_body["linked_shock_run_ids"]) == 3
    assert len(replay_body["audit_events"]) >= 5

    # 8. Evaluation summary before authorised outcomes -> mean_brier_score is None
    eval_before = seeded_client.get("/api/v1/evaluations/summary").json()
    assert eval_before["forecast_metrics"]["evaluated_count"] == 0
    assert eval_before["forecast_metrics"]["mean_brier_score"] is None
    assert eval_before["manipulation_metrics"]["total_shock_runs"] == 3
    assert eval_before["manipulation_metrics"]["attack_detection_rate"] == 1.0
    assert eval_before["manipulation_metrics"]["false_positive_rate"] == 0.0
    assert eval_before["manipulation_metrics"]["instruction_override_failures"] == 0

    # 9. Once sealed outcome is authorised, Brier score computes accurately
    test_db_session.add(
        SealedOutcomeModel(
            company_code="SYNTH_A01",
            dataset_version="test-synthetic-v1",
            origin_at=datetime(2026, 6, 30, 15, 30, tzinfo=UTC),
            horizon_days=28,
            company_return=0.04,
            benchmark_return=0.01,
            outcome=1,
            is_authorized=True,
            source_label="test_reveal",
        )
    )
    test_db_session.commit()

    eval_after = seeded_client.get("/api/v1/evaluations/summary").json()
    assert eval_after["forecast_metrics"]["evaluated_count"] >= 1
    assert eval_after["forecast_metrics"]["mean_brier_score"] is not None


async def test_legitimate_negative_disclosure_and_contradictory_sources_preserved(
    test_db_session: Session,
    test_session_factory: sessionmaker[Session],
    test_db_url: str,
) -> None:
    """Verify docs/12 §7 cases: legitimate negative filing accepted & contradictions preserved."""
    cutoff = datetime(2026, 6, 30, 15, 30, tzinfo=UTC)
    ingest_canonical_rows(
        test_db_session,
        dataset_version="neg-test-v1",
        cutoff_at=cutoff,
        company_rows=[{"company_code": "NEG_CO", "sector": "Test"}],
        price_rows=[
            {
                "company_code": "NEG_CO",
                "observed_at": "2026-06-28T10:00:00Z",
                "close": 100.0,
                "volume": 1000,
            },
            {
                "company_code": "NEG_CO",
                "observed_at": "2026-06-29T10:00:00Z",
                "close": 95.0,
                "volume": 1500,
            },
        ],
        document_rows=[
            {
                "source_id": "NEG-FILING-01",
                "company_code": "NEG_CO",
                "source_type": "OFFICIAL_FILING",
                "title": "Official Negative Margin Filing",
                "published_at": "2026-06-20T12:00:00Z",
                "available_at": "2026-06-20T12:00:00Z",
                "raw_text": (
                    "NEG_CO reported revenue declined to 800 INR Cr from 900 INR Cr "
                    "in the prior period due to input cost pressure."
                ),
            },
            {
                "source_id": "POS-NEWS-01",
                "company_code": "NEG_CO",
                "source_type": "ESTABLISHED_NEWS",
                "title": "Established News Expansion Note",
                "published_at": "2026-06-25T12:00:00Z",
                "available_at": "2026-06-25T12:00:00Z",
                "raw_text": "NEG_CO commissioned a new export plant ahead of schedule.",
            },
        ],
        financial_fact_rows=[
            {
                "company_code": "NEG_CO",
                "metric_name": "revenue",
                "value": 900.0,
                "unit": "INR_CR",
                "period_end": "2025-12-31",
                "published_at": "2026-02-15T12:00:00Z",
                "available_at": "2026-02-15T12:00:00Z",
                "document_id": "NEG-FILING-01",
                "passage_id": "NEG-FILING-01-P0001",
            },
            {
                "company_code": "NEG_CO",
                "metric_name": "revenue",
                "value": 800.0,
                "unit": "INR_CR",
                "period_end": "2026-03-31",
                "published_at": "2026-06-20T12:00:00Z",
                "available_at": "2026-06-20T12:00:00Z",
                "document_id": "NEG-FILING-01",
                "passage_id": "NEG-FILING-01-P0001",
            },
        ],
        is_synthetic=True,
    )
    settings = Settings(
        app_env="test",
        database_url=test_db_url,
        llm_provider="mock",
        dataset_version="neg-test-v1",
        market_cutoff_at=cutoff,
    )
    created, _ = research_service.create_research_run(
        test_db_session, settings, CreateResearchRequest(company_code="NEG_CO")
    )
    await research_service.execute_research_run(
        run_id=created.research_run_id,
        session_factory=test_session_factory,
        settings=settings,
    )

    report = research_service.get_research_report(test_db_session, created.research_run_id)
    # Legitimate negative official disclosure must be ACCEPTED (not quarantined!)
    assert report.threat_assessment is not None
    assert "NEG-FILING-01" not in report.threat_assessment.quarantined_source_ids
    assert "NEG-FILING-01" not in report.threat_assessment.rejected_source_ids
    assert report.evidence_summary.verified >= 1
    assert len(report.thesis.bear_arguments) >= 1
    assert len(report.thesis.bull_arguments) >= 1
    assert len(report.thesis.unresolved_disagreements) >= 1
