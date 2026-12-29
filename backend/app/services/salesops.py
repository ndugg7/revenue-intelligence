"""Module C: Commercial Sales Operations — Roster, Territory Capacity, Lead Routing, Headcount & Simulator."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.data_gen import RAMP_CURVE
from app.models import Account, AuditLog, HiringPlan, Lead, Opportunity, QuarterlyForecast, Territory, User


def get_sales_roster(db: Session, segment: str | None = None) -> dict[str, Any]:
    ter_map = {t.id: t for t in db.query(Territory).all()}
    u_q = db.query(User).filter(User.role.in_(["AE", "Manager"]))
    if segment and segment != "all":
        u_q = u_q.filter(User.segment == segment)
    users = u_q.order_by(User.segment, User.territory_id, User.role).all()

    # Pre-aggregate active accounts, open pipeline, and 2026-Q4 won ARR per owner
    acct_counts = dict(
        db.query(Account.owner_id, func.count(Account.id))
        .filter(Account.status != "Churned")
        .group_by(Account.owner_id)
        .all()
    )
    open_pipe = dict(
        db.query(Opportunity.owner_id, func.sum(Opportunity.acv_arr))
        .filter(Opportunity.stage.notin_(["Closed Won", "Closed Lost"]))
        .group_by(Opportunity.owner_id)
        .all()
    )
    q4_won = dict(
        db.query(Opportunity.owner_id, func.sum(Opportunity.acv_arr))
        .filter(Opportunity.stage == "Closed Won", Opportunity.close_quarter == "2026-Q4")
        .group_by(Opportunity.owner_id)
        .all()
    )

    roster = []
    for u in users:
        ter = ter_map.get(u.territory_id)
        won = float(q4_won.get(u.id, 0.0) or 0.0)
        eff_q_quota = u.quarterly_quota * u.ramp_factor if u.quarterly_quota else 0.0
        att = round(won / eff_q_quota * 100.0, 1) if eff_q_quota > 0 else None
        roster.append(
            {
                "id": u.id,
                "employee_code": u.employee_code,
                "name": u.name,
                "role": u.role,
                "segment": u.segment,
                "territory": ter.name if ter else "Cross-Territory",
                "territory_code": ter.code if ter else None,
                "manager_name": u.manager_name,
                "hire_date": u.hire_date.isoformat(),
                "ramp_month": u.ramp_month,
                "ramp_factor": u.ramp_factor,
                "status": u.status,
                "quarterly_quota": u.quarterly_quota,
                "ramped_quarterly_quota": round(eff_q_quota, 2),
                "active_accounts": int(acct_counts.get(u.id, 0)),
                "open_pipeline_arr": round(float(open_pipe.get(u.id, 0.0) or 0.0), 2),
                "q4_closed_won_arr": round(won, 2),
                "q4_attainment_pct": att,
            }
        )

    ae_rows = [r for r in roster if r["role"] == "AE"]
    return {
        "summary": {
            "total_sales_headcount": len(roster),
            "active_aes": len(ae_rows),
            "ramping_aes": sum(1 for r in ae_rows if r["ramp_factor"] < 1.0),
            "effective_ramped_aes": round(sum(r["ramp_factor"] for r in ae_rows), 2),
        },
        "ramp_curve": [{"month": m, "productivity_pct": int(v * 100)} for m, v in RAMP_CURVE.items()],
        "roster": roster,
    }


def get_territory_capacity(db: Session, segment: str | None = None) -> dict[str, Any]:
    t_q = db.query(Territory)
    if segment and segment != "all":
        t_q = t_q.filter(Territory.segment == segment)
    territories = t_q.order_by(Territory.id).all()

    rows = []
    for t in territories:
        aes = db.query(User).filter(User.territory_id == t.id, User.role == "AE").all()
        headcount = len(aes)
        eff_reps = sum(u.ramp_factor for u in aes)
        active_accts = (
            db.query(Account)
            .filter(Account.territory_id == t.id, Account.status != "Churned", Account.duplicate_of_id.is_(None))
            .count()
        )
        open_pipe = (
            db.query(func.sum(Opportunity.acv_arr))
            .filter(Opportunity.territory_id == t.id, Opportunity.stage.notin_(["Closed Won", "Closed Lost"]))
            .scalar()
            or 0.0
        )
        # Trailing 2 quarters win rate
        closed_2q = (
            db.query(Opportunity)
            .filter(
                Opportunity.territory_id == t.id,
                Opportunity.stage.in_(["Closed Won", "Closed Lost"]),
                Opportunity.close_quarter.in_(["2026-Q3", "2026-Q4"]),
            )
            .all()
        )
        won_2q = sum(1 for o in closed_2q if o.stage == "Closed Won")
        wr_2q = round(won_2q / len(closed_2q) * 100.0, 1) if closed_2q else 0.0

        # Leads SLA breach rate
        ter_leads = db.query(Lead).filter(Lead.expected_territory_id == t.id).all()
        sla_breach_pct = (
            round(sum(1 for l in ter_leads if l.sla_breached) / len(ter_leads) * 100.0, 1)
            if ter_leads
            else 0.0
        )
        misrouted_cnt = sum(1 for l in ter_leads if l.is_misrouted)

        # Q4 Actual vs Quota
        q4 = (
            db.query(QuarterlyForecast)
            .filter(QuarterlyForecast.territory_id == t.id, QuarterlyForecast.quarter == "2026-Q4")
            .first()
        )
        open_reqs = (
            db.query(HiringPlan)
            .filter(HiringPlan.territory_id == t.id, HiringPlan.status.in_(["Open", "Offer Extended"]))
            .count()
        )

        accts_per_eff_rep = round(active_accts / eff_reps, 1) if eff_reps > 0 else 0.0
        pipe_per_eff_rep = round(open_pipe / eff_reps, 2) if eff_reps > 0 else 0.0
        capacity_util_pct = round(accts_per_eff_rep / t.target_accounts_per_rep * 100.0, 1) if t.target_accounts_per_rep else 0.0

        if capacity_util_pct > 125.0:
            status = "Overloaded"
        elif capacity_util_pct < 80.0:
            status = "Slack Capacity"
        else:
            status = "Balanced"

        rows.append(
            {
                "territory_id": t.id,
                "code": t.code,
                "name": t.name,
                "segment": t.segment,
                "region": t.region,
                "manager_name": t.manager_name,
                "headcount": headcount,
                "effective_ramped_reps": round(eff_reps, 2),
                "active_accounts": active_accts,
                "target_accounts_per_rep": t.target_accounts_per_rep,
                "accounts_per_eff_rep": accts_per_eff_rep,
                "capacity_utilization_pct": capacity_util_pct,
                "open_pipeline_arr": round(open_pipe, 2),
                "pipeline_per_eff_rep": pipe_per_eff_rep,
                "target_pipeline_per_rep": t.target_pipeline_per_rep,
                "trailing_2q_win_rate_pct": wr_2q,
                "lead_sla_breach_pct": sla_breach_pct,
                "misrouted_leads": misrouted_cnt,
                "open_hiring_reqs": open_reqs,
                "q4_actual_arr": q4.actual_bookings_arr if q4 else 0.0,
                "q4_quota_arr": q4.quota_arr if q4 else t.quarterly_quota,
                "status": status,
            }
        )

    rows.sort(key=lambda x: x["capacity_utilization_pct"], reverse=True)
    return {
        "policy_thresholds": {
            "overloaded_above_pct": 125.0,
            "slack_below_pct": 80.0,
            "policy_ref": "POL-TER-001",
        },
        "territories": rows,
    }


def get_lead_routing_status(db: Session, territory_id: int | None = None, only_exceptions: bool = False) -> dict[str, Any]:
    ter_map = {t.id: t.name for t in db.query(Territory).all()}
    user_map = {u.id: u.name for u in db.query(User).all()}

    q = db.query(Lead)
    if territory_id:
        q = q.filter(Lead.expected_territory_id == territory_id)
    all_leads = q.all()

    misrouted = [l for l in all_leads if l.is_misrouted]
    unassigned = [l for l in all_leads if l.assigned_owner_id is None]
    breached = [l for l in all_leads if l.sla_breached]

    display_leads = misrouted if only_exceptions else sorted(all_leads, key=lambda l: (not l.is_misrouted, not l.sla_breached, l.id))

    rules = [
        {"rule_id": "RULE-MATCH-01", "priority": 1, "logic": "Existing Account Domain Match -> Route to Account Owner", "sla": "4h Com / 8h Ent"},
        {"rule_id": "RULE-GEO-ENT", "priority": 2, "logic": "Employees >= 1,500 -> Enterprise Territory by Region (Round-Robin)", "sla": "8.0 hours"},
        {"rule_id": "RULE-GEO-MM", "priority": 3, "logic": "Employees 350–1,499 -> Mid-Market Territory by Region (Round-Robin)", "sla": "8.0 hours"},
        {"rule_id": "RULE-GEO-COM", "priority": 4, "logic": "Employees < 350 -> Commercial Territory by Region (Capacity-Weighted)", "sla": "4.0 hours"},
        {"rule_id": "FALLBACK-CAP", "priority": 5, "logic": "If Territory Util > 130% -> Escalate to SalesOps Overflow Queue", "sla": "4.0 hours"},
    ]

    return {
        "summary": {
            "total_leads": len(all_leads),
            "misrouted_leads": len(misrouted),
            "unassigned_leads": len(unassigned),
            "sla_breached_leads": len(breached),
            "routing_accuracy_pct": round((1.0 - len(misrouted) / len(all_leads)) * 100.0, 1) if all_leads else 100.0,
            "avg_response_hours": round(sum(l.first_response_hours for l in all_leads) / len(all_leads), 1) if all_leads else 0.0,
        },
        "routing_rules": rules,
        "leads": [
            {
                "id": l.id,
                "lead_code": l.lead_code,
                "company_name": l.company_name,
                "contact_name": l.contact_name,
                "source": l.source,
                "segment": l.segment,
                "region": l.region,
                "expected_territory": ter_map.get(l.expected_territory_id, ""),
                "assigned_territory": ter_map.get(l.assigned_territory_id, "Unassigned") if l.assigned_territory_id else "Unassigned",
                "assigned_owner": user_map.get(l.assigned_owner_id, "Unassigned") if l.assigned_owner_id else "Unassigned",
                "routing_rule_applied": l.routing_rule_applied,
                "is_misrouted": l.is_misrouted,
                "routing_issue_reason": l.routing_issue_reason,
                "first_response_hours": l.first_response_hours,
                "sla_target_hours": l.sla_target_hours,
                "sla_breached": l.sla_breached,
                "status": l.status,
            }
            for l in display_leads[:60]
        ],
    }


def fix_lead_routing(db: Session, lead_id: int, actor: str, reason: str) -> dict[str, Any]:
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise ValueError(f"Lead {lead_id} not found.")
    if not lead.is_misrouted:
        raise ValueError(f"Lead {lead.lead_code} is already routed correctly.")

    target_ae = (
        db.query(User)
        .filter(User.territory_id == lead.expected_territory_id, User.role == "AE")
        .order_by(User.ramp_factor.desc(), User.id.asc())
        .first()
    )
    if not target_ae:
        raise ValueError("No active AE found in expected territory.")

    before = {
        "assigned_territory_id": lead.assigned_territory_id,
        "assigned_owner_id": lead.assigned_owner_id,
        "is_misrouted": lead.is_misrouted,
    }
    lead.assigned_territory_id = lead.expected_territory_id
    lead.assigned_owner_id = target_ae.id
    lead.is_misrouted = False
    lead.routing_issue_reason = None
    lead.routing_rule_applied = f"CORRECTED-BY-SALESOPS"

    after = {
        "assigned_territory_id": lead.assigned_territory_id,
        "assigned_owner_id": lead.assigned_owner_id,
        "is_misrouted": lead.is_misrouted,
    }
    db.add(
        AuditLog(
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
            actor=actor or "SalesOps Analyst",
            module="SalesOps",
            entity_type="Lead",
            entity_id=lead.lead_code,
            action="RE_ROUTE_LEAD",
            before_json=json.dumps(before),
            after_json=json.dumps(after),
            reason=reason or "Corrected misrouted lead to expected territory AE.",
        )
    )
    db.commit()
    return {"status": "re_routed", "lead_code": lead.lead_code, "assigned_owner": target_ae.name}


def get_headcount_plan(db: Session) -> dict[str, Any]:
    ter_map = {t.id: t for t in db.query(Territory).all()}
    plans = db.query(HiringPlan).order_by(HiringPlan.target_start_date).all()
    items = []
    for p in plans:
        t = ter_map[p.territory_id]
        items.append(
            {
                "id": p.id,
                "req_code": p.req_code,
                "territory": t.name,
                "territory_code": t.code,
                "segment": t.segment,
                "role_title": p.role_title,
                "req_type": p.req_type,
                "status": p.status,
                "target_start_date": p.target_start_date.isoformat(),
                "ramp_months": p.ramp_months,
                "target_quarterly_quota": p.target_quarterly_quota,
            }
        )
    return {
        "summary": {
            "total_reqs": len(items),
            "open_or_offer": sum(1 for i in items if i["status"] in ("Open", "Offer Extended")),
            "filled": sum(1 for i in items if i["status"] == "Filled"),
            "planned_incremental_quarterly_quota": round(
                sum(i["target_quarterly_quota"] for i in items if i["status"] in ("Open", "Offer Extended")), 2
            ),
        },
        "ramp_curve": [{"month": m, "productivity_pct": int(v * 100)} for m, v in RAMP_CURVE.items()],
        "hiring_plans": items,
    }


def simulate_territory_redistribution(
    db: Session,
    source_territory_code: str = "TER-COM-CEN",
    target_territory_code: str = "TER-COM-S",
    accounts_to_transfer: int = 45,
    additional_hires: int = 2,
    ramp_months: int = 6,
    quarters_ahead: int = 1,
) -> dict[str, Any]:
    """Deterministic what-if capacity & territory redistribution simulator with transparent assumptions."""
    cap = get_territory_capacity(db)
    by_code = {t["code"]: t for t in cap["territories"]}
    if source_territory_code not in by_code:
        raise ValueError(f"Unknown source territory: {source_territory_code}")
    if target_territory_code not in by_code:
        raise ValueError(f"Unknown target territory: {target_territory_code}")
    if source_territory_code == target_territory_code:
        raise ValueError("Source and target territories must be different.")

    src = by_code[source_territory_code]
    tgt = by_code[target_territory_code]

    transfer_n = max(0, min(accounts_to_transfer, src["active_accounts"] - 10))
    add_hires = max(0, min(additional_hires, 6))
    ramp_m = max(3, min(ramp_months, 9))
    q_ahead = max(1, min(quarters_ahead, 4))

    # Calculate effective productivity contribution of each new hire in the chosen quarter horizon
    # Average ramp factor across months in quarter q_ahead:
    # Q1 = months 1-3, Q2 = months 4-6, Q3 = months 7-9, Q4 = months 10-12
    def _month_prod(m: int, total_ramp: int) -> float:
        if m >= total_ramp:
            return 1.0
        if m <= 1:
            return 0.0
        return round((m - 1) / (total_ramp - 1), 3)

    q_months = [(q_ahead - 1) * 3 + 1, (q_ahead - 1) * 3 + 2, (q_ahead - 1) * 3 + 3]
    hire_eff_per_rep_horizon = round(sum(_month_prod(m, ramp_m) for m in q_months) / 3.0, 3)
    # Also compute existing ramping reps advancing by q_ahead * 3 months
    src_aes = db.query(User).filter(User.territory_id == src["territory_id"], User.role == "AE").all()
    existing_eff_horizon = round(
        sum(_month_prod(u.ramp_month + (q_ahead - 1) * 3, 6) for u in src_aes), 2
    )

    src_new_accts = src["active_accounts"] - transfer_n
    tgt_new_accts = tgt["active_accounts"] + transfer_n

    src_eff_q_horizon = round(existing_eff_horizon + add_hires * hire_eff_per_rep_horizon, 2)
    src_eff_steady = round(len(src_aes) + add_hires, 2)

    src_orig_accts_per_rep = src["accounts_per_eff_rep"]
    src_rev_accts_per_rep_horizon = round(src_new_accts / src_eff_q_horizon, 1) if src_eff_q_horizon > 0 else 0.0
    src_rev_accts_per_rep_steady = round(src_new_accts / src_eff_steady, 1) if src_eff_steady > 0 else 0.0

    src_orig_util = src["capacity_utilization_pct"]
    src_rev_util_horizon = round(src_rev_accts_per_rep_horizon / src["target_accounts_per_rep"] * 100.0, 1)
    src_rev_util_steady = round(src_rev_accts_per_rep_steady / src["target_accounts_per_rep"] * 100.0, 1)

    tgt_rev_accts_per_rep = round(tgt_new_accts / tgt["effective_ramped_reps"], 1) if tgt["effective_ramped_reps"] > 0 else 0.0
    tgt_rev_util = round(tgt_rev_accts_per_rep / tgt["target_accounts_per_rep"] * 100.0, 1)

    # Empirical win-rate & pipeline conversion elasticity grounded in the database:
    # Compare source win rate vs balanced peer target win rate
    balanced_wr = max(src["trailing_2q_win_rate_pct"], tgt["trailing_2q_win_rate_pct"])
    wr_gap = max(0.0, balanced_wr - src["trailing_2q_win_rate_pct"])  # percentage points

    # Capacity relief ratio (how far overload above 100% is closed in horizon vs steady state)
    orig_overload = max(0.0, src_orig_util - 100.0)
    rev_overload_h = max(0.0, src_rev_util_horizon - 100.0)
    relief_fraction_h = ((orig_overload - rev_overload_h) / orig_overload) if orig_overload > 0 else 0.0
    relief_fraction_h = max(0.0, min(1.0, relief_fraction_h))

    # Expected quarterly bookings lift:
    # (1) Win-rate recovery on source open pipeline (conservative 65% realization of empirical gap × relief_fraction)
    # (2) Transferred accounts covered by target territory with slack capacity
    # (3) Incremental quota capacity from newly ramped hires at 85% expected attainment
    per_hire_q_quota = round(src["q4_quota_arr"] / max(1, src["headcount"]), 2)
    win_rate_lift_arr = round(src["open_pipeline_arr"] * (wr_gap / 100.0) * 0.65 * relief_fraction_h * 0.45, 2)
    incremental_hire_bookings_horizon = round(add_hires * hire_eff_per_rep_horizon * per_hire_q_quota * 0.85, 2)
    incremental_hire_bookings_steady = round(add_hires * 1.0 * per_hire_q_quota * 0.85, 2)

    orig_combined_q_bookings = round(src["q4_actual_arr"] + tgt["q4_actual_arr"], 2)
    rev_combined_q_bookings_horizon = round(orig_combined_q_bookings + win_rate_lift_arr + incremental_hire_bookings_horizon, 2)
    rev_combined_q_bookings_steady = round(orig_combined_q_bookings + win_rate_lift_arr + incremental_hire_bookings_steady, 2)

    remaining_constraints = []
    if src_rev_util_horizon > 125.0:
        remaining_constraints.append(
            f"In Quarter +{q_ahead}, {src['name']} remains above the 125% overload cap ({src_rev_util_horizon}%) due to {ramp_m}-month new-hire ramp lag; increase immediate account transfer to achieve Q+{q_ahead} balance."
        )
    if tgt_rev_util > 115.0:
        remaining_constraints.append(
            f"Transferring {transfer_n} accounts pushes {tgt['name']} to {tgt_rev_util}% utilization (approaching 125% overload ceiling)."
        )
    if add_hires > 0 and q_ahead == 1:
        remaining_constraints.append(
            f"New hires contribute only {int(hire_eff_per_rep_horizon * 100)}% effective capacity during Q+1 under a {ramp_m}-month ramp curve; full quota capacity ({src_eff_steady} effective reps) materializes at steady state."
        )
    if not remaining_constraints:
        remaining_constraints.append(
            f"Both {src['name']} ({src_rev_util_horizon}%) and {tgt['name']} ({tgt_rev_util}%) operate within the 80%–125% policy guardrail."
        )

    return {
        "scenario_type": "WHAT_IF_SIMULATION",
        "inputs": {
            "source_territory_code": source_territory_code,
            "target_territory_code": target_territory_code,
            "accounts_to_transfer": transfer_n,
            "additional_hires": add_hires,
            "ramp_months": ramp_m,
            "quarters_ahead": q_ahead,
        },
        "source_territory": {
            "name": src["name"],
            "original": {
                "active_accounts": src["active_accounts"],
                "effective_reps": src["effective_ramped_reps"],
                "accounts_per_eff_rep": src_orig_accts_per_rep,
                "capacity_utilization_pct": src_orig_util,
                "status": src["status"],
            },
            "revised_horizon": {
                "quarter_label": f"Q+{q_ahead}",
                "active_accounts": src_new_accts,
                "effective_reps": src_eff_q_horizon,
                "accounts_per_eff_rep": src_rev_accts_per_rep_horizon,
                "capacity_utilization_pct": src_rev_util_horizon,
                "status": "Overloaded" if src_rev_util_horizon > 125 else ("Slack Capacity" if src_rev_util_horizon < 80 else "Balanced"),
            },
            "revised_steady_state": {
                "active_accounts": src_new_accts,
                "effective_reps": src_eff_steady,
                "accounts_per_eff_rep": src_rev_accts_per_rep_steady,
                "capacity_utilization_pct": src_rev_util_steady,
                "status": "Overloaded" if src_rev_util_steady > 125 else ("Slack Capacity" if src_rev_util_steady < 80 else "Balanced"),
            },
        },
        "target_territory": {
            "name": tgt["name"],
            "original": {
                "active_accounts": tgt["active_accounts"],
                "effective_reps": tgt["effective_ramped_reps"],
                "accounts_per_eff_rep": tgt["accounts_per_eff_rep"],
                "capacity_utilization_pct": tgt["capacity_utilization_pct"],
                "status": tgt["status"],
            },
            "revised": {
                "active_accounts": tgt_new_accts,
                "effective_reps": tgt["effective_ramped_reps"],
                "accounts_per_eff_rep": tgt_rev_accts_per_rep,
                "capacity_utilization_pct": tgt_rev_util,
                "status": "Overloaded" if tgt_rev_util > 125 else ("Slack Capacity" if tgt_rev_util < 80 else "Balanced"),
            },
        },
        "revenue_implications": {
            "original_combined_quarterly_bookings_arr": orig_combined_q_bookings,
            "projected_win_rate_recovery_arr": win_rate_lift_arr,
            "projected_hire_bookings_horizon_arr": incremental_hire_bookings_horizon,
            "projected_hire_bookings_steady_arr": incremental_hire_bookings_steady,
            "revised_combined_quarterly_bookings_horizon_arr": rev_combined_q_bookings_horizon,
            "revised_combined_quarterly_bookings_steady_arr": rev_combined_q_bookings_steady,
            "net_quarterly_lift_horizon_arr": round(rev_combined_q_bookings_horizon - orig_combined_q_bookings, 2),
            "net_quarterly_lift_steady_arr": round(rev_combined_q_bookings_steady - orig_combined_q_bookings, 2),
        },
        "assumptions": [
            f"Policy account target per fully ramped rep: {src['target_accounts_per_rep']} accounts ({src['segment']}, POL-TER-001).",
            f"Linear ramp schedule over {ramp_m} months yields {int(hire_eff_per_rep_horizon * 100)}% average effective rep capacity in Q+{q_ahead} and 100% at steady state.",
            f"Empirical win-rate gap between {src['name']} ({src['trailing_2q_win_rate_pct']}%) and {tgt['name']} ({tgt['trailing_2q_win_rate_pct']}%) is {wr_gap:.1f} pp; model applies a conservative 65% realization factor scaled by overload relief.",
            f"Incremental hires modeled at ${per_hire_q_quota:,.0f} quarterly quota and 85% conservative steady-state attainment.",
            "This is a deterministic what-if capacity simulation, distinct from holdout-validated historical revenue forecasts.",
        ],
        "remaining_constraints": remaining_constraints,
    }
