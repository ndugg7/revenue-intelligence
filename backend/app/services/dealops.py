"""Module D: Deal Operations & Deterministic Quote-to-Cash Validation Engine.

Enforces explicit deterministic validation gates across CRM Opportunity, CPQ Quote,
and Contract records. AI recommendations can never override a failed validation gate.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.knowledge.retriever import retriever
from app.models import Account, ApprovalException, AuditLog, Contract, Opportunity, Quote, Territory, User


def evaluate_deal_readiness(db: Session, opp: Opportunity, quote: Quote, contract: Contract | None) -> dict[str, Any]:
    """Deterministic 5-gate booking readiness evaluation with policy citations."""
    ter = db.query(Territory).filter(Territory.id == opp.territory_id).first()
    segment = ter.segment if ter else "Commercial"

    excs = (
        db.query(ApprovalException)
        .filter(ApprovalException.opportunity_id == opp.id)
        .order_by(ApprovalException.id.asc())
        .all()
    )
    exc_by_type: dict[str, list[ApprovalException]] = {}
    for e in excs:
        exc_by_type.setdefault(e.exception_type, []).append(e)

    def _is_approved(etype: str) -> bool:
        items = exc_by_type.get(etype, [])
        return len(items) > 0 and all(i.status in ("Approved", "Resolved") for i in items)

    def _is_escalated(etype: str) -> bool:
        items = exc_by_type.get(etype, [])
        return any(i.status == "Escalated" for i in items)

    gates: list[dict[str, Any]] = []
    required_approvals: list[dict[str, Any]] = []

    # Gate 1: Opportunity vs Quote ARR & Term Match (POL-Q2C-001)
    arr_diff_oq = round(opp.acv_arr - quote.net_arr, 2)
    term_match_oq = opp.term_months == quote.term_months
    g1_pass = abs(arr_diff_oq) <= 1.0 and term_match_oq
    gates.append(
        {
            "gate_id": "GATE-1",
            "name": "CRM Opportunity vs. CPQ Quote Reconciliation",
            "policy_ref": "POL-Q2C-001",
            "passed": g1_pass,
            "status": "PASS" if g1_pass else "FAIL",
            "detail": (
                f"Opportunity ARR (${opp.acv_arr:,.0f}) matches Quote Net ARR (${quote.net_arr:,.0f}) and term ({opp.term_months}m)."
                if g1_pass
                else f"Opportunity ARR (${opp.acv_arr:,.0f}) diverges from Quote Net ARR (${quote.net_arr:,.0f}) by ${arr_diff_oq:+,.0f}."
            ),
            "remediation_action": None if g1_pass else "sync_crm_arr",
        }
    )

    # Gate 2: Quote vs Contract Reconciliation (POL-Q2C-001)
    if contract is None:
        g2_pass = False
        g2_detail = "No signed Contract record attached to Quote yet."
    else:
        arr_diff_qc = round(quote.net_arr - contract.contract_arr, 2)
        g2_pass = abs(arr_diff_qc) <= 1.0 and quote.term_months == contract.term_months
        g2_detail = (
            f"Quote Net ARR (${quote.net_arr:,.0f}) matches Contract ARR (${contract.contract_arr:,.0f}) across {contract.term_months} months."
            if g2_pass
            else f"Quote Net ARR (${quote.net_arr:,.0f}) differs from Contract ARR (${contract.contract_arr:,.0f}) by ${arr_diff_qc:+,.0f}."
        )
    gates.append(
        {
            "gate_id": "GATE-2",
            "name": "CPQ Quote vs. Signed Contract Reconciliation",
            "policy_ref": "POL-Q2C-001",
            "passed": g2_pass,
            "status": "PASS" if g2_pass else "FAIL",
            "detail": g2_detail,
            "remediation_action": None,
        }
    )

    # Gate 3: Discount & Payment Terms Compliance (POL-DISC-002 / POL-FIN-005)
    disc_limit = 18.0 if segment == "Enterprise" else 20.0
    needs_fin_disc = quote.discount_pct > disc_limit
    needs_fin_pay = quote.payment_terms not in ("Net 30",)
    fin_disc_ok = (not needs_fin_disc) or _is_approved("Discount Threshold")
    fin_pay_ok = (not needs_fin_pay) or _is_approved("Payment Terms") or _is_approved("Discount Threshold")
    g3_pass = fin_disc_ok and fin_pay_ok
    g3_esc = (not g3_pass) and (_is_escalated("Discount Threshold") or _is_escalated("Payment Terms"))

    if g3_pass:
        g3_detail = f"Discount ({quote.discount_pct:.1f}%) and payment terms ({quote.payment_terms}) comply with policy or hold Finance approval."
    else:
        parts = []
        if not fin_disc_ok:
            parts.append(f"Discount {quote.discount_pct:.1f}% exceeds {disc_limit:.0f}% {segment} threshold (POL-DISC-002)")
        if not fin_pay_ok:
            parts.append(f"Payment terms {quote.payment_terms} exceed Net 30 standard (POL-FIN-005)")
        g3_detail = "; ".join(parts) + " — Finance Director approval required."
        required_approvals.append({"role": "Finance", "policy_ref": "POL-DISC-002", "status": "Escalated" if g3_esc else "Required"})

    gates.append(
        {
            "gate_id": "GATE-3",
            "name": "Pricing Discount & Payment Terms Compliance",
            "policy_ref": "POL-DISC-002",
            "passed": g3_pass,
            "status": "PASS" if g3_pass else ("ESCALATED" if g3_esc else "FAIL"),
            "detail": g3_detail,
            "remediation_action": None if g3_pass else "approve_finance",
        }
    )

    # Gate 4: Billing Start-Date Alignment (POL-Q2C-004)
    if contract is None:
        g4_pass = False
        g4_esc = False
        g4_detail = "Contract billing start date unavailable until order form is generated."
    else:
        lag_days = (contract.billing_start_date - contract.start_date).days
        within_tol = 0 <= lag_days <= 5
        g4_pass = within_tol or _is_approved("Billing Date Mismatch")
        g4_esc = (not g4_pass) and _is_escalated("Billing Date Mismatch")
        if within_tol:
            g4_detail = f"Billing start ({contract.billing_start_date.isoformat()}) aligns within {lag_days}d of contract start ({contract.start_date.isoformat()})."
        elif g4_pass:
            g4_detail = f"Deferred billing start ({lag_days}d lag) holds documented Finance Revenue Recognition approval."
        else:
            g4_detail = f"Billing start ({contract.billing_start_date.isoformat()}) lags contract start ({contract.start_date.isoformat()}) by {lag_days} days (>5d tolerance under POL-Q2C-004)."
            if not any(a["role"] == "Finance" for a in required_approvals):
                required_approvals.append({"role": "Finance", "policy_ref": "POL-Q2C-004", "status": "Escalated" if g4_esc else "Required"})
    gates.append(
        {
            "gate_id": "GATE-4",
            "name": "Billing Start-Date Alignment",
            "policy_ref": "POL-Q2C-004",
            "passed": g4_pass,
            "status": "PASS" if g4_pass else ("ESCALATED" if g4_esc else "FAIL"),
            "detail": g4_detail,
            "remediation_action": None if g4_pass else "align_billing_date",
        }
    )

    # Gate 5: Legal Terms Compliance (POL-LEG-003)
    non_std_legal = (contract is not None and contract.termination_clause != "Standard Annual") or bool(quote.non_standard_terms)
    g5_pass = (not non_std_legal) or _is_approved("Non-Standard Legal Terms")
    g5_esc = (not g5_pass) and _is_escalated("Non-Standard Legal Terms")
    if not non_std_legal:
        g5_detail = "Standard commercial agreement terms verified; no Legal escalation needed."
    elif g5_pass:
        g5_detail = f"Non-standard clause ({contract.termination_clause if contract else quote.non_standard_terms}) holds written Legal approval."
    else:
        g5_detail = f"Non-standard legal clause ({contract.termination_clause if contract else quote.non_standard_terms}) requires Legal sign-off under POL-LEG-003."
        required_approvals.append({"role": "Legal", "policy_ref": "POL-LEG-003", "status": "Escalated" if g5_esc else "Required"})

    gates.append(
        {
            "gate_id": "GATE-5",
            "name": "Legal Clause & Termination Terms Review",
            "policy_ref": "POL-LEG-003",
            "passed": g5_pass,
            "status": "PASS" if g5_pass else ("ESCALATED" if g5_esc else "FAIL"),
            "detail": g5_detail,
            "remediation_action": None if g5_pass else "approve_legal",
        }
    )

    failed_gates = [g for g in gates if not g["passed"]]
    if len(failed_gates) == 0:
        readiness = "BOOKED" if (contract and contract.booking_status == "Booked") else "READY"
    elif all(g["status"] == "ESCALATED" for g in failed_gates):
        readiness = "ESCALATED"
    else:
        readiness = "BLOCKED"

    # Retrieve relevant synthetic policies via Hybrid RAG for every failed gate
    policy_refs = sorted({g["policy_ref"] for g in failed_gates}) or ["POL-Q2C-001"]
    policy_citations = retriever.search(" ".join(policy_refs) + " discount billing legal booking validation", top_k=4)

    return {
        "readiness_status": readiness,
        "deterministic_rule_engine": True,
        "ai_override_permitted": False,
        "passed_gates": sum(1 for g in gates if g["passed"]),
        "total_gates": len(gates),
        "gates": gates,
        "required_approvals": required_approvals,
        "policy_citations": policy_citations,
    }


def list_deals_queue(db: Session, status_filter: str | None = None, limit: int = 50) -> dict[str, Any]:
    acc_map = {a.id: a for a in db.query(Account).all()}
    ter_map = {t.id: t for t in db.query(Territory).all()}
    user_map = {u.id: u.name for u in db.query(User).all()}

    # Prioritize deals with open/escalated exceptions and Scenario 3 anchor OPP-1042
    exc_opp_ids = [
        r[0]
        for r in db.query(ApprovalException.opportunity_id)
        .filter(ApprovalException.status.in_(["Open", "Escalated"]))
        .distinct()
        .all()
    ]
    blocked_contract_opps = [
        r[0] for r in db.query(Contract.opportunity_id).filter(Contract.booking_status.in_(["Blocked", "Escalated", "Pending Validation"])).all()
    ]
    priority_ids = list(dict.fromkeys([1042] + exc_opp_ids + blocked_contract_opps))

    # Also include some clean booked deals for comparison
    clean_contracts = db.query(Contract).filter(Contract.booking_status == "Booked").limit(15).all()
    all_target_ids = list(dict.fromkeys(priority_ids + [c.opportunity_id for c in clean_contracts]))

    opps = {o.id: o for o in db.query(Opportunity).filter(Opportunity.id.in_(all_target_ids)).all()}
    quotes = {q.opportunity_id: q for q in db.query(Quote).filter(Quote.opportunity_id.in_(all_target_ids)).all()}
    contracts = {c.opportunity_id: c for c in db.query(Contract).filter(Contract.opportunity_id.in_(all_target_ids)).all()}

    items = []
    for oid in all_target_ids:
        o = opps.get(oid)
        q = quotes.get(oid)
        if not o or not q:
            continue
        c = contracts.get(oid)
        ev = evaluate_deal_readiness(db, o, q, c)
        if status_filter and status_filter != "all" and ev["readiness_status"].lower() != status_filter.lower():
            continue
        acc = acc_map.get(o.account_id)
        ter = ter_map.get(o.territory_id)
        items.append(
            {
                "opportunity_id": o.id,
                "opp_code": o.opp_code,
                "quote_code": q.quote_code,
                "contract_code": c.contract_code if c else None,
                "account_code": acc.account_code if acc else "",
                "account_name": acc.name if acc else "",
                "segment": ter.segment if ter else "",
                "territory": ter.name if ter else "",
                "owner": user_map.get(o.owner_id, ""),
                "opp_arr": o.acv_arr,
                "quote_net_arr": q.net_arr,
                "contract_arr": c.contract_arr if c else None,
                "discount_pct": q.discount_pct,
                "payment_terms": q.payment_terms,
                "readiness_status": ev["readiness_status"],
                "passed_gates": ev["passed_gates"],
                "total_gates": ev["total_gates"],
                "failed_gate_names": [g["name"] for g in ev["gates"] if not g["passed"]],
                "required_approvers": [a["role"] for a in ev["required_approvals"]],
                "is_scenario_3_anchor": o.opp_code == "OPP-1042",
            }
        )

    blocked_cnt = sum(1 for i in items if i["readiness_status"] == "BLOCKED")
    escalated_cnt = sum(1 for i in items if i["readiness_status"] == "ESCALATED")
    ready_cnt = sum(1 for i in items if i["readiness_status"] == "READY")
    booked_cnt = sum(1 for i in items if i["readiness_status"] == "BOOKED")
    blocked_arr = round(sum(i["quote_net_arr"] for i in items if i["readiness_status"] in ("BLOCKED", "ESCALATED")), 2)

    return {
        "summary": {
            "total_in_workbench": len(items),
            "blocked": blocked_cnt,
            "escalated": escalated_cnt,
            "ready_to_book": ready_cnt,
            "booked": booked_cnt,
            "blocked_or_escalated_arr": blocked_arr,
        },
        "deals": items[:limit],
    }


def get_deal_detail(db: Session, opp_code: str) -> dict[str, Any]:
    opp = db.query(Opportunity).filter(Opportunity.opp_code == opp_code).first()
    if not opp:
        raise ValueError(f"Opportunity {opp_code} not found.")
    quote = db.query(Quote).filter(Quote.opportunity_id == opp.id).first()
    if not quote:
        raise ValueError(f"No CPQ Quote found for {opp_code}.")
    contract = db.query(Contract).filter(Contract.opportunity_id == opp.id).first()
    acc = db.query(Account).filter(Account.id == opp.account_id).first()
    ter = db.query(Territory).filter(Territory.id == opp.territory_id).first()
    owner = db.query(User).filter(User.id == opp.owner_id).first()

    excs = (
        db.query(ApprovalException)
        .filter(ApprovalException.opportunity_id == opp.id)
        .order_by(ApprovalException.id.asc())
        .all()
    )
    readiness = evaluate_deal_readiness(db, opp, quote, contract)
    audits = (
        db.query(AuditLog)
        .filter(AuditLog.entity_id.in_([opp.opp_code, quote.quote_code, contract.contract_code if contract else ""]))
        .order_by(AuditLog.id.desc())
        .all()
    )

    return {
        "account": {
            "account_code": acc.account_code if acc else "",
            "name": acc.name if acc else "",
            "segment": ter.segment if ter else "",
            "territory": ter.name if ter else "",
            "owner": owner.name if owner else "",
        },
        "opportunity": {
            "id": opp.id,
            "opp_code": opp.opp_code,
            "name": opp.name,
            "stage": opp.stage,
            "acv_arr": opp.acv_arr,
            "term_months": opp.term_months,
            "tcv_bookings": opp.tcv_bookings,
            "close_date": opp.close_date.isoformat(),
        },
        "quote": {
            "id": quote.id,
            "quote_code": quote.quote_code,
            "list_price_arr": quote.list_price_arr,
            "discount_pct": quote.discount_pct,
            "net_arr": quote.net_arr,
            "term_months": quote.term_months,
            "tcv_amount": quote.tcv_amount,
            "seats": quote.seats,
            "payment_terms": quote.payment_terms,
            "proposed_start_date": quote.proposed_start_date.isoformat(),
            "proposed_billing_start_date": quote.proposed_billing_start_date.isoformat(),
            "non_standard_terms": quote.non_standard_terms,
            "status": quote.status,
        },
        "contract": {
            "id": contract.id,
            "contract_code": contract.contract_code,
            "contract_arr": contract.contract_arr,
            "term_months": contract.term_months,
            "tcv_amount": contract.tcv_amount,
            "start_date": contract.start_date.isoformat(),
            "end_date": contract.end_date.isoformat(),
            "billing_start_date": contract.billing_start_date.isoformat(),
            "seats_licensed": contract.seats_licensed,
            "payment_terms": contract.payment_terms,
            "termination_clause": contract.termination_clause,
            "booking_status": contract.booking_status,
        }
        if contract
        else None,
        "exceptions": [
            {
                "id": e.id,
                "exception_code": e.exception_code,
                "exception_type": e.exception_type,
                "policy_ref": e.policy_ref,
                "severity": e.severity,
                "required_approver_role": e.required_approver_role,
                "status": e.status,
                "description": e.description,
                "resolution_notes": e.resolution_notes,
            }
            for e in excs
        ],
        "readiness": readiness,
        "audit_history": [
            {
                "timestamp": a.timestamp.isoformat(),
                "actor": a.actor,
                "action": a.action,
                "reason": a.reason,
                "before": json.loads(a.before_json) if a.before_json else {},
                "after": json.loads(a.after_json) if a.after_json else {},
            }
            for a in audits
        ],
    }


def apply_deal_action(
    db: Session,
    opp_code: str,
    action: str,
    actor: str,
    notes: str,
) -> dict[str, Any]:
    """Execute controlled Deal Desk escalation, remediation, approval, or booking finalization."""
    opp = db.query(Opportunity).filter(Opportunity.opp_code == opp_code).first()
    if not opp:
        raise ValueError(f"Opportunity {opp_code} not found.")
    quote = db.query(Quote).filter(Quote.opportunity_id == opp.id).first()
    if not quote:
        raise ValueError(f"Quote missing for {opp_code}.")
    contract = db.query(Contract).filter(Contract.opportunity_id == opp.id).first()
    excs = db.query(ApprovalException).filter(ApprovalException.opportunity_id == opp.id).all()

    before_readiness = evaluate_deal_readiness(db, opp, quote, contract)["readiness_status"]
    before_state = {
        "opp_arr": opp.acv_arr,
        "billing_start_date": contract.billing_start_date.isoformat() if contract else None,
        "booking_status": contract.booking_status if contract else None,
        "readiness": before_readiness,
    }

    if action == "escalate_finance_legal":
        for e in excs:
            if e.status == "Open" and e.required_approver_role in ("Finance", "Legal"):
                e.status = "Escalated"
                e.resolution_notes = notes or f"Escalated to {e.required_approver_role} per {e.policy_ref}."
        if contract and contract.booking_status == "Blocked":
            contract.booking_status = "Escalated"
    elif action == "sync_crm_arr":
        opp.acv_arr = quote.net_arr
        opp.term_months = quote.term_months
        opp.tcv_bookings = quote.tcv_amount
        for e in excs:
            if e.exception_type == "ARR Mismatch":
                e.status = "Resolved"
                e.resolved_date = date.today()
                e.resolution_notes = notes or f"Synced CRM Opportunity ARR to signed Quote/Contract (${quote.net_arr:,.0f})."
    elif action == "align_billing_date":
        if not contract:
            raise ValueError("Cannot align billing date without a contract record.")
        contract.billing_start_date = contract.start_date
        for e in excs:
            if e.exception_type == "Billing Date Mismatch":
                e.status = "Resolved"
                e.resolved_date = date.today()
                e.resolution_notes = notes or f"Amended contract billing start date to match start date ({contract.start_date.isoformat()})."
    elif action == "approve_finance":
        matched = False
        for e in excs:
            if e.required_approver_role == "Finance" and e.status in ("Open", "Escalated"):
                e.status = "Approved"
                e.resolved_date = date.today()
                e.resolution_notes = notes or "Approved by Finance Director under exception authority."
                matched = True
        if not matched:
            # Create an explicit approved record if needed for non-standard discount/terms
            db.add(
                ApprovalException(
                    exception_code=f"EXC-FIN-{opp.id}",
                    opportunity_id=opp.id,
                    quote_id=quote.id,
                    contract_id=contract.id if contract else None,
                    exception_type="Discount Threshold",
                    policy_ref="POL-DISC-002",
                    severity="High",
                    required_approver_role="Finance",
                    status="Approved",
                    description="Finance Director approval recorded.",
                    resolution_notes=notes or "Finance Director sign-off recorded.",
                    created_date=date.today(),
                    resolved_date=date.today(),
                    is_synthetic=True,
                )
            )
        db.flush()
    elif action == "approve_legal":
        matched = False
        for e in excs:
            if e.required_approver_role == "Legal" and e.status in ("Open", "Escalated"):
                e.status = "Approved"
                e.resolved_date = date.today()
                e.resolution_notes = notes or "Approved by Commercial Legal / General Counsel."
                matched = True
        if not matched:
            db.add(
                ApprovalException(
                    exception_code=f"EXC-LEG-{opp.id}",
                    opportunity_id=opp.id,
                    quote_id=quote.id,
                    contract_id=contract.id if contract else None,
                    exception_type="Non-Standard Legal Terms",
                    policy_ref="POL-LEG-003",
                    severity="High",
                    required_approver_role="Legal",
                    status="Approved",
                    description="Legal sign-off recorded.",
                    resolution_notes=notes or "Written Legal approval logged.",
                    created_date=date.today(),
                    resolved_date=date.today(),
                    is_synthetic=True,
                )
            )
        db.flush()
    elif action == "finalize_booking":
        check = evaluate_deal_readiness(db, opp, quote, contract)
        if check["readiness_status"] != "READY":
            failed = ", ".join(g["name"] for g in check["gates"] if not g["passed"])
            raise ValueError(
                f"Booking blocked by deterministic validation engine ({check['readiness_status']}). Failing gates: {failed}."
            )
        if contract:
            contract.booking_status = "Booked"
        quote.status = "Signed"
        opp.stage = "Closed Won"
        opp.forecast_category = "Closed"
        opp.stage_probability = 1.0
    else:
        raise ValueError(f"Unsupported Deal Operations action: {action}")

    db.flush()
    after_eval = evaluate_deal_readiness(db, opp, quote, contract)
    after_state = {
        "opp_arr": opp.acv_arr,
        "billing_start_date": contract.billing_start_date.isoformat() if contract else None,
        "booking_status": contract.booking_status if contract else None,
        "readiness": after_eval["readiness_status"],
    }

    db.add(
        AuditLog(
            timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
            actor=actor or "Deal Operations Analyst",
            module="DealOps",
            entity_type="Opportunity",
            entity_id=opp.opp_code,
            action=action.upper(),
            before_json=json.dumps(before_state),
            after_json=json.dumps(after_state),
            reason=notes or f"Deal Operations action {action} applied.",
        )
    )
    db.commit()
    return get_deal_detail(db, opp_code)
