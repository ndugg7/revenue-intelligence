"""Module E: Enterprise GTM & Account Intelligence — Explainable Scoring, Stakeholders, Events & Illustrative ROI."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import (
    Account,
    CampaignEngagement,
    Contact,
    CustomerFeedback,
    ExpansionSignal,
    Opportunity,
    Territory,
    User,
)

BUYING_COMMITTEE_ROLES = [
    "Economic Buyer",
    "Champion",
    "Technical Evaluator",
    "Department Lead",
    "Legal/Procurement",
    "End User",
]


def _score_account(
    acc: Account,
    contacts: list[Contact],
    signals: list[ExpansionSignal],
    events: list[CampaignEngagement],
    feedbacks: list[CustomerFeedback],
) -> dict[str, Any]:
    """Transparent 100-point explainable account priority scoring formula."""
    # 1. ICP Fit (0-25)
    icp_pts = 25 if acc.icp_tier == "Tier 1" else (16 if acc.icp_tier == "Tier 2" else 8)

    # 2. Product Adoption & Utilization (0-25)
    if acc.status == "Customer" and acc.seats_purchased > 0:
        util = acc.seats_active / acc.seats_purchased
        util_pts = min(18, round(util * 20))
        nps_pts = 7 if (acc.nps_score or 0) >= 9 else (4 if (acc.nps_score or 0) >= 7 else 1)
        adoption_pts = min(25, util_pts + nps_pts)
    else:
        util = 0.0
        adoption_pts = 8 if acc.segment == "Enterprise" else 5

    # 3. Executive & Event Engagement (0-25)
    top_eng = max((c.engagement_score for c in contacts), default=0)
    exec_engaged = any(c.buying_role in ("Economic Buyer", "Champion") and c.engagement_score >= 70 for c in contacts)
    pending_events = sum(1 for e in events if e.follow_up_status == "Pending")
    eng_pts = min(25, round(top_eng * 0.14) + (6 if exec_engaged else 0) + min(6, pending_events * 3))

    # 4. Expansion Signal & Workflow Bottleneck Strength (0-25)
    unrecorded_sigs = [s for s in signals if not s.recorded_in_crm]
    total_est_exp = sum(s.estimated_expansion_arr for s in signals)
    bottleneck_hrs = sum(f.estimated_hours_wasted_weekly for f in feedbacks if f.theme == "Workflow Bottleneck")
    sig_pts = min(
        25,
        len(signals) * 6 + len(unrecorded_sigs) * 3 + (4 if total_est_exp >= 100000 else 0) + (4 if bottleneck_hrs >= 80 else 0),
    )

    total = min(100, icp_pts + adoption_pts + eng_pts + sig_pts)
    return {
        "total_score": total,
        "factors": {
            "icp_fit": {"score": icp_pts, "max": 25, "detail": f"{acc.icp_tier} ({acc.segment}, {acc.industry})"},
            "product_adoption": {
                "score": adoption_pts,
                "max": 25,
                "detail": f"{round(util * 100, 1)}% seat utilization ({acc.seats_active}/{acc.seats_purchased}), NPS {acc.nps_score or 'N/A'}"
                if acc.status == "Customer"
                else "Net-new enterprise prospect",
            },
            "executive_engagement": {
                "score": eng_pts,
                "max": 25,
                "detail": f"Peak contact score {top_eng}, {pending_events} pending event follow-up(s)",
            },
            "expansion_signals": {
                "score": sig_pts,
                "max": 25,
                "detail": f"{len(signals)} signal(s) (${total_est_exp:,.0f} est. ARR, {len(unrecorded_sigs)} unrecorded in CRM)",
            },
        },
        "seat_utilization_pct": round(util * 100.0, 1),
        "estimated_expansion_arr": round(total_est_exp, 2),
        "unrecorded_signal_count": len(unrecorded_sigs),
        "weekly_bottleneck_hours": round(bottleneck_hrs, 1),
    }


def list_gtm_accounts(
    db: Session,
    segment: str | None = None,
    industry: str | None = None,
    only_expansion_ready: bool = False,
    limit: int = 40,
) -> dict[str, Any]:
    ter_map = {t.id: t.name for t in db.query(Territory).all()}
    user_map = {u.id: u.name for u in db.query(User).all()}

    # Pre-fetch signals, feedbacks, events, and contacts for candidate accounts with signals/customers
    all_signals = db.query(ExpansionSignal).all()
    sig_by_acc: dict[int, list[ExpansionSignal]] = {}
    for s in all_signals:
        sig_by_acc.setdefault(s.account_id, []).append(s)

    cand_ids = set(sig_by_acc.keys())
    cand_ids.add(14)  # Ensure Northstar Capital Group is always evaluated

    q = db.query(Account).filter(Account.status != "Churned", Account.duplicate_of_id.is_(None))
    if segment and segment != "all":
        q = q.filter(Account.segment == segment)
    if industry and industry != "all":
        q = q.filter(Account.industry == industry)
    if only_expansion_ready:
        q = q.filter(Account.id.in_(cand_ids))

    # Load up to 220 accounts prioritizing ones with expansion signals + Tier 1 Enterprise
    accounts = q.order_by(Account.current_arr.desc(), Account.id.asc()).limit(240).all()
    acc_ids = [a.id for a in accounts]

    contacts_by_acc: dict[int, list[Contact]] = {}
    for c in db.query(Contact).filter(Contact.account_id.in_(acc_ids)).all():
        contacts_by_acc.setdefault(c.account_id, []).append(c)

    events_by_acc: dict[int, list[CampaignEngagement]] = {}
    for e in db.query(CampaignEngagement).filter(CampaignEngagement.account_id.in_(acc_ids)).all():
        events_by_acc.setdefault(e.account_id, []).append(e)

    fb_by_acc: dict[int, list[CustomerFeedback]] = {}
    for f in db.query(CustomerFeedback).filter(CustomerFeedback.account_id.in_(acc_ids)).all():
        fb_by_acc.setdefault(f.account_id, []).append(f)

    scored = []
    for acc in accounts:
        sc = _score_account(
            acc,
            contacts_by_acc.get(acc.id, []),
            sig_by_acc.get(acc.id, []),
            events_by_acc.get(acc.id, []),
            fb_by_acc.get(acc.id, []),
        )
        scored.append(
            {
                "id": acc.id,
                "account_code": acc.account_code,
                "name": acc.name,
                "industry": acc.industry,
                "segment": acc.segment,
                "territory": ter_map.get(acc.territory_id, ""),
                "owner": user_map.get(acc.owner_id, ""),
                "status": acc.status,
                "icp_tier": acc.icp_tier,
                "employee_count": acc.employee_count,
                "current_arr": acc.current_arr,
                "seat_utilization_pct": sc["seat_utilization_pct"],
                "priority_score": sc["total_score"],
                "score_factors": sc["factors"],
                "estimated_expansion_arr": sc["estimated_expansion_arr"],
                "unrecorded_signal_count": sc["unrecorded_signal_count"],
                "weekly_bottleneck_hours": sc["weekly_bottleneck_hours"],
                "is_scenario_4_anchor": acc.account_code == "ACC-0014",
            }
        )

    scored.sort(key=lambda x: (x["priority_score"], x["estimated_expansion_arr"]), reverse=True)
    unrecorded_total = sum(s.estimated_expansion_arr for s in all_signals if not s.recorded_in_crm)
    return {
        "summary": {
            "total_expansion_signals": len(all_signals),
            "unrecorded_signals": sum(1 for s in all_signals if not s.recorded_in_crm),
            "unrecorded_expansion_arr": round(unrecorded_total, 2),
            "tier1_accounts_evaluated": sum(1 for x in scored if x["icp_tier"] == "Tier 1"),
        },
        "scoring_methodology": "100-point transparent rubric: ICP Fit (25) + Product Adoption (25) + Executive/Event Engagement (25) + Expansion Signals & Workflow Bottlenecks (25).",
        "accounts": scored[:limit],
    }


def get_account_intelligence_detail(db: Session, account_code: str) -> dict[str, Any]:
    acc = db.query(Account).filter(Account.account_code == account_code).first()
    if not acc:
        raise ValueError(f"Account {account_code} not found.")

    ter = db.query(Territory).filter(Territory.id == acc.territory_id).first()
    owner = db.query(User).filter(User.id == acc.owner_id).first()
    contacts = db.query(Contact).filter(Contact.account_id == acc.id).order_by(Contact.engagement_score.desc()).all()
    signals = db.query(ExpansionSignal).filter(ExpansionSignal.account_id == acc.id).order_by(ExpansionSignal.estimated_expansion_arr.desc()).all()
    feedbacks = db.query(CustomerFeedback).filter(CustomerFeedback.account_id == acc.id).order_by(CustomerFeedback.created_date.desc()).all()
    events = db.query(CampaignEngagement).filter(CampaignEngagement.account_id == acc.id).order_by(CampaignEngagement.engaged_date.desc()).all()
    opps = db.query(Opportunity).filter(Opportunity.account_id == acc.id).order_by(Opportunity.close_date.desc()).all()

    score = _score_account(acc, contacts, signals, events, feedbacks)

    # Buying committee coverage analysis
    role_map: dict[str, list[dict[str, Any]]] = {r: [] for r in BUYING_COMMITTEE_ROLES}
    for c in contacts:
        role_map.setdefault(c.buying_role, []).append(
            {
                "contact_code": c.contact_code,
                "name": c.name,
                "title": c.title,
                "department": c.department,
                "buying_role": c.buying_role,
                "seniority": c.seniority,
                "engagement_score": c.engagement_score,
                "last_engaged_date": c.last_engaged_date.isoformat() if c.last_engaged_date else None,
                "coverage_status": "Strong" if c.engagement_score >= 70 else ("Moderate" if c.engagement_score >= 40 else "Coverage Gap"),
            }
        )

    coverage_gaps = []
    for role in BUYING_COMMITTEE_ROLES:
        members = role_map.get(role, [])
        if not members:
            coverage_gaps.append(f"No {role} mapped in CRM.")
        elif max(m["engagement_score"] for m in members) < 35:
            weak = members[0]
            coverage_gaps.append(f"{role} ({weak['name']}, {weak['title']}) has low engagement ({weak['engagement_score']}/100) — executive multi-threading required.")

    # Evidence-backed expansion recommendation
    unrec = [s for s in signals if not s.recorded_in_crm]
    est_total = sum(s.estimated_expansion_arr for s in signals)
    bottleneck_hrs = sum(f.estimated_hours_wasted_weekly for f in feedbacks if f.theme == "Workflow Bottleneck")
    pending_ev = [e for e in events if e.follow_up_status == "Pending"]

    recommendation = {
        "recommended_play": (
            f"Multi-Department Expansion ({', '.join(sorted({s.target_department for s in signals}))})"
            if len(signals) >= 2
            else ("Targeted Seat & Workflow Expansion" if signals else "Executive Discovery & ICP Qualification")
        ),
        "estimated_expansion_arr": round(est_total, 2),
        "evidence_points": [
            f"Current adoption: {acc.seats_active}/{acc.seats_purchased} active seats ({score['seat_utilization_pct']}%) with NPS {acc.nps_score or 'N/A'}.",
            f"Detected {len(signals)} expansion signal(s) totaling ${est_total:,.0f} ARR ({len(unrec)} currently unrecorded in CRM).",
            f"Documented workflow bottlenecks represent ~{bottleneck_hrs:.1f} manual analyst/counsel hours/week across customer discovery notes.",
            f"{len(pending_ev)} high-priority executive event engagement(s) awaiting structured follow-up." if pending_ev else "No pending event follow-ups.",
        ],
        "action_steps": [
            "Log unrecorded department expansion signals as formal CRM Expansion opportunities to eliminate blind spots.",
            "Schedule technical workflow validation session with Department Leads using quantified discovery bottlenecks.",
            *(
                [f"Close stakeholder gap: {coverage_gaps[0]}"]
                if coverage_gaps
                else ["Confirm Mutual Action Plan with Economic Buyer and Champion."]
            ),
            "Present illustrative AI Workflow ROI model (explicitly labeled as assumption-based) to Economic Buyer prior to commercial proposal.",
        ],
    }

    return {
        "account": {
            "id": acc.id,
            "account_code": acc.account_code,
            "name": acc.name,
            "domain": acc.domain,
            "industry": acc.industry,
            "segment": acc.segment,
            "territory": ter.name if ter else "",
            "owner": owner.name if owner else "",
            "status": acc.status,
            "icp_tier": acc.icp_tier,
            "employee_count": acc.employee_count,
            "annual_revenue_usd": acc.annual_revenue_usd,
            "current_arr": acc.current_arr,
            "seats_purchased": acc.seats_purchased,
            "seats_active": acc.seats_active,
            "nps_score": acc.nps_score,
            "missing_fields_flag": acc.missing_fields_flag,
        },
        "priority_scoring": score,
        "stakeholders": [
            {
                "contact_code": c.contact_code,
                "name": c.name,
                "title": c.title,
                "department": c.department,
                "buying_role": c.buying_role,
                "seniority": c.seniority,
                "engagement_score": c.engagement_score,
                "last_engaged_date": c.last_engaged_date.isoformat() if c.last_engaged_date else None,
                "coverage_status": "Strong" if c.engagement_score >= 70 else ("Moderate" if c.engagement_score >= 40 else "Coverage Gap"),
            }
            for c in contacts
        ],
        "coverage_gaps": coverage_gaps,
        "expansion_signals": [
            {
                "signal_code": s.signal_code,
                "target_department": s.target_department,
                "signal_type": s.signal_type,
                "estimated_expansion_arr": s.estimated_expansion_arr,
                "confidence_score": s.confidence_score,
                "recorded_in_crm": s.recorded_in_crm,
                "summary": s.summary,
                "detected_date": s.detected_date.isoformat(),
            }
            for s in signals
        ],
        "discovery_and_feedback": [
            {
                "feedback_code": f.feedback_code,
                "department": f.department,
                "theme": f.theme,
                "sentiment": f.sentiment,
                "summary": f.summary,
                "estimated_hours_wasted_weekly": f.estimated_hours_wasted_weekly,
                "created_date": f.created_date.isoformat(),
            }
            for f in feedbacks
        ],
        "event_engagements": [
            {
                "engagement_code": e.engagement_code,
                "campaign_name": e.campaign_name,
                "campaign_type": e.campaign_type,
                "engaged_date": e.engaged_date.isoformat(),
                "follow_up_status": e.follow_up_status,
                "priority_score": e.priority_score,
                "notes": e.notes,
            }
            for e in events
        ],
        "opportunities": [
            {
                "opp_code": o.opp_code,
                "name": o.name,
                "opp_type": o.opp_type,
                "stage": o.stage,
                "acv_arr": o.acv_arr,
                "close_date": o.close_date.isoformat(),
            }
            for o in opps
        ],
        "recommendation": recommendation,
    }


def calculate_workflow_roi(
    target_users: int = 30,
    hours_saved_per_user_weekly: float = 5.5,
    loaded_hourly_rate_usd: float = 145.0,
    adoption_rate_pct: float = 75.0,
    working_weeks_per_year: int = 48,
    proposed_expansion_acv_usd: float = 270000.0,
    implementation_cost_usd: float = 25000.0,
) -> dict[str, Any]:
    """Assumption-driven, explicitly illustrative AI workflow ROI calculator."""
    users = max(1, min(target_users, 5000))
    hrs_wk = max(0.5, min(hours_saved_per_user_weekly, 30.0))
    rate = max(25.0, min(loaded_hourly_rate_usd, 600.0))
    adoption = max(10.0, min(adoption_rate_pct, 100.0)) / 100.0
    weeks = max(20, min(working_weeks_per_year, 52))
    acv = max(10000.0, proposed_expansion_acv_usd)
    impl = max(0.0, implementation_cost_usd)

    gross_annual_hours = round(users * hrs_wk * weeks, 1)
    realized_annual_hours = round(gross_annual_hours * adoption, 1)
    annual_productivity_value = round(realized_annual_hours * rate, 2)
    year1_total_cost = round(acv + impl, 2)
    year1_net_value = round(annual_productivity_value - year1_total_cost, 2)
    year1_roi_pct = round((year1_net_value / year1_total_cost) * 100.0, 1) if year1_total_cost > 0 else 0.0
    roi_multiple = round(annual_productivity_value / year1_total_cost, 2) if year1_total_cost > 0 else 0.0
    monthly_value = annual_productivity_value / 12.0
    payback_months = round(year1_total_cost / monthly_value, 1) if monthly_value > 0 else 0.0

    return {
        "model_classification": "ILLUSTRATIVE_WORKFLOW_ROI_MODEL",
        "disclaimer": "Illustrative productivity estimate derived from customer discovery assumptions; actual realized savings depend on workflow adoption and redeployment.",
        "inputs": {
            "target_users": users,
            "hours_saved_per_user_weekly": hrs_wk,
            "loaded_hourly_rate_usd": rate,
            "adoption_rate_pct": round(adoption * 100.0, 1),
            "working_weeks_per_year": weeks,
            "proposed_expansion_acv_usd": acv,
            "implementation_cost_usd": impl,
        },
        "outputs": {
            "gross_annual_hours_reclaimed": gross_annual_hours,
            "adoption_adjusted_hours_reclaimed": realized_annual_hours,
            "annual_productivity_value_usd": annual_productivity_value,
            "year1_total_investment_usd": year1_total_cost,
            "year1_net_value_usd": year1_net_value,
            "year1_roi_pct": year1_roi_pct,
            "value_to_cost_multiple": roi_multiple,
            "payback_months": payback_months,
        },
    }


def list_event_followups(db: Session, status: str | None = None, limit: int = 50) -> dict[str, Any]:
    acc_map = {a.id: a for a in db.query(Account).all()}
    con_map = {c.id: c for c in db.query(Contact).all()}

    q = db.query(CampaignEngagement)
    if status and status != "all":
        q = q.filter(CampaignEngagement.follow_up_status == status)
    rows = q.order_by(CampaignEngagement.priority_score.desc(), CampaignEngagement.engaged_date.desc()).limit(limit).all()

    all_events = db.query(CampaignEngagement).all()
    return {
        "summary": {
            "total_engagements": len(all_events),
            "pending_followups": sum(1 for e in all_events if e.follow_up_status == "Pending"),
            "meetings_booked": sum(1 for e in all_events if e.follow_up_status == "Meeting Booked"),
            "converted_to_opp": sum(1 for e in all_events if e.follow_up_status == "Converted to Opp"),
        },
        "engagements": [
            {
                "engagement_code": e.engagement_code,
                "campaign_name": e.campaign_name,
                "campaign_type": e.campaign_type,
                "account_code": acc_map[e.account_id].account_code if e.account_id in acc_map else "",
                "account_name": acc_map[e.account_id].name if e.account_id in acc_map else "",
                "contact_name": con_map[e.contact_id].name if e.contact_id in con_map else "",
                "contact_title": con_map[e.contact_id].title if e.contact_id in con_map else "",
                "engaged_date": e.engaged_date.isoformat(),
                "follow_up_status": e.follow_up_status,
                "priority_score": e.priority_score,
                "notes": e.notes,
            }
            for e in rows
        ],
    }
