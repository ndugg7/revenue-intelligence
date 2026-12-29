# Analytical Methodology

This document describes the financial definitions, forecasting validation design, territory capacity simulator, account prioritization rubric, illustrative workflow ROI model, hybrid RAG architecture, and security controls used in **Revenue Intelligence**.

---

## 1. Strict Financial & Revenue Metric Separation

To prevent common RevOps reporting errors, five financial concepts are explicitly separated in both SQL queries and UI labels:

1. **Active Installed ARR**: `SUM(accounts.current_arr)` for active customers. Measures current recurring subscription base.
2. **Period ARR Bookings**: `SUM(opportunities.acv_arr)` for `Closed Won` opportunities in a period, segmented into New Business, Expansion, and Renewal ARR.
3. **Total Contract Value (TCV) Bookings**: `SUM(opportunities.tcv_bookings)` = `acv_arr × (term_months / 12)`. Captures multi-year commitment value without inflating ARR.
4. **Recognized Revenue (2026 YTD)**: Pro-rata earned revenue across active service days in calendar year 2026 (`acv_arr × active_days / 365`).
5. **Open Pipeline Value (Unweighted)**: `SUM(opportunities.acv_arr)` for open opportunities, distinct from probability-weighted forecast projections.

---

## 2. Holdout-Validated Forecasting vs. What-If Simulations

### Forecasting Model
- **Method**: *EWMA Territory Realization-Calibrated Weighted Pipeline Forecast*.
- For each territory `i` and target quarter `Q_t`, the model computes an exponentially weighted moving average (`alpha = 0.65`) of strictly past historical realization ratios (`actual_bookings_arr / submitted_forecast_arr` for quarters `< Q_t`), shrunk gently toward `1.0` (`shrink_w = min(0.85, n / (n + 1))`) to prevent overfitting on small sample counts.
- **No Lookahead Leakage**: Holdout predictions for `2025-Q3` through `2026-Q4` (6 quarters × 12 territories = 72 territory-quarter observations) use strictly prior quarters for calibration.
- **Same Model Evaluated and Deployed**: The exact realization factors and hygiene-adjusted pipeline weights evaluated on the chronological holdout period produce the live forward `2027-Q1` projection.
- **Accuracy Metrics Reported**:
  - `WAPE (%) = SUM(|Forecast - Actual|) / SUM(Actual) × 100`
  - `MAPE (%) = MEAN(|Forecast - Actual| / Actual) × 100`
  - `Bias (%) = (SUM(Forecast) - SUM(Actual)) / SUM(Actual) × 100` (positive = over-forecasting)
  - `MAE ($)` = mean absolute dollar error per territory-quarter

### Strict Separation of What-If Simulations
- Both the **Forecasting What-If Sensitivity Tool** (`/api/forecasting/what-if`) and the **Territory Redistribution Simulator** (`/api/salesops/simulate`) are explicitly tagged `WHAT_IF_SCENARIO_SIMULATION` and never reuse empirical holdout accuracy metrics as if they validated hypothetical scenarios.

---

## 3. Territory Capacity & Redistribution Simulator

- **Effective Ramped Reps**: Sum of active AE ramp factors under the standard 6-month ramp schedule (`M1=0%`, `M2=15%`, `M3=35%`, `M4=60%`, `M5=80%`, `M6+=100%`, policy `POL-ONB-001`).
- **Capacity Utilization**: `(Active Accounts / Effective Ramped Reps) / Policy Target Accounts per Rep × 100`. Territories exceeding `125%` are flagged `Overloaded`; territories below `80%` hold `Slack Capacity`.
- **Expected Quarterly Bookings Lift**:
  1. **Win-rate recovery**: Applies a conservative `65%` realization factor to the empirical trailing 2-quarter win-rate gap measured between the overloaded source territory and the balanced peer target, scaled by the fraction of overload resolved.
  2. **Incremental hire capacity**: Applies average ramp productivity across the selected evaluation horizon (`Q+1` vs. steady state) multiplied by per-rep quarterly quota at `85%` conservative attainment.
- **Horizon Constraint Transparency**: Explicitly surfaces near-term `Q+1` ramp lag when relying solely on new hires without account redistribution.

---

## 4. Deterministic Deal Operations Validation Engine

Every deal in Module D is evaluated against **five explicit deterministic gates**:
1. **Gate 1 (`POL-Q2C-001`)**: CRM Opportunity ARR & Term match CPQ Quote (`±$1.00` tolerance).
2. **Gate 2 (`POL-Q2C-001`)**: CPQ Quote ARR & Term match Signed Contract (`±$1.00` tolerance).
3. **Gate 3 (`POL-DISC-002` / `POL-FIN-005`)**: Discount within segment threshold (`<=20%` Commercial/Mid-Market, `<=18%` Enterprise) and Net 30 payment terms, OR documented Finance approval.
4. **Gate 4 (`POL-Q2C-004`)**: Contract billing start date within `0–5` calendar days of subscription start date, OR documented Finance Revenue Recognition approval.
5. **Gate 5 (`POL-LEG-003`)**: Standard commercial termination/legal terms, OR documented Legal sign-off.

A deal transitions to `READY` only when `5/5` gates pass. Automated text or AI outputs are prohibited from overriding failed gates.

---

## 5. Explainable Enterprise GTM Scoring & Illustrative Workflow ROI

- **100-Point Account Priority Score**:
  - Firmographic ICP Fit (`0–25`): Tier 1 = 25, Tier 2 = 16, Tier 3 = 8
  - Product Adoption & Utilization (`0–25`): Active seat utilization + NPS bonus
  - Executive & Event Engagement (`0–25`): Peak contact engagement + Economic Buyer/Champion engagement + pending executive event follow-ups
  - Expansion Signals & Workflow Bottlenecks (`0–25`): Signal volume, unrecorded CRM signals, estimated expansion ARR, and documented weekly manual hours
- **Illustrative AI Workflow ROI Formula** (explicitly non-guaranteed):
  - `Gross Annual Hours = target_users × hours_saved_per_user_weekly × working_weeks_per_year`
  - `Realized Annual Value = Gross Annual Hours × (adoption_rate_pct / 100) × loaded_hourly_rate_usd`
  - `Year-1 Net Value = Realized Annual Value - (proposed_expansion_acv_usd + implementation_cost_usd)`
  - `Payback (Months) = Year-1 Total Investment / (Realized Annual Value / 12)`

---

## 6. Local Hybrid RAG & Analytical Security Controls

- **Hybrid Retrieval**: Combines pure-Python **BM25** (`k1=1.5`, `b=0.75`) lexical scoring with local **TF-IDF (unigrams + bigrams) -> TruncatedSVD** L2-normalized cosine similarity (`0.58 × norm_BM25 + 0.42 × cosine_sim`).
- **Execution Disclosure**: `LIVE_LLM_ENABLED=false` by default. The Operations Copilot transparently discloses `DETERMINISTIC_HYBRID_RAG_AND_SQL` mode, prints the exact read-only SQL query executed, cites retrieved policy documents/sections/scores, blocks prompt-injection and SQL mutation attempts, and honestly abstains on out-of-domain queries.
