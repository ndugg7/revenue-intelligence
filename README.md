# Revenue Intelligence

An independently developed, full-stack enterprise **Revenue Intelligence** prototype demonstrating end-to-end capabilities across **Revenue Operations (RevOps)**, **Commercial Sales Operations**, **Deal Operations (Quote-to-Cash)**, and **Enterprise Go-to-Market (GTM) Account Intelligence**.

> **Independent Proof-of-Concept Notice:** All accounts, personnel, opportunities, quotes, contracts, customer discovery notes, and commercial policies belong to the fictional company **Veridian Cloud Systems** and are generated deterministically from synthetic data (`seed=202604`). This project is not affiliated with, endorsed by, or modeled on proprietary internal systems or confidential data of any employer.

---

## Core Capabilities

1. **Executive Revenue Overview (Module A)** — Strict accounting separation across Active Installed ARR, Period ARR Bookings (New/Expansion/Renewal), Multi-Year TCV Bookings, Pro-Rata YTD Recognized Revenue, Unweighted Open Pipeline, Pipeline Coverage, Win Rate, Sales Cycle, Quota Attainment, Forecast Variance, and Operational Exception Rate, with inline SQL definitions, filters, and CSV export.
2. **Revenue Operations Workspace (Module B)** — Automated CRM hygiene checks (duplicate accounts, conflicting dual ownership, missing required fields, past-due/stalled opportunities, unverified Economic Buyers), operational ticket queue with SLA tracking and root-cause taxonomy, controlled CRM remediation mutations, and immutable before/after audit logging.
3. **Commercial Sales Operations (Module C)** — Sales rep roster with 6-month ramp curves, territory account and pipeline capacity monitoring, deterministic lead routing rules and misrouting remediation, hiring plan tracker, and an interactive **Territory Redistribution & Capacity Simulator**.
4. **Deal Operations & Quote-to-Cash Desk (Module D)** — Side-by-side Opportunity, CPQ Quote, and Contract reconciliation governed by a deterministic 5-gate validation engine (`POL-Q2C-001`, `POL-DISC-002`, `POL-Q2C-004`, `POL-LEG-003`, `POL-FIN-005`). Supports Finance/Legal escalation, controlled exception resolution, policy RAG citations, and immutable approval history. AI text cannot override a failed validation gate.
5. **Enterprise GTM & Account Intelligence (Module E)** — Explainable 100-point account prioritization rubric, 6-role buying-committee stakeholder maps with coverage-gap detection, unrecorded department expansion signals, customer workflow bottlenecks, event-driven follow-up queue, and an assumption-transparent **Illustrative AI Workflow ROI Calculator**.
6. **Forecasting & Scenario Analytics (Module F)** — Expanding chronological holdout evaluation (6 quarters, 72 territory-quarter observations) of the exact **EWMA Territory Realization-Calibrated Weighted Pipeline** model deployed for live 2027-Q1 projections, regional forecast deterioration diagnostics, and explicitly separated What-If sensitivity simulations.
7. **Operations Copilot & Hybrid RAG (Module G)** — Local hybrid retrieval combining **BM25** lexical search and **TF-IDF + TruncatedSVD** dense cosine similarity over a 12-document synthetic commercial policy corpus, paired with parameterized read-only SQLite analytics (`PRAGMA query_only = ON`), prompt-injection blocking, and honest out-of-domain abstention. Requires **no external API keys**.
8. **Methodology & Validation Evidence (Module H)** — Live dataset validation checks, metric formulas, model disclosures, security controls, and documented limitations.

---

## Concise Demonstration Guide (Four End-to-End Scenarios)

All four scenarios are accessible directly from the top scenario strip on the landing page or the left sidebar under **Guided Scenarios**:

### Scenario 1 — Revenue Forecast Deterioration (`Northeast Enterprise`)
1. Click **1. NE Forecast Miss** (opens **Forecasting & Scenarios -> Regional Forecast Deterioration**).
2. Compare Northeast Enterprise's baseline accuracy (2025-Q1–2026-Q2) against its sharp 2026-Q3–Q4 deterioration (WAPE and upward over-forecast bias).
3. Inspect the SQL-attributed weighted pipeline overstatement across CRM hygiene inflation (past-due/incomplete Commit deals), stalled late-stage aging (>45 days vs. peer benchmark), and uncalibrated stage conversion weights.
4. Review the quantified 4-step corrective plan or open **Revenue Operations** to scrub flagged opportunities with auditable history.

### Scenario 2 — Commercial Territory Imbalance (`Commercial Central`)
1. Click **2. Territory Imbalance** (opens **Commercial Sales Ops -> Territory Redistribution Simulator**).
2. Inspect `Commercial Central`, operating at ~180%+ of the 38-account policy cap (`POL-TER-001`) with elevated lead SLA breaches, alongside slack capacity in `Commercial South` and `Commercial West`.
3. Adjust **Accounts to Transfer** (e.g., 45 accounts), **Additional Planned AE Hires** (e.g., +2), **Ramp Duration** (6 months), and **Evaluation Horizon** (`Q+1` vs. steady state).
4. Observe recalculated utilization, projected quarterly bookings lift, documented elasticity assumptions, and remaining near-term Q+1 ramp lag constraints.

### Scenario 3 — Incorrect Commercial Booking (`Apex Meridian Logistics` — `OPP-1042`)
1. Click **3. Blocked Deal OPP-1042** (opens **Deal Operations** with `OPP-1042` selected).
2. Review the side-by-side CRM vs. CPQ vs. Contract comparison revealing four planted blockers: `$18,000` ARR mismatch (`$162K` opp vs. `$144K` quote/contract), unauthorized `28.0%` discount (>20% threshold), 15-day billing start-date lag, and a non-standard 30-day termination for convenience clause.
3. Verify that attempting **Finalize Booking** while `BLOCKED` is rejected by the deterministic gate engine.
4. Execute **Escalate to Fin & Legal**, **Sync CRM ARR**, **Align Billing Date**, **Record Finance Approval**, and **Record Legal Approval**. Observe readiness deterministically recalculate to **READY (5/5 gates)**, then **Finalize Booking** to persist `BOOKED` status and full audit trail.

### Scenario 4 — Enterprise Account Expansion (`Northstar Capital Group` — `ACC-0014`)
1. Click **4. Northstar Expansion** (opens **Enterprise GTM** with `ACC-0014` selected).
2. Inspect the explainable priority score, 92% active seat utilization (`46/50` in Credit Research, NPS 9), 6-person buying committee (highlighting the unengaged General Counsel coverage gap), 3 unrecorded department expansion signals (`$310,000` total est. ARR), and Q4 Executive Roundtable follow-ups.
3. Adjust the **Illustrative AI Workflow ROI Calculator** parameters (30 analysts/counsel across Deal Diligence & Legal, 5.5 hrs/wk reclaimed, `$145/hr`, 75% adoption) to review Year-1 Net Value, ROI %, and Payback Months alongside the structured multi-department expansion plan.

---

## Local Development & Docker

### Quick Run (Single Multi-Stage Docker Container)
```bash
docker build -t revenue-intelligence .
docker run -p 8000:8000 revenue-intelligence
```
Open `http://localhost:8000` (API health check at `http://localhost:8000/api/health`).

### Local Backend & Frontend
```bash
# Backend (Python 3.12+)
cd backend
python -m venv .venv
# Activate venv, then:
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (Node 20+)
cd frontend
npm install
npm run dev
```

### Automated Test Suite
```bash
cd backend
pytest -v
```

---

## Documentation Suite

- [ARCHITECTURE.md](./ARCHITECTURE.md) — System design, data flow, single-origin Docker deployment, and security architecture
- [DATA_DICTIONARY.md](./DATA_DICTIONARY.md) — Normalized 17-table relational schema and field definitions
- [METHODOLOGY.md](./METHODOLOGY.md) — Metric accounting rules, holdout forecasting, account scoring, workflow ROI, and hybrid RAG
- [REQUIREMENTS_TRACEABILITY.md](./REQUIREMENTS_TRACEABILITY.md) — Mapping of job responsibilities to features, scenarios, and acceptance tests
- [SOURCES.md](./SOURCES.md) — Public sources vs. synthetic operational assumptions
- [LIMITATIONS.md](./LIMITATIONS.md) — Explicit analytical, operational, and infrastructure limitations
- [TEST_REPORT.md](./TEST_REPORT.md) — Automated verification, negative UAT, browser tests, and skeptical business review
