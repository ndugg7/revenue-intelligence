"""Module B: Revenue Operations — CRM Data Quality, Request Queue, Controlled Corrections, Audit Log."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.data_gen import AS_OF_DATE
from app.models import Account, AuditLog, OperationalRequest, Opportunity, Territory, User


def get_data_quality_summary(db: Session, territory_id: int | None = None) -> dict[str, Any]:
    ter_map = {t.id: t.name for t in db.query(Territory).all()}
    user_map = {u.id: u.name for u in db.query(User).all()}

    acc_q = db.query(Account)
    opp_q = db.query(Opportunity).filter(Opportunity.stage.notin_(["Closed Won", "Closed Lost"]))
    if territory_id:
        acc_q = acc_q.filter(Account.territory_id == territory_id)
        opp_q = opp_q.filter(Opportunity.territory_id == territory_id)

    # 1. Duplicate accounts
    dup_accounts = acc_q.filter(Account.duplicate_of_id.isnot(None)).all()
    dup_ids = [a.duplicate_of_id for a in dup_accounts if a.duplicate_of_id]
    parent_map = {
        a.id: a for a in db.query(Account).filter(Account.id.in_(dup_ids)).all()
    } if dup_ids else {}

    # 2. Ownership conflicts
    conflict_accounts = acc_q.filter(Account.secondary_owner_id.isnot(None)).all()

    # 3. Missing required fields
    missing_accounts = acc_q.filter(Account.missing_fields_flag == True).all()  # noqa: E712

    # 4. Open opportunity hygiene issues (Past-due close date, stalled >45d, missing next step, missing EB in Proposal/Neg)
    open_opps = opp_q.all()
    acc_name_map = {a.id: (a.account_code, a.name) for a in db.query(Account.id, Account.account_code, Account.name).all()}

    opp_issues = []
    past_due_count = 0
    stalled_count = 0
    missing_eb_count = 0
    missing_next_step_count = 0
    at_risk_pipeline = 0.0

    for o in open_opps:
        flags = []
        if o.close_date < AS_OF_DATE:
            flags.append("Past-Due Close Date")
            past_due_count += 1
        if o.is_stalled or o.days_in_current_stage > 45:
            flags.append(f"Stalled ({o.days_in_current_stage}d in {o.stage})")
            stalled_count += 1
        if not o.next_step:
            flags.append("Missing Next Step")
            missing_next_step_count += 1
        if o.stage in ("Proposal", "Negotiation") and not o.has_economic_buyer:
            flags.append("No Economic Buyer Verified")
            missing_eb_count += 1

        if flags:
            at_risk_pipeline += o.acv_arr
            acode, aname = acc_name_map.get(o.account_id, ("", "Unknown"))
            opp_issues.append(
                {
                    "id": o.id,
                    "opp_code": o.opp_code,
                    "name": o.name,
                    "account_code": acode,
                    "account_name": aname,
                    "territory": ter_map.get(o.territory_id, ""),
                    "owner": user_map.get(o.owner_id, ""),
                    "stage": o.stage,
                    "forecast_category": o.forecast_category,
                    "acv_arr": o.acv_arr,
                    "close_date": o.close_date.isoformat(),
                    "days_in_current_stage": o.days_in_current_stage,
                    "flags": flags,
                    "suggested_action": (
                        "Update close date, document dated next step, and downgrade from Commit until EB verified"
                        if "Past-Due Close Date" in flags
                        else "Conduct stage-aging review with rep and validate Mutual Action Plan"
                    ),
                }
            )

    opp_issues.sort(key=lambda x: (len(x["flags"]), x["acv_arr"]), reverse=True)

    return {
        "summary": {
            "duplicate_accounts": len(dup_accounts),
            "ownership_conflicts": len(conflict_accounts),
            "missing_field_accounts": len(missing_accounts),
            "past_due_opportunities": past_due_count,
            "stalled_opportunities": stalled_count,
            "missing_eb_opportunities": missing_eb_count,
            "missing_next_step_opportunities": missing_next_step_count,
            "hygiene_at_risk_pipeline_arr": round(at_risk_pipeline, 2),
        },
        "duplicates": [
            {
                "id": a.id,
                "account_code": a.account_code,
                "name": a.name,
                "domain": a.domain,
                "territory": ter_map.get(a.territory_id, ""),
                "owner": user_map.get(a.owner_id, ""),
                "duplicate_of_code": parent_map[a.duplicate_of_id].account_code if a.duplicate_of_id in parent_map else None,
                "duplicate_of_name": parent_map[a.duplicate_of_id].name if a.duplicate_of_id in parent_map else None,
            }
            for a in dup_accounts[:40]
        ],
        "ownership_conflicts": [
            {
                "id": a.id,
                "account_code": a.account_code,
                "name": a.name,
                "territory": ter_map.get(a.territory_id, ""),
                "primary_owner": user_map.get(a.owner_id, ""),
                "conflicting_owner": user_map.get(a.secondary_owner_id, ""),
                "current_arr": a.current_arr,
                "status": a.status,
            }
            for a in conflict_accounts[:40]
        ],
        "missing_fields": [
            {
                "id": a.id,
                "account_code": a.account_code,
                "name": a.name,
                "territory": ter_map.get(a.territory_id, ""),
                "owner": user_map.get(a.owner_id, ""),
                "detail": a.missing_fields_detail,
                "status": a.status,
            }
            for a in missing_accounts[:40]
        ],
        "opportunity_hygiene": opp_issues[:50],
    }


def get_operational_queue(
    db: Session,
    queue_type: str | None = None,
    status: str | None = None,
    severity: str | None = None,
    limit: int = 80,
) -> dict[str, Any]:
    q = db.query(OperationalRequest)
    if queue_type and queue_type != "all":
        q = q.filter(OperationalRequest.queue_type == queue_type)
    if status and status != "all":
        q = q.filter(OperationalRequest.status == status)
    if severity and severity != "all":
        q = q.filter(OperationalRequest.severity == severity)

    all_matching = q.order_by(OperationalRequest.status.asc(), OperationalRequest.id.asc()).all()

    # Metrics across filtered set
    open_cnt = sum(1 for r in all_matching if r.status in ("Open", "In Progress", "Escalated"))
    breach_cnt = sum(1 for r in all_matching if r.sla_breached)
    open_breach_cnt = sum(1 for r in all_matching if r.sla_breached and r.status != "Resolved")

    rc_counts: dict[str, int] = {}
    for r in all_matching:
        rc_counts[r.root_cause] = rc_counts.get(r.root_cause, 0) + 1

    # Prioritize Open / P1 first for display
    sev_rank = {"P1-Critical": 0, "P2-High": 1, "P3-Medium": 2, "P4-Low": 3}
    st_rank = {"Open": 0, "Escalated": 1, "In Progress": 2, "Resolved": 3}
    sorted_items = sorted(all_matching, key=lambda r: (st_rank.get(r.status, 9), sev_rank.get(r.severity, 9), r.id))

    return {
        "summary": {
            "total": len(all_matching),
            "active_open": open_cnt,
            "sla_breached_total": breach_cnt,
            "active_sla_breaches": open_breach_cnt,
            "sla_compliance_pct": round((1.0 - breach_cnt / len(all_matching)) * 100.0, 1) if all_matching else 100.0,
        },
        "root_cause_breakdown": [
            {"root_cause": k, "count": v} for k, v in sorted(rc_counts.items(), key=lambda x: -x[1])
        ],
        "tickets": [
            {
                "id": r.id,
                "ticket_code": r.ticket_code,
                "queue_type": r.queue_type,
                "category": r.category,
                "root_cause": r.root_cause,
                "severity": r.severity,
                "status": r.status,
                "account_id": r.account_id,
                "opportunity_id": r.opportunity_id,
                "requester_name": r.requester_name,
                "assignee_name": r.assignee_name,
                "sla_hours": r.sla_hours,
                "elapsed_hours": r.elapsed_hours,
                "sla_breached": r.sla_breached,
                "summary": r.summary,
                "suggested_resolution": r.suggested_resolution,
                "resolution_notes": r.resolution_notes,
                "created_at": r.created_at.isoformat(),
                "resolved_at": r.resolved_at.isoformat() if r.resolved_at else None,
            }
            for r in sorted_items[:limit]
        ],
    }


def apply_account_correction(
    db: Session,
    account_id: int,
    action: str,
    actor: str,
    reason: str,
) -> dict[str, Any]:
    """Controlled CRM correction on an Account with full before/after audit log."""
    acc = db.query(Account).filter(Account.id == account_id).first()
    if not acc:
        raise ValueError(f"Account {account_id} not found.")

    before = {
        "account_code": acc.account_code,
        "status": acc.status,
        "owner_id": acc.owner_id,
        "secondary_owner_id": acc.secondary_owner_id,
        "duplicate_of_id": acc.duplicate_of_id,
        "missing_fields_flag": acc.missing_fields_flag,
        "missing_fields_detail": acc.missing_fields_detail,
    }

    if action == "resolve_ownership_conflict":
        if acc.secondary_owner_id is None:
            raise ValueError("Account does not have an active ownership conflict.")
        acc.secondary_owner_id = None
    elif action == "merge_duplicate":
        if acc.duplicate_of_id is None:
            raise ValueError("Account is not flagged as a duplicate.")
        acc.status = "Churned"
        acc.duplicate_of_id = None
    elif action == "populate_missing_fields":
        if not acc.missing_fields_flag:
            raise ValueError("Account does not have missing CRM fields flagged.")
        acc.missing_fields_flag = False
        acc.missing_fields_detail = None
    else:
        raise ValueError(f"Unsupported controlled correction action: {action}")

    after = {
        "account_code": acc.account_code,
        "status": acc.status,
        "owner_id": acc.owner_id,
        "secondary_owner_id": acc.secondary_owner_id,
        "duplicate_of_id": acc.duplicate_of_id,
        "missing_fields_flag": acc.missing_fields_flag,
        "missing_fields_detail": acc.missing_fields_detail,
    }

    audit = AuditLog(
        timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
        actor=actor or "RevOps Analyst",
        module="RevOps",
        entity_type="Account",
        entity_id=acc.account_code,
        action=action.upper(),
        before_json=json.dumps(before),
        after_json=json.dumps(after),
        reason=reason or f"Controlled CRM remediation ({action}).",
    )
    db.add(audit)
    db.commit()
    return {"status": "updated", "account_code": acc.account_code, "action": action, "before": before, "after": after}


def apply_opportunity_correction(
    db: Session,
    opportunity_id: int,
    new_close_date: str | None,
    next_step: str | None,
    has_economic_buyer: bool | None,
    forecast_category: str | None,
    actor: str,
    reason: str,
) -> dict[str, Any]:
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise ValueError(f"Opportunity {opportunity_id} not found.")

    before = {
        "opp_code": opp.opp_code,
        "close_date": opp.close_date.isoformat(),
        "next_step": opp.next_step,
        "has_economic_buyer": opp.has_economic_buyer,
        "forecast_category": opp.forecast_category,
        "is_stalled": opp.is_stalled,
    }

    if new_close_date:
        parsed = date.fromisoformat(new_close_date)
        opp.close_date = parsed
        q = (parsed.month - 1) // 3 + 1
        opp.close_quarter = f"{parsed.year}-Q{q}"
    if next_step is not None and next_step.strip():
        opp.next_step = next_step.strip()
        opp.is_stalled = False
        opp.days_in_current_stage = min(opp.days_in_current_stage, 14)
    if has_economic_buyer is not None:
        opp.has_economic_buyer = has_economic_buyer
    if forecast_category in ("Commit", "Best Case", "Pipeline", "Omitted"):
        opp.forecast_category = forecast_category

    after = {
        "opp_code": opp.opp_code,
        "close_date": opp.close_date.isoformat(),
        "next_step": opp.next_step,
        "has_economic_buyer": opp.has_economic_buyer,
        "forecast_category": opp.forecast_category,
        "is_stalled": opp.is_stalled,
    }

    db.add(
        AuditLog(
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
            actor=actor or "RevOps Analyst",
            module="RevOps",
            entity_type="Opportunity",
            entity_id=opp.opp_code,
            action="SCRUB_OPPORTUNITY_HYGIENE",
            before_json=json.dumps(before),
            after_json=json.dumps(after),
            reason=reason or "Controlled CRM opportunity hygiene update.",
        )
    )
    db.commit()
    return {"status": "updated", "opp_code": opp.opp_code, "before": before, "after": after}


def update_operational_ticket(
    db: Session,
    ticket_code: str,
    new_status: str,
    resolution_notes: str,
    actor: str,
) -> dict[str, Any]:
    if new_status not in ("Open", "In Progress", "Escalated", "Resolved"):
        raise ValueError("Invalid ticket status.")
    ticket = db.query(OperationalRequest).filter(OperationalRequest.ticket_code == ticket_code).first()
    if not ticket:
        raise ValueError(f"Ticket {ticket_code} not found.")

    before = {"status": ticket.status, "resolution_notes": ticket.resolution_notes}
    ticket.status = new_status
    ticket.resolution_notes = resolution_notes
    if new_status == "Resolved":
        ticket.resolved_at = datetime.now(timezone.utc).replace(tzinfo=None)

    after = {"status": ticket.status, "resolution_notes": ticket.resolution_notes}
    db.add(
        AuditLog(
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
            actor=actor or "RevOps Analyst",
            module=ticket.queue_type,
            entity_type="OperationalRequest",
            entity_id=ticket.ticket_code,
            action=f"TICKET_STATUS_{new_status.upper().replace(' ', '_')}",
            before_json=json.dumps(before),
            after_json=json.dumps(after),
            reason=resolution_notes or f"Updated ticket {ticket.ticket_code} to {new_status}.",
        )
    )
    db.commit()
    return {"status": "updated", "ticket_code": ticket.ticket_code, "new_status": new_status, "resolution_notes": resolution_notes}


def get_audit_logs(db: Session, module: str | None = None, limit: int = 60) -> list[dict[str, Any]]:
    q = db.query(AuditLog)
    if module and module != "all":
        q = q.filter(AuditLog.module == module)
    rows = q.order_by(AuditLog.id.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "timestamp": r.timestamp.isoformat(),
            "actor": r.actor,
            "module": r.module,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "action": r.action,
            "before": json.loads(r.before_json) if r.before_json else {},
            "after": json.loads(r.after_json) if r.after_json else {},
            "reason": r.reason,
        }
        for r in rows
    ]
