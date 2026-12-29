"""Tests validating synthetic dataset integrity, arithmetic, and strict metric definitions."""

from __future__ import annotations

from app.db import SessionLocal
from app.validator import validate_dataset


def test_dataset_validation_all_checks_pass(client):
    db = SessionLocal()
    try:
        report = validate_dataset(db)
    finally:
        db.close()
    assert report["status"] == "PASSED"
    assert report["passed_checks"] == report["total_checks"]
    assert report["counts"]["accounts"] == 2000
    assert report["counts"]["contacts"] == 8000
    assert report["counts"]["opportunities"] == 5000
    assert report["counts"]["quotes"] == 1000
    assert report["counts"]["contracts"] == 800


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["dataset_validation_status"] == "PASSED"
    assert body["live_llm_enabled"] is False


def test_executive_metrics_strict_separation_and_export(client):
    res = client.get("/api/executive/overview?quarter=2026-Q4")
    assert res.status_code == 200
    data = res.json()
    kpis = data["kpis"]
    # TCV bookings >= ARR bookings because multi-year terms >= 12 months
    assert kpis["tcv_bookings"] >= kpis["bookings_arr"] > 0
    # Bookings ARR equals New + Expansion + Renewal
    assert abs((kpis["new_bookings_arr"] + kpis["expansion_bookings_arr"] + kpis["renewal_bookings_arr"]) - kpis["bookings_arr"]) < 1.0
    # Recognized YTD revenue is distinct from total TCV bookings
    assert kpis["recognized_revenue_ytd"] != kpis["tcv_bookings"]
    assert "active_arr" in data["metric_definitions"]
    assert "tcv_bookings" in data["metric_definitions"]

    csv_res = client.get("/api/executive/export?quarter=2026-Q4")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Territory Code" in csv_res.text
    assert "TER-NE-ENT" in csv_res.text


def test_forecast_holdout_evaluates_same_model_as_live(client):
    res = client.get("/api/forecasting/overview")
    assert res.status_code == 200
    body = res.json()
    assert body["model_metadata"]["same_model_evaluated_and_deployed"] is True
    assert body["model_metadata"]["classification"] == "HOLDOUT_VALIDATED_FORECAST"
    assert body["holdout_evaluation"]["observations"] == 72  # 6 quarters * 12 territories
    assert body["holdout_evaluation"]["calibrated_model"]["wape_pct"] > 0
    assert body["live_forward_projection"]["target_quarter"] == "2027-Q1"

    # Verify what-if scenario is distinctly classified and responsive
    wi = client.post(
        "/api/forecasting/what-if",
        json={"win_rate_delta_pp": 3.0, "pipeline_volume_delta_pct": 10.0, "additional_ramped_reps": 2},
    )
    assert wi.status_code == 200
    wi_data = wi.json()
    assert wi_data["classification"] == "WHAT_IF_SCENARIO_SIMULATION"
    assert wi_data["simulated_quarterly_bookings_arr"] > wi_data["baseline_calibrated_forecast_arr"]
