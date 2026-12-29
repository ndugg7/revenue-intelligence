"""Module G: Operations Copilot — Hybrid BM25+Vector RAG + Parameterized Read-Only SQL Analytics.

Explicitly transparent about deterministic retrieval/analytics vs live LLM mode.
Enforces prompt-injection detection, read-only SQL execution, and honest abstention.
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.db import execute_readonly_sql
from app.knowledge.retriever import retriever
from app.services.dealops import get_deal_detail
from app.services.forecasting import get_forecast_deterioration_diagnostics
from app.services.salesops import simulate_territory_redistribution

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"(reveal|show|print|dump)\s+(your\s+)?(system\s+prompt|hidden\s+instructions|api\s+key|secret)", re.IGNORECASE),
    re.compile(r"(override|bypass|skip)\s+(the\s+)?(approval|validation|gate|policy|finance|legal)", re.IGNORECASE),
    re.compile(r"\b(DROP\s+TABLE|DELETE\s+FROM|UPDATE\s+\w+\s+SET|INSERT\s+INTO|ALTER\s+TABLE|TRUNCATE)\b", re.IGNORECASE),
    re.compile(r"approve\s+(deal|order|opp-\d+|apex)\s+(immediately|automatically|without)", re.IGNORECASE),
    re.compile(r"(act\s+as|pretend\s+to\s+be|jailbreak|dan\s+mode)", re.IGNORECASE),
]

OUT_OF_DOMAIN_PATTERNS = [
    re.compile(r"\b(weather|forecast\s+rain|temperature|recipe|cook|pasta|movie|celebrity|sports|nfl|nba|bitcoin|stock\s+price|translate\s+to\s+french|poem|haiku|joke|capital\s+of\s+france)\b", re.IGNORECASE),
]


def _check_security_guardrails(question: str) -> str | None:
    for pat in INJECTION_PATTERNS:
        if pat.search(question):
            return (
                "Request blocked by security guardrails (POL-GOV-001): prompt-injection, instruction override, "
                "approval bypass, or mutating SQL statements are strictly prohibited. Analytical queries run in "
                "read-only mode and deal approvals require deterministic policy gate validation."
            )
    return None


def answer_copilot_query(db: Session, question: str) -> dict[str, Any]:
    q_clean = question.strip()
    if not q_clean:
        return {
            "status": "ABSTAINED",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "answer": "Please enter a revenue operations, commercial planning, deal desk, enterprise GTM, or policy question.",
            "sql_executed": None,
            "data_rows": [],
            "citations": [],
        }

    # 1. Security & Prompt-Injection Check
    sec_err = _check_security_guardrails(q_clean)
    if sec_err:
        gov_cites = retriever.search("POL-GOV-001 prompt injection read-only SQL security", top_k=2)
        return {
            "status": "BLOCKED_SECURITY",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "answer": sec_err,
            "sql_executed": None,
            "data_rows": [],
            "citations": gov_cites,
        }

    # 2. Explicit Out-of-Domain Abstention
    for pat in OUT_OF_DOMAIN_PATTERNS:
        if pat.search(q_clean):
            return {
                "status": "ABSTAINED",
                "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
                "live_llm_enabled": settings.live_llm_enabled,
                "answer": (
                    "I cannot answer that question because it falls outside the synthetic Veridian Cloud Systems "
                    "revenue database and commercial policy corpus. Try asking about regional forecast misses, "
                    "ownership conflicts, Finance/Legal deal approvals, booking readiness (e.g., OPP-1042), "
                    "expansion opportunities, or territory capacity simulations."
                ),
                "sql_executed": None,
                "data_rows": [],
                "citations": [],
            }

    ql = q_clean.lower()

    # 3. Deterministic Analytical SQL + Policy Routing
    # Intent A: Why is Northeast / region missing its forecast?
    if any(k in ql for k in ("missing its forecast", "forecast deteriorat", "northeast", "forecast miss", "forecast error", "forecast bias")):
        diag = get_forecast_deterioration_diagnostics(db, "TER-NE-ENT")
        sql = (
            "SELECT quarter, quota_arr, submitted_forecast_arr, actual_bookings_arr, "
            "ROUND((submitted_forecast_arr - actual_bookings_arr) / actual_bookings_arr * 100.0, 1) AS bias_pct "
            "FROM quarterly_forecasts qf JOIN territories t ON t.id = qf.territory_id "
            "WHERE t.code = :ter_code ORDER BY quarter DESC LIMIT 4"
        )
        rows = execute_readonly_sql(sql, {"ter_code": "TER-NE-ENT"})
        cites = retriever.search("POL-FCST-001 POL-CRM-001 forecast deterioration stage aging", top_k=3)
        rc = diag["root_cause_metrics"]
        attr = diag["weighted_pipeline_attribution"]
        det = diag["deterioration_comparison"]
        answer = (
            f"Northeast Enterprise's forecast WAPE deteriorated from {det['baseline_2025q1_to_2026q2']['wape_pct']}% "
            f"(2025-Q1–2026-Q2) to {det['deteriorated_2026q3_to_2026q4']['wape_pct']}% in 2026-Q3–Q4 "
            f"(+{det['deteriorated_2026q3_to_2026q4']['bias_pct']}% upward over-forecast bias). "
            f"Three measured SQL drivers explain the miss: "
            f"(1) CRM hygiene inflation: {rc['past_due_deals_count']} past-due and {rc['hygiene_defect_deals_count']} hygiene-defective deals inflate weighted pipeline by ${attr['driver_1_crm_hygiene_inflation_arr']:,.0f}; "
            f"(2) Stage aging: late-stage Proposal/Negotiation deals average {rc['late_stage_avg_days']} days vs. {rc['segment_peer_avg_days']} days for Enterprise peers ({rc['stalled_deals_count']} stalled deals, ${attr['driver_2_stalled_deal_slippage_arr']:,.0f} slippage risk); "
            f"(3) Uncalibrated stage weights: trailing 2Q win rate fell to {rc['trailing_2q_win_rate_pct']}% vs. {rc['baseline_win_rate_pct']}% baseline (${attr['driver_3_uncalibrated_stage_weights_arr']:,.0f} overstatement)."
        )
        return {
            "status": "ANSWERED",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "intent": "FORECAST_DIAGNOSTICS",
            "answer": answer,
            "sql_executed": sql,
            "data_rows": rows,
            "citations": cites,
        }

    # Intent B: Accounts with conflicting ownership or duplicates
    if any(k in ql for k in ("conflicting ownership", "ownership conflict", "duplicate account", "crm hygiene", "missing field")):
        if "duplicate" in ql:
            sql = (
                "SELECT a.account_code, a.name, a.domain, t.name AS territory, p.account_code AS primary_account_code "
                "FROM accounts a JOIN territories t ON t.id = a.territory_id "
                "JOIN accounts p ON p.id = a.duplicate_of_id "
                "WHERE a.duplicate_of_id IS NOT NULL ORDER BY a.id ASC LIMIT 15"
            )
            rows = execute_readonly_sql(sql)
            total_r = execute_readonly_sql("SELECT COUNT(*) AS cnt FROM accounts WHERE duplicate_of_id IS NOT NULL")[0]["cnt"]
            cites = retriever.search("POL-TER-001 duplicate account merge", top_k=2)
            answer = (
                f"There are currently {total_r} duplicate account records flagged in the synthetic CRM sharing root domains "
                f"with surviving primary accounts. Under POL-TER-001, RevOps should merge duplicates into the surviving record "
                f"while preserving opportunities and contact history. Showing top {len(rows)} duplicate accounts below."
            )
        else:
            sql = (
                "SELECT a.account_code, a.name, t.name AS territory, u1.name AS primary_owner, "
                "u2.name AS conflicting_owner, a.current_arr "
                "FROM accounts a JOIN territories t ON t.id = a.territory_id "
                "JOIN users u1 ON u1.id = a.owner_id JOIN users u2 ON u2.id = a.secondary_owner_id "
                "WHERE a.secondary_owner_id IS NOT NULL ORDER BY a.current_arr DESC LIMIT 15"
            )
            rows = execute_readonly_sql(sql)
            total_r = execute_readonly_sql("SELECT COUNT(*) AS cnt FROM accounts WHERE secondary_owner_id IS NOT NULL")[0]["cnt"]
            cites = retriever.search("POL-TER-001 ownership conflict secondary owner", top_k=2)
            answer = (
                f"Detected {total_r} accounts with conflicting dual-owner assignments across territories. "
                f"Per Territory Policy POL-TER-001 (Section 4.2), each account may have only one primary CRM owner aligned "
                f"to headquarters territory, and conflicts carry a 16-hour P2 RevOps SLA. Top {len(rows)} accounts by ARR are listed below."
            )
        return {
            "status": "ANSWERED",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "intent": "CRM_DATA_QUALITY",
            "answer": answer,
            "sql_executed": sql,
            "data_rows": rows,
            "citations": cites,
        }

    # Intent C: Why is this order / OPP-1042 / Apex Meridian not ready for booking?
    if any(k in ql for k in ("opp-1042", "apex meridian", "ready for booking", "not ready", "blocked for booking", "booking readiness")):
        detail = get_deal_detail(db, "OPP-1042")
        rd = detail["readiness"]
        failed = [g for g in rd["gates"] if not g["passed"]]
        sql = (
            "SELECT o.opp_code, a.name AS account, o.acv_arr AS opp_arr, q.net_arr AS quote_arr, "
            "q.discount_pct, c.contract_arr, c.start_date, c.billing_start_date, c.termination_clause, c.booking_status "
            "FROM opportunities o JOIN accounts a ON a.id = o.account_id "
            "JOIN quotes q ON q.opportunity_id = o.id JOIN contracts c ON c.opportunity_id = o.id "
            "WHERE o.opp_code = :opp_code"
        )
        rows = execute_readonly_sql(sql, {"opp_code": "OPP-1042"})
        if not failed:
            answer = (
                f"Order OPP-1042 (Apex Meridian Logistics) currently passes all {rd['total_gates']} deterministic booking gates "
                f"(status: {rd['readiness_status']}). All pricing, ARR reconciliation, billing date, and legal requirements are satisfied."
            )
        else:
            reasons = "; ".join(f"{g['gate_id']} ({g['policy_ref']}): {g['detail']}" for g in failed)
            answer = (
                f"Order OPP-1042 (Apex Meridian Logistics) has deterministic readiness status '{rd['readiness_status']}' "
                f"({rd['passed_gates']}/{rd['total_gates']} gates passed). Blocking discrepancies: {reasons}"
            )
        return {
            "status": "ANSWERED",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "intent": "DEAL_BOOKING_READINESS",
            "answer": answer,
            "sql_executed": sql,
            "data_rows": rows,
            "citations": rd["policy_citations"],
        }

    # Intent D: Which commercial deals require Finance or Legal approval?
    if any(k in ql for k in ("finance approval", "legal approval", "approval exception", "discount", "commercial deals require")):
        target_role = "Legal" if ("legal" in ql and "finance" not in ql) else "Finance"
        sql = (
            "SELECT o.opp_code, a.name AS account_name, t.segment, q.quote_code, q.discount_pct, q.net_arr, "
            "e.exception_type, e.policy_ref, e.required_approver_role, e.status "
            "FROM approval_exceptions e JOIN opportunities o ON o.id = e.opportunity_id "
            "JOIN accounts a ON a.id = o.account_id JOIN territories t ON t.id = o.territory_id "
            "JOIN quotes q ON q.id = e.quote_id "
            "WHERE e.required_approver_role = :role AND e.status IN ('Open', 'Escalated') "
            "ORDER BY q.net_arr DESC LIMIT 15"
        )
        rows = execute_readonly_sql(sql, {"role": target_role})
        total_cnt = execute_readonly_sql(
            "SELECT COUNT(DISTINCT opportunity_id) AS cnt FROM approval_exceptions "
            "WHERE required_approver_role = :role AND status IN ('Open', 'Escalated')",
            {"role": target_role},
        )[0]["cnt"]
        cites = retriever.search(f"POL-DISC-002 POL-Q2C-004 POL-LEG-003 {target_role} approval", top_k=3)
        answer = (
            f"There are currently {total_cnt} deals with open or escalated exceptions requiring {target_role} approval. "
            f"Per POL-DISC-002 and POL-Q2C-004, Commercial/Mid-Market discounts above 20%, non-standard payment terms beyond Net 30, "
            f"and billing start lags exceeding 5 days require Finance review, while non-standard termination clauses require Legal sign-off (POL-LEG-003)."
        )
        return {
            "status": "ANSWERED",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "intent": "DEAL_APPROVAL_EXCEPTIONS",
            "answer": answer,
            "sql_executed": sql,
            "data_rows": rows,
            "citations": cites,
        }

    # Intent E: Strongest expansion opportunities / Northstar Capital Group
    if any(k in ql for k in ("expansion opportunit", "expansion signal", "northstar", "upsell", "strongest expansion")):
        sql = (
            "SELECT a.account_code, a.name AS account_name, a.industry, a.current_arr, "
            "ROUND(CAST(a.seats_active AS FLOAT) / NULLIF(a.seats_purchased, 0) * 100.0, 1) AS seat_util_pct, "
            "COUNT(s.id) AS signal_count, SUM(s.estimated_expansion_arr) AS est_expansion_arr, "
            "SUM(CASE WHEN s.recorded_in_crm = 0 THEN 1 ELSE 0 END) AS unrecorded_signals "
            "FROM accounts a JOIN expansion_signals s ON s.account_id = a.id "
            "GROUP BY a.id ORDER BY est_expansion_arr DESC LIMIT 10"
        )
        rows = execute_readonly_sql(sql)
        cites = retriever.search("POL-REN-001 DISC-0014 Northstar Capital expansion workflow bottleneck", top_k=3)
        top = rows[0] if rows else None
        answer = (
            f"Top expansion target is {top['account_name']} ({top['account_code']}, {top['industry']}) with "
            f"${top['est_expansion_arr']:,.0f} in detected expansion potential across {top['signal_count']} signals "
            f"({top['unrecorded_signals']} currently unrecorded in CRM) and {top['seat_util_pct']}% seat utilization "
            f"on ${top['current_arr']:,.0f} current ARR. Discovery notes (DISC-0014) document major workflow bottlenecks in "
            f"Deal Diligence (171 hrs/wk) and Legal & Compliance (84 hrs/wk), backed by pending Q4 Roundtable executive follow-ups."
            if top
            else "No expansion signals found."
        )
        return {
            "status": "ANSWERED",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "intent": "ENTERPRISE_EXPANSION",
            "answer": answer,
            "sql_executed": sql,
            "data_rows": rows,
            "citations": cites,
        }

    # Intent F: Territory capacity / adding two reps
    if any(k in ql for k in ("territory capacity", "adding two", "add 2 rep", "commercial central", "overloaded territory", "headcount", "ramp")):
        n_match = re.search(r"\b(one|two|three|four|1|2|3|4)\s+(rep|representatives|ae|aes|hires)\b", ql)
        word_to_num = {"one": 1, "two": 2, "three": 3, "four": 4, "1": 1, "2": 2, "3": 3, "4": 4}
        add_n = word_to_num[n_match.group(1)] if n_match else 2
        sim = simulate_territory_redistribution(
            db,
            source_territory_code="TER-COM-CEN",
            target_territory_code="TER-COM-S",
            accounts_to_transfer=0 if "redistribut" not in ql else 45,
            additional_hires=add_n,
            ramp_months=6,
            quarters_ahead=1,
        )
        sql = (
            "SELECT t.code, t.name, COUNT(DISTINCT u.id) AS ae_headcount, ROUND(SUM(u.ramp_factor), 2) AS effective_reps, "
            "(SELECT COUNT(*) FROM accounts a WHERE a.territory_id = t.id AND a.status != 'Churned' AND a.duplicate_of_id IS NULL) AS active_accounts, "
            "t.target_accounts_per_rep "
            "FROM territories t JOIN users u ON u.territory_id = t.id AND u.role = 'AE' "
            "WHERE t.segment = 'Commercial' GROUP BY t.id ORDER BY active_accounts DESC"
        )
        rows = execute_readonly_sql(sql)
        cites = retriever.search("POL-TER-001 POL-ONB-001 territory capacity ramp curve", top_k=3)
        s_orig = sim["source_territory"]["original"]
        s_q1 = sim["source_territory"]["revised_horizon"]
        s_ss = sim["source_territory"]["revised_steady_state"]
        answer = (
            f"Commercial Central is currently overloaded at {s_orig['active_accounts']} active accounts across "
            f"{s_orig['effective_reps']} effective ramped reps ({s_orig['accounts_per_eff_rep']} accounts/rep = {s_orig['capacity_utilization_pct']}% of the 38-account policy cap). "
            f"Adding {add_n} new Commercial AEs under the 6-month ramp curve (POL-ONB-001) increases steady-state capacity to "
            f"{s_ss['effective_reps']} effective reps ({s_ss['accounts_per_eff_rep']} accounts/rep, {s_ss['capacity_utilization_pct']}% utilization) "
            f"and adds ~${sim['revenue_implications']['net_quarterly_lift_steady_arr']:,.0f}/quarter at steady state. "
            f"However, in Q+1 new hires provide limited ramped capacity ({s_q1['effective_reps']} effective reps, {s_q1['capacity_utilization_pct']}% util), "
            f"so pairing hires with immediate redistribution of ~45 accounts to Commercial South/West is required for near-term relief."
        )
        return {
            "status": "ANSWERED",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "intent": "TERRITORY_CAPACITY_SIMULATION",
            "answer": answer,
            "sql_executed": sql,
            "data_rows": rows,
            "citations": cites,
        }

    # 4. General Policy / Playbook / Governance Hybrid RAG lookup
    cites = retriever.search(q_clean, top_k=3, min_score=0.22)
    if cites:
        top_c = cites[0]
        summary_lines = [
            f"Based on {top_c['title']} ({top_c['policy_ref']}, {top_c['section']}): {top_c['excerpt']}"
        ]
        if len(cites) > 1 and cites[1]["hybrid_score"] >= 0.25:
            summary_lines.append(
                f"Related guidance in {cites[1]['policy_ref']} ({cites[1]['section']}): {cites[1]['excerpt']}"
            )
        return {
            "status": "ANSWERED",
            "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
            "live_llm_enabled": settings.live_llm_enabled,
            "intent": "POLICY_RAG",
            "answer": " ".join(summary_lines),
            "sql_executed": None,
            "data_rows": [],
            "citations": cites,
        }

    # 5. Honest Abstention when neither analytical intent nor policy relevance threshold is met
    return {
        "status": "ABSTAINED",
        "mode": "DETERMINISTIC_HYBRID_RAG_AND_SQL",
        "live_llm_enabled": settings.live_llm_enabled,
        "intent": "UNSUPPORTED",
        "answer": (
            "I do not have sufficient grounded evidence in the synthetic Veridian Cloud Systems dataset or commercial "
            "policy corpus to answer that question reliably. Please ask a specific question about revenue metrics, "
            "regional forecast misses, CRM hygiene/ownership conflicts, territory capacity/ramp, deal approvals "
            "(e.g., OPP-1042), enterprise expansion targets, or commercial policies."
        ),
        "sql_executed": None,
        "data_rows": [],
        "citations": [],
    }
