"""Programmatic validation suite for the synthetic relational dataset.

Verifies referential integrity, date ordering, financial identities, aggregate reconciliation,
planted operational defects, and all four mandatory demonstration scenarios.
"""

from __future__ import annotations

from typing import Any
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.models import (
    Account,
    ApprovalException,
    CampaignEngagement,
    Contact,
    Contract,
    CustomerFeedback,
    ExpansionSignal,
    HiringPlan,
    Lead,
    OperationalRequest,
    Opportunity,
    OpportunityStageHistory,
    QuarterlyForecast,
    Quote,
    Territory,
    User,
)


def validate_dataset(db: Session) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def _record(name: str, passed: bool, detail: str):
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    # 1. SQLite foreign key check
    fk_violations = db.execute(text("PRAGMA foreign_key_check")).fetchall()
    _record(
        "Foreign Key Integrity",
        len(fk_violations) == 0,
        f"{len(fk_violations)} foreign key violations detected across all tables.",
    )

    # 2. Record counts
    counts = {
        "territories": db.query(Territory).count(),
        "users": db.query(User).count(),
        "accounts": db.query(Account).count(),
        "contacts": db.query(Contact).count(),
        "opportunities": db.query(Opportunity).count(),
        "opportunity_stage_history": db.query(OpportunityStageHistory).count(),
        "leads": db.query(Lead).count(),
        "quotes": db.query(Quote).count(),
        "contracts": db.query(Contract).count(),
        "approval_exceptions": db.query(ApprovalException).count(),
        "operational_requests": db.query(OperationalRequest).count(),
        "customer_feedback": db.query(CustomerFeedback).count(),
        "expansion_signals": db.query(ExpansionSignal).count(),
        "campaign_engagements": db.query(CampaignEngagement).count(),
        "quarterly_forecasts": db.query(QuarterlyForecast).count(),
        "hiring_plans": db.query(HiringPlan).count(),
    }
    _record(
        "Table Population Targets",
        counts["accounts"] == 2000 and counts["opportunities"] == 5000 and counts["contacts"] == 8000,
        f"Accounts={counts['accounts']}, Contacts={counts['contacts']}, Opportunities={counts['opportunities']}, Quotes={counts['quotes']}, Contracts={counts['contracts']}.",
    )

    # 3. Synthetic labeling check
    non_synth_accts = db.query(Account).filter(Account.is_synthetic == False).count()  # noqa: E712
    non_synth_opps = db.query(Opportunity).filter(Opportunity.is_synthetic == False).count()  # noqa: E712
    _record(
        "All Records Marked Synthetic",
        non_synth_accts == 0 and non_synth_opps == 0,
        f"Non-synthetic accounts={non_synth_accts}, non-synthetic opportunities={non_synth_opps}.",
    )

    # 4. Date consistency: contracts end_date > start_date; closed opps close_date >= created_date
    bad_contract_dates = db.query(Contract).filter(Contract.end_date <= Contract.start_date).count()
    bad_opp_dates = (
        db.query(Opportunity)
        .filter(Opportunity.stage.in_(["Closed Won", "Closed Lost"]), Opportunity.close_date < Opportunity.created_date)
        .count()
    )
    _record(
        "Date Relationship Consistency",
        bad_contract_dates == 0 and bad_opp_dates == 0,
        f"Invalid contract date spans={bad_contract_dates}, inverted closed opp dates={bad_opp_dates}.",
    )

    # 5. Financial calculation consistency: quote net_arr == round(list_price_arr*(1-disc/100), 2) within $2 rounding
    bad_quotes = 0
    for q in db.query(Quote).all():
        expected_net = round(q.list_price_arr * (1.0 - q.discount_pct / 100.0), 2)
        expected_tcv = round(q.net_arr * (q.term_months / 12.0), 2)
        if abs(q.net_arr - expected_net) > 2.0 or abs(q.tcv_amount - expected_tcv) > 2.0:
            bad_quotes += 1
    _record(
        "Quote Financial Arithmetic",
        bad_quotes == 0,
        f"{bad_quotes} quotes with net_arr or TCV arithmetic mismatch.",
    )

    # 6. Aggregate reconciliation: QuarterlyForecast.actual_bookings_arr == SUM(Closed Won acv_arr)
    opp_won_total = (
        db.query(func.sum(Opportunity.acv_arr))
        .filter(
            Opportunity.stage == "Closed Won",
            Opportunity.close_quarter.in_(
                ["2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]
            ),
        )
        .scalar()
        or 0.0
    )
    qf_total = db.query(func.sum(QuarterlyForecast.actual_bookings_arr)).scalar() or 0.0
    _record(
        "Bookings Aggregate Reconciliation",
        abs(opp_won_total - qf_total) < 1.0,
        f"Closed Won Opp ARR sum (${opp_won_total:,.2f}) vs QuarterlyForecast actual sum (${qf_total:,.2f}).",
    )

    # 7. Planted defects verification
    dups = db.query(Account).filter(Account.duplicate_of_id.isnot(None)).count()
    conflicts = db.query(Account).filter(Account.secondary_owner_id.isnot(None)).count()
    missing = db.query(Account).filter(Account.missing_fields_flag == True).count()  # noqa: E712
    misrouted = db.query(Lead).filter(Lead.is_misrouted == True).count()  # noqa: E712
    stalled = db.query(Opportunity).filter(Opportunity.is_stalled == True).count()  # noqa: E712
    _record(
        "Planted Operational Defects Present",
        dups >= 20 and conflicts >= 25 and missing >= 40 and misrouted >= 60 and stalled >= 40,
        f"Duplicates={dups}, OwnershipConflicts={conflicts}, MissingFields={missing}, MisroutedLeads={misrouted}, StalledOpps={stalled}.",
    )

    # 8. Four Mandatory Scenario Anchors Verification
    ne = db.query(Territory).filter(Territory.code == "TER-NE-ENT").first()
    ne_q4 = db.query(QuarterlyForecast).filter(QuarterlyForecast.territory_id == ne.id, QuarterlyForecast.quarter == "2026-Q4").first() if ne else None
    sc1_ok = bool(ne_q4 and ne_q4.submitted_forecast_arr > ne_q4.actual_bookings_arr * 1.20)
    _record(
        "Scenario 1 Anchor (Northeast Forecast Deterioration)",
        sc1_ok,
        f"NE 2026-Q4 Submitted=${ne_q4.submitted_forecast_arr:,.0f} vs Actual=${ne_q4.actual_bookings_arr:,.0f}." if ne_q4 else "Missing NE Q4 record.",
    )

    cc = db.query(Territory).filter(Territory.code == "TER-COM-CEN").first()
    cc_accts = db.query(Account).filter(Account.territory_id == cc.id, Account.status != "Churned").count() if cc else 0
    cc_eff_reps = (
        db.query(func.sum(User.ramp_factor)).filter(User.territory_id == cc.id, User.role == "AE").scalar() or 0.0
    ) if cc else 0.0
    sc2_ok = bool(cc and cc_eff_reps > 0 and (cc_accts / cc_eff_reps) > cc.target_accounts_per_rep * 1.5)
    _record(
        "Scenario 2 Anchor (Commercial Central Overload)",
        sc2_ok,
        f"Commercial Central active accounts={cc_accts}, effective reps={cc_eff_reps:.2f} ({cc_accts / cc_eff_reps:.1f} accts/eff rep vs 38 policy cap)." if cc_eff_reps else "Missing Commercial Central.",
    )

    opp_1042 = db.query(Opportunity).filter(Opportunity.opp_code == "OPP-1042").first()
    qte_1042 = db.query(Quote).filter(Quote.quote_code == "QTE-1042").first()
    ctr_1042 = db.query(Contract).filter(Contract.contract_code == "CTR-1042").first()
    sc3_ok = bool(opp_1042 and qte_1042 and ctr_1042 and qte_1042.discount_pct == 28.0)
    _record(
        "Scenario 3 Anchor (Apex Meridian Booking Discrepancies)",
        sc3_ok,
        f"OPP-1042 (${opp_1042.acv_arr:,.0f}) vs QTE-1042 (${qte_1042.net_arr:,.0f}, {qte_1042.discount_pct}% disc) & CTR-1042 billing={ctr_1042.billing_start_date}." if sc3_ok else "Missing Scenario 3 records.",
    )

    ns = db.query(Account).filter(Account.account_code == "ACC-0014").first()
    ns_sigs = db.query(ExpansionSignal).filter(ExpansionSignal.account_id == ns.id).count() if ns else 0
    sc4_ok = bool(ns and ns.name == "Northstar Capital Group" and ns_sigs >= 2)
    _record(
        "Scenario 4 Anchor (Northstar Capital Expansion)",
        sc4_ok,
        f"ACC-0014 ({ns.name if ns else 'N/A'}) current ARR=${ns.current_arr:,.0f}, seats={ns.seats_active}/{ns.seats_purchased}, expansion signals={ns_sigs}.",
    )

    all_passed = all(c["passed"] for c in checks)
    return {
        "status": "PASSED" if all_passed else "FAILED",
        "total_checks": len(checks),
        "passed_checks": sum(1 for c in checks if c["passed"]),
        "counts": counts,
        "checks": checks,
    }
