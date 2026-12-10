"""API tests for health, dataset status, companies, and cutoff enforcement."""

from datetime import UTC, datetime

from fastapi.testclient import TestClient


def test_health_endpoint(seeded_client: TestClient) -> None:
    resp = seeded_client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok"}
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["x-request-id"]


def test_dataset_status_reports_synthetic_fixture(seeded_client: TestClient) -> None:
    resp = seeded_client.get("/api/v1/dataset/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["has_dataset"] is True
    assert data["is_synthetic"] is True
    assert data["company_count"] == 2
    assert data["llm_provider"] == "mock"
    assert any("Synthetic" in w for w in data["warnings"])


def test_company_list_and_search(seeded_client: TestClient) -> None:
    resp = seeded_client.get("/api/v1/companies")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert [item["company_code"] for item in body["items"]] == ["SYNTH_A01", "SYNTH_A02"]
    # Each company has 48 rows total in fixture, 45 pre-cutoff and 3 post-cutoff.
    assert body["items"][0]["price_count"] == 45

    filtered = seeded_client.get("/api/v1/companies?search=A02")
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["company_code"] == "SYNTH_A02"


def test_company_detail_and_cutoff_enforcement(seeded_client: TestClient) -> None:
    detail = seeded_client.get("/api/v1/companies/SYNTH_A01")
    assert detail.status_code == 200
    body = detail.json()
    assert body["coverage"]["price_observations"] == 45
    assert body["coverage"]["excluded_post_cutoff_prices"] == 3

    prices = seeded_client.get("/api/v1/companies/SYNTH_A01/prices")
    assert prices.status_code == 200
    price_body = prices.json()
    assert len(price_body["points"]) == 45

    cutoff = datetime(2026, 6, 30, 15, 30, tzinfo=UTC)
    for point in price_body["points"]:
        obs = datetime.fromisoformat(point["observed_at"].replace("Z", "+00:00"))
        assert obs <= cutoff


def test_unknown_company_returns_standard_error_envelope(seeded_client: TestClient) -> None:
    resp = seeded_client.get("/api/v1/companies/DOES_NOT_EXIST")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "COMPANY_NOT_FOUND"
    assert body["error"]["request_id"]


def test_invalid_price_interval_returns_422(seeded_client: TestClient) -> None:
    resp = seeded_client.get("/api/v1/companies/SYNTH_A01/prices?interval=1h")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "DATA_VALIDATION_FAILED"

