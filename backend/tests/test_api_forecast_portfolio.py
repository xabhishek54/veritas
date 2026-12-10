"""API tests for forecasts and paper portfolio endpoints."""

from fastapi.testclient import TestClient


def test_research_run_commits_forecast_and_builds_portfolio(seeded_client: TestClient) -> None:
    res = seeded_client.post(
        "/api/v1/research",
        json={"company_code": "SYNTH_A01", "horizon_days": 28},
    )
    assert res.status_code == 202
    run_id = res.json()["research_run_id"]

    report_res = seeded_client.get(f"/api/v1/research/{run_id}/report")
    assert report_res.status_code == 200
    report = report_res.json()
    assert report["forecast"] is not None
    forecast_id = report["forecast"]["forecast_id"]

    fc_list = seeded_client.get("/api/v1/forecasts?company_code=SYNTH_A01")
    assert fc_list.status_code == 200
    assert fc_list.json()["total"] == 1

    fc_detail = seeded_client.get(f"/api/v1/forecasts/{forecast_id}")
    assert fc_detail.status_code == 200
    assert fc_detail.json()["horizon_days"] == 28

    eval_res = seeded_client.get(f"/api/v1/forecasts/{forecast_id}/evaluation")
    assert eval_res.status_code == 200
    assert eval_res.json()["evaluation_status"] == "OUTCOMES_NOT_RELEASED"

    port_res = seeded_client.get("/api/v1/portfolio")
    assert port_res.status_code == 200
    port = port_res.json()
    assert port["status"] == "VALID"
    assert port["constraints"]["weights_sum_to_one"] is True
    assert port["constraints"]["position_cap_respected"] is True
    assert len(port["positions"]) == 1
    assert port["positions"][0]["company_code"] == "SYNTH_A01"
    assert port["positions"][0]["weight"] == 0.25
    assert port["cash_weight"] == 0.75
