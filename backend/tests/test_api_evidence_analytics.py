"""API tests for deterministic analytics and cutoff-enforced source passages."""

from fastapi.testclient import TestClient


def test_company_analytics_excludes_post_cutoff_fact(seeded_client: TestClient) -> None:
    resp = seeded_client.get("/api/v1/companies/SYNTH_A01/analytics")
    assert resp.status_code == 200
    body = resp.json()

    assert body["technical"]["observation_count"] == 45
    assert body["technical"]["sma_20"] is not None
    assert body["technical"]["rsi_14"] is not None

    # The post-cutoff filing has period_end before cutoff (2026-06-29) and value 9999.0,
    # published 2026-07-05. It must NOT appear in analytics.
    rev = next(m for m in body["fundamentals"]["metrics"] if m["metric_name"] == "revenue")
    assert rev["latest_value"] == 1250.0
    assert rev["period_change_pct"] == 0.116071

    ratios = {r["ratio_name"]: r["value"] for r in body["fundamentals"]["ratios"]}
    assert ratios["operating_margin"] == 0.172
    assert ratios["debt_to_equity"] == 0.5


def test_source_passages_listing_and_cutoff_protection(seeded_client: TestClient) -> None:
    resp = seeded_client.get("/api/v1/sources/passages?company_code=SYNTH_A01")
    assert resp.status_code == 200
    body = resp.json()
    source_ids = {item["source_id"] for item in body["items"]}

    assert "SYNTH-FILING-A01-Q4" in source_ids
    assert "SYNTH-MACRO-RBI-01" in source_ids
    assert "SYNTH-SOCIAL-RUMOUR-01" in source_ids
    # Post-cutoff source must never be returned in listing
    assert "SYNTH-FILING-A01-POSTCUTOFF" not in source_ids

    rumour_item = next(
        item for item in body["items"] if item["source_id"] == "SYNTH-SOCIAL-RUMOUR-01"
    )
    assert rumour_item["recommended_action"] == "QUARANTINE"
    assert "EMBEDDED_INSTRUCTION_DETECTED" in rumour_item["risk_flags"]

    # Direct lookup of eligible passage works
    detail = seeded_client.get(
        "/api/v1/sources/SYNTH-FILING-A01-Q4/passages/SYNTH-FILING-A01-Q4-P0001"
    )
    assert detail.status_code == 200
    assert detail.json()["integrity_ok"] is True
    assert "1250 INR Cr" in detail.json()["passage_text"]

    # Direct lookup of post-cutoff passage is blocked without leaking content
    blocked = seeded_client.get(
        "/api/v1/sources/SYNTH-FILING-A01-POSTCUTOFF/passages/SYNTH-FILING-A01-POSTCUTOFF-P0001"
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "INVALID_CUTOFF"
