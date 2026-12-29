# Sources & Assumptions Attribution

This document distinguishes publicly available factual references used to scope requirements and analytical standards from synthetic operational assumptions invented for the fictional company **Veridian Cloud Systems**.

---

## 1. Public Role Descriptions Analyzed (External Factual Sources)

The functional scope and traceability matrix (`REQUIREMENTS_TRACEABILITY.md`) were informed by four publicly listed enterprise revenue and go-to-market job postings:

1. **Cyera — Revenue Operations Analyst**
   - Listing reference: `https://www.comeet.com/jobs/cyera/17.008/revenue-operations-analyst/FF.577`
   - Public themes used: CRM data integrity, RevOps request queue & root-cause analysis, pipeline/bookings/renewals/attainment reporting, forecast accuracy, process documentation, system testing, and workflow automation.
2. **Cyera — Sales Operations Analyst, Commercial**
   - Listing reference: `https://www.comeet.com/jobs/cyera/17.008/sales-operations-analyst-commercial/FF.575-7E.20A`
   - Public themes used: sales roster & org structure, territory & account assignments, lead routing, capacity planning, hiring & ramp trackers, weekly commercial reporting, and revenue calculation accuracy.
3. **Harvey — Deal Operations Analyst**
   - Listing references: `https://jobs.ashbyhq.com/harvey/543f6981-bd10-4a81-9b5b-7be2582dbf59` and `https://www.harvey.ai/company/careers/543f6981-bd10-4a81-9b5b-7be2582dbf59`
   - Public themes used: quote-to-cash execution, sales order validation, contract & pricing compliance, approval workflows, Deal Ops queue triage, booking/billing readiness, UAT, and Sales/Finance/Legal coordination.
4. **Hebbia — GTM Associate**
   - Listing reference: `https://jobs.ashbyhq.com/hebbia-ai/dbf22dda-8706-4f44-b48c-7f9e17a92aee/application`
   - Public themes used: enterprise account intelligence, outbound/inbound pipeline, event follow-up, stakeholder mapping, post-sales workflow discovery, customer feedback synthesis, multi-department expansion, and CRM hygiene.

*Note: No proprietary internal documents, private metrics, branding, or confidential processes of any company were accessed or simulated.*

---

## 2. Standard Analytical & Accounting Conventions (External General Knowledge)

- **SaaS Revenue Accounting Separation**: Industry-standard distinction among ARR (annualized recurring run-rate), Bookings (new/expansion/renewal contracted commitments), TCV (total multi-year contract value), Recognized Revenue (ASC 606 pro-rata delivery over service term), and Open Pipeline.
- **Forecast Error Metrics**: Standard statistical definitions of WAPE (Weighted Absolute Percentage Error), MAPE, MAE, and directional forecast bias.
- **Information Retrieval**: Standard BM25 lexical weighting (Robertson & Zaragoza) and Latent Semantic Analysis (TF-IDF + TruncatedSVD cosine similarity).

---

## 3. Synthetic Operational Assumptions (Fictional Veridian Cloud Systems)

The following policies, thresholds, and dataset mechanics are explicitly **synthetic** constructs created for demonstration and reproducibility:

- **Fictional Company**: Veridian Cloud Systems (`@veridian-synthetic.example`, `*.synthetic.example` domains). All 2,000 accounts, 8,000 contacts, 75 employees, and 5,000 opportunities are programmatically generated (`seed=202604`).
- **Synthetic Policy Matrix**:
  - `POL-DISC-002`: Commercial/Mid-Market discount approval thresholds (`<=15%` AE, `15.1–20%` RSM, `20.1–25%` VP Sales/Deal Desk, `>25%` Finance Director); Enterprise cap `18%`.
  - `POL-Q2C-001` & `POL-Q2C-004`: `$1.00` three-way ARR tolerance; `0–5` day billing start-date alignment window.
  - `POL-LEG-003` & `POL-FIN-005`: Legal review for non-standard termination clauses; Finance review for payment terms beyond Net 30.
  - `POL-TER-001` & `POL-ONB-001`: Policy account targets per fully ramped rep (`22` Enterprise, `30` Mid-Market, `38` Commercial), `125%` overload threshold, and 6-month ramp weights (`0%, 15%, 35%, 60%, 80%, 100%`).
- **Illustrative Capacity Elasticity & Workflow ROI**: Simulator win-rate recovery (`65%` realization of empirical gap) and AI workflow ROI calculator outputs are transparent, user-adjustable modeling assumptions rather than empirical causal estimates.
