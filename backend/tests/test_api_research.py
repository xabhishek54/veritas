"""API integration tests for /api/v1/research endpoints."""

from fastapi.testclient import TestClient

from app.db.models import ResearchRunModel


def test_post_research_rejects_future_cutoff_and_unknown_company(
    seeded_client: TestClient,
) -> None:
    bad_co = seeded_client.post("/api/v1/research", json={"company_code": "NOPE"})
    assert bad_co.status_code == 404
    assert bad_co.json()["error"]["code"] == "COMPANY_NOT_FOUND"

    bad_cutoff = seeded_client.post(
        "/api/v1/research",
        json={"company_code": "SYNTH_A01", "cutoff_at": "2026-07-15T00:00:00Z"},
    )
    assert bad_cutoff.status_code == 422
    assert bad_cutoff.json()["error"]["code"] == "INVALID_CUTOFF"


def test_research_lifecycle_idempotency_and_report_endpoints(
    seeded_client: TestClient,
) -> None:
    payload = {
        "company_code": "SYNTH_A01",
        "horizon_days": 28,
        "idempotency_key": "idem-synth-a01-1",
    }
    res1 = seeded_client.post("/api/v1/research", json=payload)
    assert res1.status_code == 202
    run_id = res1.json()["research_run_id"]
    assert res1.json()["status"] == "QUEUED"

    # Retrying with same idempotency_key returns existing run without duplicate creation.
    res2 = seeded_client.post("/api/v1/research", json=payload)
    assert res2.status_code == 202
    assert res2.json()["research_run_id"] == run_id

    # TestClient runs BackgroundTasks synchronously before returning, so run is completed.
    status_res = seeded_client.get(f"/api/v1/research/{run_id}")
    assert status_res.status_code == 200
    assert status_res.json()["status"] in {"COMPLETED", "COMPLETED_WITH_WARNINGS"}

    list_res = seeded_client.get("/api/v1/research?company_code=SYNTH_A01")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    report_res = seeded_client.get(f"/api/v1/research/{run_id}/report")
    assert report_res.status_code == 200
    report = report_res.json()
    assert report["company_code"] == "SYNTH_A01"
    assert report["is_mock_mode"] is True
    assert report["evidence_summary"]["verified"] >= 4

    ev_res = seeded_client.get(f"/api/v1/research/{run_id}/evidence?status=VERIFIED")
    assert ev_res.status_code == 200
    assert ev_res.json()["total"] >= 4
    assert ev_res.json()["items"][0]["sources"][0]["passage_text"]

    agents_res = seeded_client.get(f"/api/v1/research/{run_id}/agents")
    assert agents_res.status_code == 200
    assert len(agents_res.json()["items"]) == 7


def test_report_returns_409_when_run_not_completed(
    seeded_client: TestClient, test_db_session
) -> None:
    queued_run = ResearchRunModel(
        id="00000000-0000-0000-0000-000000000123",
        company_code="SYNTH_A01",
        dataset_version="test-synthetic-v1",
        status="QUEUED",
        llm_provider="mock",
        llm_model="mock-deterministic-v1",
        prompt_bundle_version="v1.0",
        is_mock_mode=True,
    )
    test_db_session.add(queued_run)
    test_db_session.commit()

    resp = seeded_client.get(f"/api/v1/research/{queued_run.id}/report")
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "RESEARCH_NOT_READY"
