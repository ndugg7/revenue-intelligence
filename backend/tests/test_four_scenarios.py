"""End-to-end verification tests for all four mandatory demonstration scenarios."""

from __future__ import annotations


def test_scenario1_northeast_forecast_deterioration(client, fresh_db):
    res = client.get("/api/forecasting/diagnostics?territory_code=TER-NE-ENT")
    assert res.status_code == 200
    d = res.json()

    # Accuracy measurably deteriorated in 2026-Q3/Q4 vs baseline
    early_wape = d["deterioration_comparison"]["baseline_2025q1_to_2026q2"]["wape_pct"]
    recent_wape = d["deterioration_comparison"]["deteriorated_2026q3_to_2026q4"]["wape_pct"]
    assert recent_wape > early_wape + 12.0
    assert d["deterioration_comparison"]["deteriorated_2026q3_to_2026q4"]["bias_pct"] > 20.0

    # Root causes are quantitatively backed by underlying SQL records
    rc = d["root_cause_metrics"]
    assert rc["late_stage_avg_days"] > rc["segment_peer_avg_days"] * 1.4
    assert rc["past_due_deals_count"] >= 12
    assert rc["stalled_deals_count"] >= 20
    assert rc["trailing_2q_win_rate_pct"] < rc["baseline_win_rate_pct"]

    # Pipeline attribution sums cleanly
    attr = d["weighted_pipeline_attribution"]
    expected_sum = round(
        attr["driver_1_crm_hygiene_inflation_arr"]
        + attr["driver_2_stalled_deal_slippage_arr"]
        + attr["driver_3_uncalibrated_stage_weights_arr"],
        2,
    )
    assert abs(expected_sum - attr["total_estimated_overstatement_arr"]) < 1.0
    assert len(d["actionable_improvement_plan"]) == 4


def test_scenario2_commercial_territory_imbalance(client, fresh_db):
    cap = client.get("/api/salesops/territories?segment=Commercial").json()
    by_code = {t["code"]: t for t in cap["territories"]}
    cc = by_code["TER-COM-CEN"]
    cs = by_code["TER-COM-S"]

    assert cc["status"] == "Overloaded"
    assert cc["capacity_utilization_pct"] > 150.0
    assert cs["status"] == "Slack Capacity"

    # Run simulator: transfer 45 accounts to Commercial South + add 2 new hires (6-month ramp)
    sim = client.post(
        "/api/salesops/simulate",
        json={
            "source_territory_code": "TER-COM-CEN",
            "target_territory_code": "TER-COM-S",
            "accounts_to_transfer": 45,
            "additional_hires": 2,
            "ramp_months": 6,
            "quarters_ahead": 1,
        },
    ).json()

    assert sim["scenario_type"] == "WHAT_IF_SIMULATION"
    assert sim["source_territory"]["revised_horizon"]["active_accounts"] == cc["active_accounts"] - 45
    assert sim["source_territory"]["revised_steady_state"]["capacity_utilization_pct"] < 100.0
    assert sim["target_territory"]["revised"]["active_accounts"] == cs["active_accounts"] + 45
    assert sim["revenue_implications"]["net_quarterly_lift_steady_arr"] > 0
    assert len(sim["assumptions"]) >= 4
    assert len(sim["remaining_constraints"]) >= 1


def test_scenario3_incorrect_commercial_booking_end_to_end(client, fresh_db):
    # Step 1: Inspect blocked deal OPP-1042 (Apex Meridian Logistics)
    d0 = client.get("/api/dealops/deals/OPP-1042").json()
    assert d0["readiness"]["readiness_status"] == "BLOCKED"
    assert d0["readiness"]["ai_override_permitted"] is False
    assert d0["readiness"]["passed_gates"] == 1  # Only Quote-Contract ARR matches initially
    assert d0["opportunity"]["acv_arr"] == 162000.0
    assert d0["quote"]["net_arr"] == 144000.0
    assert d0["quote"]["discount_pct"] == 28.0
    assert len(d0["readiness"]["policy_citations"]) >= 2

    # Negative UAT: Attempting to finalize booking while BLOCKED must fail with 400!
    bad_book = client.post(
        "/api/dealops/deals/OPP-1042/action",
        json={"action": "finalize_booking", "actor": "Rep Override Attempt", "notes": "Try bypassing gates"},
    )
    assert bad_book.status_code == 400
    assert "Booking blocked by deterministic validation engine" in bad_book.json()["detail"]

    # Step 2: Escalate to Finance & Legal
    d1 = client.post(
        "/api/dealops/deals/OPP-1042/action",
        json={"action": "escalate_finance_legal", "actor": "Natalie Pierce", "notes": "Escalating 28% discount, billing lag, and 30d termination"},
    ).json()
    assert any(e["status"] == "Escalated" for e in d1["exceptions"])

    # Step 3: Controlled resolution of all discrepancies
    client.post("/api/dealops/deals/OPP-1042/action", json={"action": "sync_crm_arr", "actor": "Natalie Pierce", "notes": "Synced CRM ARR to $144,000"})
    client.post("/api/dealops/deals/OPP-1042/action", json={"action": "align_billing_date", "actor": "Natalie Pierce", "notes": "Aligned billing start to 2027-01-01"})
    client.post("/api/dealops/deals/OPP-1042/action", json={"action": "approve_finance", "actor": "Arthur Caldwell (Finance)", "notes": "Approved 28% multi-year discount & Net 60"})
    d_ready = client.post("/api/dealops/deals/OPP-1042/action", json={"action": "approve_legal", "actor": "Rebecca Sterling (Legal)", "notes": "Approved amended 30-day clause"}).json()

    # Step 4: Readiness deterministically recalculates to READY (5/5 gates)
    assert d_ready["readiness"]["readiness_status"] == "READY"
    assert d_ready["readiness"]["passed_gates"] == 5

    # Step 5: Finalize booking succeeds and persists auditable history
    d_booked = client.post("/api/dealops/deals/OPP-1042/action", json={"action": "finalize_booking", "actor": "Natalie Pierce", "notes": "All 5 gates passed; booking released."}).json()
    assert d_booked["readiness"]["readiness_status"] == "BOOKED"
    assert d_booked["contract"]["booking_status"] == "Booked"
    assert len(d_booked["audit_history"]) >= 6


def test_scenario4_enterprise_account_expansion(client, fresh_db):
    acct_list = client.get("/api/gtm/accounts?only_expansion_ready=true").json()
    assert any(a["account_code"] == "ACC-0014" for a in acct_list["accounts"])

    detail = client.get("/api/gtm/accounts/ACC-0014").json()
    assert detail["account"]["name"] == "Northstar Capital Group"
    assert detail["priority_scoring"]["total_score"] >= 85
    assert detail["priority_scoring"]["seat_utilization_pct"] == 92.0
    assert len(detail["stakeholders"]) == 6
    assert any("Priya Nair" in g for g in detail["coverage_gaps"])
    assert len(detail["expansion_signals"]) == 3
    assert all(not s["recorded_in_crm"] for s in detail["expansion_signals"])
    assert detail["recommendation"]["estimated_expansion_arr"] == 310000.0

    # Test illustrative AI workflow ROI calculator
    roi = client.post(
        "/api/gtm/roi",
        json={
            "target_users": 30,
            "hours_saved_per_user_weekly": 5.5,
            "loaded_hourly_rate_usd": 145.0,
            "adoption_rate_pct": 75.0,
            "working_weeks_per_year": 48,
            "proposed_expansion_acv_usd": 270000.0,
            "implementation_cost_usd": 25000.0,
        },
    ).json()
    assert roi["model_classification"] == "ILLUSTRATIVE_WORKFLOW_ROI_MODEL"
    # Verify exact math: 30 * 5.5 * 48 = 7920 gross hrs -> *0.75 = 5940 hrs -> *145 = $861,300
    assert roi["outputs"]["gross_annual_hours_reclaimed"] == 7920.0
    assert roi["outputs"]["adoption_adjusted_hours_reclaimed"] == 5940.0
    assert roi["outputs"]["annual_productivity_value_usd"] == 861300.0
    assert roi["outputs"]["year1_net_value_usd"] == 566300.0
    assert roi["outputs"]["payback_months"] == 4.1
