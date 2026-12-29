"""Synthetic commercial policy, playbook, governance, and discovery knowledge corpus.

All policies and documents belong strictly to the fictional company Veridian Cloud Systems
and are labeled synthetic for demonstration purposes.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class KnowledgeChunk:
    chunk_id: str
    doc_id: str
    policy_ref: str
    title: str
    category: str
    section: str
    text: str


CORPUS_CHUNKS: list[KnowledgeChunk] = [
    # 1. Sales Playbook
    KnowledgeChunk(
        chunk_id="PLAY-1",
        doc_id="DOC-01",
        policy_ref="POL-PLAY-001",
        title="Enterprise & Commercial Sales Playbook (Synthetic)",
        category="Sales Playbook",
        section="1.1 Qualification & Multi-Threading Standards",
        text=(
            "At Veridian Cloud Systems (fictional), Enterprise opportunities above $100,000 ACV must establish "
            "an Economic Buyer, a technical evaluator, and an internal Champion prior to advancing from Qualification "
            "to Proposal. Commercial deals below $60,000 ACV follow a streamlined 30-day cycle targeting 28-35 active "
            "accounts per fully ramped rep. Opportunities remaining in Proposal or Negotiation for more than 45 days "
            "without documented executive next steps are classified as Stalled and require manager pipeline review."
        ),
    ),
    KnowledgeChunk(
        chunk_id="PLAY-2",
        doc_id="DOC-01",
        policy_ref="POL-PLAY-001",
        title="Enterprise & Commercial Sales Playbook (Synthetic)",
        category="Sales Playbook",
        section="1.2 Mutual Action Plans & Stage Progression",
        text=(
            "Negotiation stage requires a shared Mutual Action Plan (MAP), validated seat count, confirmed target "
            "go-live date, and preliminary security/legal review initiation. Advancing deals into Commit forecast "
            "category without Economic Buyer verification violates stage exit governance and historically drives "
            "20%+ downward forecast slippage at quarter end."
        ),
    ),
    # 2. Pricing & Discount Policies
    KnowledgeChunk(
        chunk_id="DISC-1",
        doc_id="DOC-02",
        policy_ref="POL-DISC-002",
        title="Pricing & Discount Approval Matrix (Synthetic)",
        category="Pricing & Discount Policy",
        section="2.1 Commercial & Mid-Market Discount Tiers",
        text=(
            "Standard list pricing for Veridian Cloud Systems is $1,667/seat/year (Commercial) and $2,400-$3,700/seat/year "
            "(Enterprise depending on workflow pack). For Commercial and Mid-Market orders: discounts up to 15.0% are "
            "pre-approved for Account Executives; discounts from 15.1% to 20.0% require Regional Sales Manager approval; "
            "discounts from 20.1% to 25.0% require VP Sales and Deal Desk review; discounts strictly above 25.0% require "
            "written Finance Director (or CFO) approval prior to booking. No order with an unapproved discount above "
            "threshold may be marked Ready for Booking."
        ),
    ),
    KnowledgeChunk(
        chunk_id="DISC-2",
        doc_id="DOC-02",
        policy_ref="POL-DISC-002",
        title="Pricing & Discount Approval Matrix (Synthetic)",
        category="Pricing & Discount Policy",
        section="2.2 Enterprise Multi-Year & Payment Terms",
        text=(
            "Enterprise discounts up to 18.0% may be approved by the RVP. Discounts above 18.0% on Enterprise orders or "
            "any payment terms longer than Net 30 (Net 45, Net 60, Net 90) require Finance approval under POL-FIN-005. "
            "Multi-year TCV must equal ACV ARR multiplied by (term_months / 12) plus any explicitly contracted one-time "
            "implementation fees; multi-year discounting cannot reduce Year 1 net ARR below the Finance floor."
        ),
    ),
    # 3. Deal Approval & Quote-to-Cash Validation
    KnowledgeChunk(
        chunk_id="Q2C-1",
        doc_id="DOC-03",
        policy_ref="POL-Q2C-001",
        title="Deal Approval & Quote-to-Cash Order Validation Standard (Synthetic)",
        category="Deal Approval Matrix",
        section="3.1 Three-Way Reconciliation Gate (CRM vs CPQ vs Contract)",
        text=(
            "Before any order transitions to Booked status, Deal Operations executes a mandatory deterministic "
            "three-way reconciliation across (1) CRM Opportunity, (2) CPQ Quote, and (3) Signed Order Form / Contract. "
            "Opportunity ACV ARR, Quote Net ARR, and Contract ARR must match within $1.00 tolerance. Seat counts, "
            "contract term months, and TCV bookings must reconcile identically. Any ARR discrepancy between CRM and "
            "the signed order immediately blocks booking until Deal Desk syncs the CRM record with an audit trail."
        ),
    ),
    KnowledgeChunk(
        chunk_id="Q2C-2",
        doc_id="DOC-03",
        policy_ref="POL-Q2C-001",
        title="Deal Approval & Quote-to-Cash Order Validation Standard (Synthetic)",
        category="Deal Approval Matrix",
        section="3.2 Deterministic Approval Governance",
        text=(
            "Booking readiness decisions are strictly governed by explicit deterministic validation gates: "
            "Gate 1 Opportunity-Quote ARR reconciliation, Gate 2 Quote-Contract ARR and term match, Gate 3 Discount "
            "policy compliance and Finance approval, Gate 4 Billing start-date alignment, and Gate 5 Legal sign-off "
            "on non-standard contract clauses. Automated AI recommendations or summaries may assist investigation "
            "but can NEVER override a failed validation gate or approve a deal."
        ),
    ),
    # 4. Territory Allocation Guidelines
    KnowledgeChunk(
        chunk_id="TER-1",
        doc_id="DOC-04",
        policy_ref="POL-TER-001",
        title="Territory Allocation & Ownership Conflict Guidelines (Synthetic)",
        category="Territory Policy",
        section="4.1 Active Account & Pipeline Capacity Guardrails",
        text=(
            "To preserve rep productivity and lead response SLAs, target active account loads per fully ramped AE are: "
            "Enterprise <= 22 accounts (pipeline target $3.0M-$3.2M), Mid-Market <= 30 accounts (pipeline target $2.2M), "
            "and Commercial <= 38 accounts (pipeline target $1.8M). Territories exceeding 125% of target accounts per "
            "effective ramped rep are flagged as Overloaded and must be evaluated for account redistribution to adjacent "
            "territories with slack capacity (<80% utilization) and/or incremental headcount."
        ),
    ),
    KnowledgeChunk(
        chunk_id="TER-2",
        doc_id="DOC-04",
        policy_ref="POL-TER-001",
        title="Territory Allocation & Ownership Conflict Guidelines (Synthetic)",
        category="Territory Policy",
        section="4.2 Ownership Conflict & Duplicate Resolution Rules",
        text=(
            "Every account may have exactly one primary CRM owner aligned to the territory of its corporate headquarters "
            "and employee segment band. Secondary owner overrides across territories constitute an Ownership Conflict "
            "and must be cleared within 16 business hours (P2 SLA) by RevOps. Duplicate accounts sharing the same root "
            "domain must be merged into the surviving primary record, preserving active opportunities and contact history."
        ),
    ),
    # 5. Lead Routing Procedures
    KnowledgeChunk(
        chunk_id="ROUT-1",
        doc_id="DOC-05",
        policy_ref="POL-ROUT-001",
        title="Lead Routing & SLA Escalation Procedures (Synthetic)",
        category="Lead Routing Policy",
        section="5.1 Deterministic Geo-Segment Routing & Response SLAs",
        text=(
            "Inbound leads are routed deterministically using (1) matched existing account owner, else (2) company "
            "employee segment band + HQ region lookup to the owning territory, followed by capacity-weighted round-robin "
            "among active AEs. First-response SLA is 4.0 hours for Commercial leads and 8.0 hours for Mid-Market and "
            "Enterprise leads. When a territory exceeds 130% capacity, legacy fallback queues frequently leave leads "
            "unassigned or misrouted, causing SLA breaches above 35% and measurable win-rate degradation."
        ),
    ),
    # 6. CRM Data Standards
    KnowledgeChunk(
        chunk_id="CRM-1",
        doc_id="DOC-06",
        policy_ref="POL-CRM-001",
        title="CRM Data Hygiene & Stage Gate Standards (Synthetic)",
        category="CRM Data Standards",
        section="6.1 Required Fields & Past-Due Close Date Governance",
        text=(
            "All open opportunities must maintain (1) a current or future Close Date, (2) a populated Next Step with "
            "dated owner action, (3) verified Economic Buyer flag from Proposal onward, and (4) single consistent "
            "territory/owner alignment. Open deals with close dates in the past (Past-Due) or stagnant >45 days in "
            "Proposal/Negotiation inflate weighted pipeline forecasts and must be scrubbed weekly prior to executive "
            "forecast calls."
        ),
    ),
    # 7. Forecasting Methodology
    KnowledgeChunk(
        chunk_id="FCST-1",
        doc_id="DOC-07",
        policy_ref="POL-FCST-001",
        title="Revenue Forecasting & Holdout Calibration Methodology (Synthetic)",
        category="Forecasting Methodology",
        section="7.1 Metric Separation & Holdout Validation Standard",
        text=(
            "Veridian Cloud Systems enforces strict accounting separation: (1) Bookings (TCV) equals total contracted "
            "value signed in a period; (2) New/Expansion/Renewal ARR equals annualized recurring contract value; "
            "(3) Recognized Revenue equals pro-rata earned revenue over active service days; (4) Pipeline Value equals "
            "unweighted open opportunity ACV. Forecast models must be evaluated on chronological holdout quarters using "
            "the exact same calibrated model that generates live projections, reporting WAPE, MAPE, and directional Bias."
        ),
    ),
    KnowledgeChunk(
        chunk_id="FCST-2",
        doc_id="DOC-07",
        policy_ref="POL-FCST-001",
        title="Revenue Forecasting & Holdout Calibration Methodology (Synthetic)",
        category="Forecasting Methodology",
        section="7.2 Forecast Deterioration Root-Cause Attribution",
        text=(
            "When a region exhibits forecast error >15% WAPE or positive over-forecast bias >12% for two consecutive "
            "quarters, RevOps decomposes the variance across three operational drivers: (1) Stage aging and deal "
            "slippage in Negotiation/Proposal, (2) Uncalibrated CRM default stage weights exceeding trailing actual "
            "stage conversion rates, and (3) CRM hygiene inflation from past-due or unverified Commit deals."
        ),
    ),
    # 8. Renewal & Expansion Procedures
    KnowledgeChunk(
        chunk_id="REN-1",
        doc_id="DOC-08",
        policy_ref="POL-REN-001",
        title="Renewals, Expansion Signals & Multi-Department Plays (Synthetic)",
        category="Renewal & Expansion",
        section="8.1 Identifying Unrecorded Enterprise Expansion",
        text=(
            "Customer accounts with Tier 1 ICP fit, active seat utilization >=85%, positive NPS (>=8), and documented "
            "workflow bottlenecks in adjacent departments represent highest-priority expansion targets. GTM Associates "
            "and AEs must map the six buying-committee roles (Economic Buyer, Champion, Technical Evaluator, Department "
            "Lead, Legal/Procurement, End User), log all unrecorded expansion signals into CRM within 5 business days, "
            "and build assumption-transparent workflow ROI cases prior to executive expansion proposals."
        ),
    ),
    # 9. Commercial Onboarding & Ramp
    KnowledgeChunk(
        chunk_id="ONB-1",
        doc_id="DOC-09",
        policy_ref="POL-ONB-001",
        title="Commercial Rep Onboarding & 6-Month Ramp Policy (Synthetic)",
        category="Onboarding & Capacity",
        section="9.1 Standard Productivity Ramp Curve",
        text=(
            "Newly hired Commercial and Mid-Market Account Executives follow a 6-month productivity ramp curve for "
            "headcount and capacity planning: Month 1 = 0% (enablement), Month 2 = 15%, Month 3 = 35%, Month 4 = 60%, "
            "Month 5 = 80%, Month 6+ = 100% fully ramped. Effective selling capacity equals the sum of rep ramp factors. "
            "Consequently, adding new headcount improves long-term steady-state capacity, but does not eliminate acute "
            "Q1 workload imbalances without immediate account redistribution."
        ),
    ),
    # 10. Deal Desk, Finance & Legal Escalation
    KnowledgeChunk(
        chunk_id="ESC-1",
        doc_id="DOC-10",
        policy_ref="POL-Q2C-004",
        title="Deal Desk, Finance & Legal Escalation Procedures (Synthetic)",
        category="Deal Desk Escalation",
        section="10.1 Billing Start-Date Alignment & Legal Redline Rules (POL-LEG-003)",
        text=(
            "Under POL-Q2C-004, contract billing start date must fall within 0 to 5 calendar days of the contract "
            "subscription start date. Any deferred billing start date lagging by more than 5 days requires explicit "
            "Finance Revenue Recognition approval or contract amendment prior to booking. Under POL-LEG-003, non-standard "
            "legal terms—specifically Termination for Convenience clauses (e.g., 30-day termination), uncapped liability, "
            "or custom IP indemnities—require written Legal approval before Deal Desk can release the order."
        ),
    ),
    KnowledgeChunk(
        chunk_id="ESC-2",
        doc_id="DOC-10",
        policy_ref="POL-FIN-005",
        title="Deal Desk, Finance & Legal Escalation Procedures (Synthetic)",
        category="Deal Desk Escalation",
        section="10.2 Payment Terms & Escalation SLAs",
        text=(
            "Standard commercial payment terms are Net 30 annual upfront. Net 45, Net 60, or Net 90 payment schedules "
            "require Finance credit review under POL-FIN-005. P1 Blocked Bookings carry a 6-hour Deal Desk triage SLA "
            "and 24-hour cross-functional Finance/Legal escalation SLA. Every escalation and resolution action must be "
            "persisted in the immutable Audit Log with actor, timestamp, before/after state, and policy justification."
        ),
    ),
    # 11. Data Governance & Security Controls
    KnowledgeChunk(
        chunk_id="GOV-1",
        doc_id="DOC-11",
        policy_ref="POL-GOV-001",
        title="Revenue Data Governance & Analytical Security Controls (Synthetic)",
        category="Data Governance",
        section="11.1 Read-Only SQL Analytics & Prompt-Injection Safeguards",
        text=(
            "Analytical copilot queries execute exclusively against SQLite in PRAGMA query_only=ON read-only mode using "
            "parameterized SELECT statements. Any prompt attempting instruction override, system prompt exfiltration, "
            "arbitrary SQL mutation (DROP, DELETE, UPDATE, INSERT), or unauthorized deal approval bypass is blocked and "
            "logged. Questions outside the supported revenue dataset and policy corpus receive a transparent abstention."
        ),
    ),
    # 12. Fictional Customer Discovery Notes
    KnowledgeChunk(
        chunk_id="DISC-NS-1",
        doc_id="DOC-12",
        policy_ref="DISC-0014",
        title="Customer Discovery Notes — Northstar Capital Group (Synthetic)",
        category="Customer Discovery Notes",
        section="12.1 Credit Research Adoption & Adjacent Department Bottlenecks",
        text=(
            "Account: Northstar Capital Group (ACC-0014, Financial Services, 4,200 employees, $185,000 existing ARR). "
            "Current deployment in Credit Research (Champion: VP Elena Rostova) is at 92% seat utilization (46/50 seats, "
            "NPS 9/10) with a 41% reduction in research memo turnaround time. Discovery interviews with VP Portfolio Ops "
            "Marcus Vance reveal 18 Deal Diligence analysts spend ~9.5 hours/week each manually synthesizing data-room "
            "PDFs and QofE schedules. Separately, 12 Legal & Compliance counsel spend ~7.0 hours/week each extracting "
            "credit-agreement covenants. Managing Director Claire Donovan (Economic Buyer) attended the Q4 Institutional "
            "AI Executive Roundtable on 2026-12-18 and requested a quantified ROI case for multi-department expansion. "
            "Key gap: General Counsel Priya Nair (engagement score 18) has not yet been engaged in technical security review."
        ),
    ),
]
