# Requirements Traceability Matrix

This document maps publicly listed responsibilities from four target enterprise revenue and go-to-market roles to specific implemented capabilities, end-to-end demonstration scenarios, and automated/manual acceptance tests in **Revenue Intelligence**.

> **Independence Notice:** This is an independent portfolio proof of concept built exclusively on synthetic data and fictional commercial policies. It is not affiliated with, endorsed by, or modeled on proprietary internal systems or confidential processes of Cyera, Harvey, Hebbia, or any other employer.

---

## Target Roles Analyzed

| Role ID | Company (Public Job Posting) | Role Title | Reference URL | Primary Platform Modules |
|---|---|---|---|---|
| **R1** | Cyera | Revenue Operations Analyst | https://www.comeet.com/jobs/cyera/17.008/revenue-operations-analyst/FF.577 | Modules A, B, F, G |
| **R2** | Cyera | Sales Operations Analyst, Commercial | https://www.comeet.com/jobs/cyera/17.008/sales-operations-analyst-commercial/FF.575-7E.20A | Modules A, C, F, G |
| **R3** | Harvey | Deal Operations Analyst | https://jobs.ashbyhq.com/harvey/543f6981-bd10-4a81-9b5b-7be2582dbf59 (alt: https://www.harvey.ai/company/careers/543f6981-bd10-4a81-9b5b-7be2582dbf59) | Modules A, D, G |
| **R4** | Hebbia | GTM Associate | https://jobs.ashbyhq.com/hebbia-ai/dbf22dda-8706-4f44-b48c-7f9e17a92aee/application | Modules A, E, G |

---

## Detailed Traceability Matrix

### R1 — Revenue Operations Analyst

| Req ID | Job Responsibility | Application Feature / Endpoint | Demonstration Scenario | Acceptance Test |
|---|---|---|---|---|
| **R1.1** | CRM administration and data integrity monitoring (duplicate detection, missing fields, stage validation, ownership conflicts) | **Module B (`/api/revops/data-quality`, `/api/revops/records/{type}/{id}/correct`)**: Automated rule engine surfacing duplicate accounts, missing required CRM fields, stale deals, invalid stage transitions, and conflicting account/opportunity ownership with controlled mutation and audit logging. | **Scenario 1** (Revenue forecast deterioration — CRM hygiene impact on Northeast region) | `test_revops_data_quality_rules`, `test_controlled_crm_correction_creates_audit_log` |
| **R1.2** | Revenue operations request queue management, SLA tracking, and root-cause categorization | **Module B (`/api/revops/queue`, `/api/revops/queue/{id}/resolve`)**: Filterable operational ticket queue with severity, SLA breach status, root-cause taxonomy, suggested deterministic resolution steps, and full intake-to-resolution workflow. | **Scenario 1** & RevOps end-to-end queue resolution workflow | `test_revops_queue_lifecycle_and_sla` |
| **R1.3** | Pipeline, bookings, renewals, quota attainment, and executive reporting | **Module A (`/api/executive/overview`, `/api/executive/export`)**: Executive dashboard separating ARR, Bookings, Pipeline Value, Renewals, Expansion, Quota Attainment, Win Rate, Sales Cycle, and Exception Rates with explicit metric definitions, segment/territory/period filters, and CSV export. | All Scenarios (Executive landing & drill-down) | `test_executive_metrics_strict_definitions`, `test_executive_csv_export` |
| **R1.4** | Forecast accuracy analysis and root-cause diagnosis | **Module F (`/api/forecasting/overview`, `/api/forecasting/diagnostics`)**: Holdout-validated weighted pipeline & stage-conversion forecasting, forecast vs. actual bookings comparison, WAPE/MAPE/bias calculation, and region-level forecast deterioration root-cause attribution. | **Scenario 1** (Northeast forecast deterioration) | `test_forecast_holdout_matches_displayed_model`, `test_scenario1_northeast_forecast_deterioration` |
| **R1.5** | Process documentation, system testing, and AI-assisted operational automation | **Module G (`/api/copilot/query`) & Module H (`/api/methodology`)**: Hybrid BM25 + local TF-IDF/SVD vector RAG over synthetic RevOps/CRM standards, SQL analytical query engine with safety guardrails, transparent deterministic vs. LLM disclosure, and full UAT/test documentation (`TEST_REPORT.md`). | All Scenarios via Operations Copilot queries | `test_rag_citations_and_abstention`, `test_prompt_injection_and_sql_safety` |

---

### R2 — Sales Operations Analyst, Commercial

| Req ID | Job Responsibility | Application Feature / Endpoint | Demonstration Scenario | Acceptance Test |
|---|---|---|---|---|
| **R2.1** | Sales rosters, organizational structure, territory assignments, and account ownership | **Module C (`/api/salesops/roster`, `/api/salesops/territories`)**: Full commercial and enterprise rep roster with manager hierarchy, role, tenure, quota, assigned territory, account count, and active pipeline load. | **Scenario 2** (Commercial territory imbalance) | `test_salesops_roster_and_territory_totals` |
| **R2.2** | Lead routing rules and routing exception detection | **Module C (`/api/salesops/lead-routing`)**: Deterministic territory/segment/round-robin routing policy inspector paired with live detection of misrouted leads, unassigned leads, and SLA breaches. | **Scenario 2** & lead routing exception inspection | `test_lead_routing_exception_detection` |
| **R2.3** | Headcount, hiring plans, and representative ramp trackers | **Module C (`/api/salesops/headcount`)**: Open requisitions, backfill tracking, planned start dates, ramp curves (Month 1–6 productivity weights), and effective selling capacity vs. nominal headcount. | **Scenario 2** (Evaluating new headcount + ramp impact) | `test_headcount_ramp_effective_capacity` |
| **R2.4** | Capacity modeling and territory redistribution simulation | **Module C (`/api/salesops/simulate`)**: Interactive Territory Redistribution & Capacity Simulator adjusting rep headcount, account transfers, and ramp assumptions to recompute accounts/rep, pipeline load, quota capacity, and expected bookings with transparent formula disclosure. | **Scenario 2** (Redistributing overloaded Commercial Central territory) | `test_territory_simulator_recalculation_and_constraints`, `test_scenario2_commercial_territory_imbalance` |
| **R2.5** | Weekly commercial reporting and revenue calculation accuracy | **Module A (`/api/executive/weekly-commercial`) & Module C**: Weekly pipeline movement, forecast pacing, quota attainment, and verified reconciliation between opportunity bookings, quotes, and ARR. | **Scenario 2** & Executive Weekly Commercial view | `test_weekly_commercial_metrics_reconcile` |

---

### R3 — Deal Operations Analyst

| Req ID | Job Responsibility | Application Feature / Endpoint | Demonstration Scenario | Acceptance Test |
|---|---|---|---|---|
| **R3.1** | Quote-to-cash execution and sales order validation | **Module D (`/api/dealops/deals`, `/api/dealops/deals/{id}`)**: Side-by-side comparison of CRM Opportunity, CPQ Quote, and Contract/Subscription records checking ACV/ARR math, seat/unit pricing, term length, and billing start dates. | **Scenario 3** (Incorrect commercial booking — Apex Meridian Logistics) | `test_dealops_discrepancy_detection`, `test_scenario3_incorrect_commercial_booking` |
| **R3.2** | Contract and pricing discrepancy checks and approval workflows | **Module D (`/api/dealops/deals/{id}/validate`) & Module G**: Explicit deterministic rule engine checking discount thresholds, non-standard payment/termination terms, billing date alignment, and required Finance/Legal/VP approvals backed by cited policy documents. | **Scenario 3** (Unauthorized discount + mismatched billing start date + missing Finance/Legal sign-off) | `test_deterministic_approval_matrix_never_ai_override` |
| **R3.3** | Deal operations request queue and Sales/Finance/Legal escalation | **Module D (`/api/dealops/queue`, `/api/dealops/deals/{id}/escalate`, `/api/dealops/deals/{id}/resolve`)**: Triage queue for blocked deals, structured escalation to Finance/Legal with reason codes, controlled exception resolution, and immutable approval/audit trail. | **Scenario 3** (End-to-end remediation from Blocked to Ready for Booking) | `test_dealops_controlled_resolution_recalculates_readiness` |
| **R3.4** | Booking and billing readiness assessment | **Module D**: Explicit multi-gate readiness checklist (Opportunity-Quote match, Quote-Contract match, Discount policy compliance, Billing date validity, Required approvals complete) producing deterministic `READY`, `BLOCKED`, or `ESCALATED` status. | **Scenario 3** | `test_booking_readiness_gates_enforced` |
| **R3.5** | Requirements documentation and User Acceptance Testing (UAT) | `REQUIREMENTS_TRACEABILITY.md`, `ARCHITECTURE.md`, `TEST_REPORT.md`, and deterministic UAT test suite covering happy paths and failed validation rejections. | All Scenarios & UAT verification | `test_negative_validation_blocks_unauthorized_booking` |

---

### R4 — GTM Associate

| Req ID | Job Responsibility | Application Feature / Endpoint | Demonstration Scenario | Acceptance Test |
|---|---|---|---|---|
| **R4.1** | Enterprise account intelligence, ICP alignment, and explainable prioritization | **Module E (`/api/gtm/accounts`, `/api/gtm/accounts/{id}`)**: Account intelligence hub scoring accounts transparently across Firmographic ICP fit, Product Adoption/Usage, Executive Engagement, and Expansion Readiness with full factor breakdown. | **Scenario 4** (Enterprise account expansion — Northstar Capital Group) | `test_gtm_account_scoring_explainable_and_reproducible` |
| **R4.2** | Stakeholder and decision-maker mapping | **Module E (`/api/gtm/accounts/{id}`)**: Structured buying-committee map covering Economic Buyers, Champions, Technical Evaluators, Department Leads, engagement recency, and coverage gaps. | **Scenario 4** (Mapping Legal, Research, and Portfolio Ops stakeholders) | `test_stakeholder_map_and_coverage_gaps` |
| **R4.3** | Outbound/inbound pipeline generation and event-driven follow-up prioritization | **Module E (`/api/gtm/events`, `/api/gtm/pipeline`)**: Event and campaign engagement tracker linking conferences, executive roundtables, and inbound inquiries to target accounts with prioritized follow-up queues. | **Scenario 4** & Event-driven pipeline workspace | `test_event_followup_prioritization` |
| **R4.4** | Post-sales workflow analysis, customer feedback, and department-level expansion signals | **Module E (`/api/gtm/accounts/{id}`) & Module G**: Synthesized discovery notes, workflow bottleneck records, product feedback themes, and unrecorded multi-department expansion signals linked to CRM records. | **Scenario 4** (Identifying Research & Due Diligence workflow bottlenecks) | `test_expansion_signals_and_feedback_linkage` |
| **R4.5** | Illustrative AI workflow ROI modeling and CRM hygiene | **Module E (`/api/gtm/accounts/{id}/roi`)**: Transparent, assumption-driven workflow ROI calculator (hours saved per analyst, fully loaded hourly rate, team headcount, adoption ramp, net payback period, 12-month ROI) clearly labeled as illustrative and backed by account discovery records, plus CRM hygiene flags. | **Scenario 4** (Interactive workflow ROI + justified expansion plan) | `test_workflow_roi_calculation_accuracy`, `test_scenario4_enterprise_account_expansion` |

---

## Mandatory End-to-End Scenarios Summary

| Scenario | Primary Roles Demonstrated | Fictional Anchor Entity | Core Quantitative Finding & Action |
|---|---|---|---|
| **Scenario 1: Revenue Forecast Deterioration** | R1 (RevOps), R2 (Sales Ops) | **Northeast Enterprise** territory | Forecast accuracy deteriorated over the last 2 quarters due to (a) elevated stage aging in Negotiation/Proposal, (b) inflated stage probabilities relative to actual conversion, and (c) CRM hygiene defects (stale close dates & unverified amounts). Quantifies error attribution and generates a corrective forecast hygiene plan. |
| **Scenario 2: Commercial Territory Imbalance** | R2 (Sales Ops), R1 (RevOps) | **Commercial Central** territory | Active accounts per rep and pipeline workload exceed policy selling capacity thresholds while neighboring Commercial territories hold slack capacity. Simulator evaluates redistributing accounts and adding ramped headcount, quantifying capacity utilization, expected bookings lift, and remaining ramp lag constraints. |
| **Scenario 3: Incorrect Commercial Booking** | R3 (Deal Ops), R1 (RevOps) | **Apex Meridian Logistics** (`OPP-1042` / `QTE-1042` / `CTR-1042`) | Order fails booking readiness due to (1) 28% discount exceeding 20% commercial threshold without Finance approval, (2) 15-day billing start-date mismatch between quote and contract, and (3) \$18,000 ARR discrepancy between CRM opportunity and signed order. Policies retrieved via RAG; controlled remediation updates readiness to `READY` with full audit history. |
| **Scenario 4: Enterprise Account Expansion** | R4 (GTM Associate), R1 (RevOps) | **Northstar Capital Group** (`ACC-0014`) | High-ICP financial services customer currently deployed in 1 department (Credit Research, 92% seat utilization) with documented workflow bottlenecks in Deal Diligence & Legal Review, recent executive event attendance, and unrecorded expansion signals. Maps stakeholders, models illustrative AI workflow ROI, and recommends a staged multi-department expansion play. |
