# Test & Quality Verification Report

This report documents automated unit/integration tests, dataset validation, negative User Acceptance Testing (UAT), desktop/mobile browser verification, and an independent skeptical business-user review conducted prior to deployment.

---

## 1. Synthetic Dataset Integrity Validation (`11 / 11 PASSED`)

Executed via `app/validator.py` against deterministic `seed=202604`:

| Check | Status | Measured Evidence |
|---|---|---|
| Foreign Key Integrity | **PASS** | `0` foreign key violations across all 17 relational tables (`PRAGMA foreign_keys=ON`) |
| Table Population Targets | **PASS** | `2,000` accounts, `8,000` contacts, `5,000` opportunities, `16,289` stage history rows, `1,500` leads, `1,000` quotes, `800` contracts, `400` approval exceptions, `500` ops requests, `300` feedback, `200` expansion signals, `600` campaign engagements, `96` quarterly forecasts, `12` hiring plans |
| Synthetic Labeling | **PASS** | `0` unlabeled non-synthetic accounts or opportunities |
| Date Consistency | **PASS** | `0` contracts with `end_date <= start_date`; `0` closed opportunities with `close_date < created_date` |
| Quote Financial Arithmetic | **PASS** | `0` quotes with `net_arr` or `tcv_amount` arithmetic mismatch |
| Bookings Aggregate Reconciliation | **PASS** | Exact `$0.00` variance between `SUM(opportunities.acv_arr WHERE stage='Closed Won')` and `SUM(quarterly_forecasts.actual_bookings_arr)` |
| Planted Operational Defects | **PASS** | `28` duplicates, `36` ownership conflicts, `64` missing-field accounts, `98` misrouted leads, `108` stalled opportunities |
| Scenario 1 Anchor | **PASS** | Northeast Enterprise 2026-Q3–Q4 WAPE deteriorated `+23.04 pp` (`3.81% -> 26.85%`) with `+26.85%` over-forecast bias |
| Scenario 2 Anchor | **PASS** | Commercial Central `183` active accounts / `2.60` effective reps = `70.4` accts/rep (`185.3%` utilization vs. `38` policy cap) |
| Scenario 3 Anchor | **PASS** | `OPP-1042` (`$162,000`) vs. `QTE-1042` (`$144,000`, `28.0%` disc) & `CTR-1042` (`billing_start_date=2027-01-16`, `30-Day Convenience`) |
| Scenario 4 Anchor | **PASS** | `ACC-0014` (`Northstar Capital Group`) `$185,000` current ARR, `46/50` active seats (`92%`), `3` unrecorded expansion signals (`$310,000`) |

---

## 2. Automated Backend Suite (`pytest`: `13 / 13 PASSED`)

Command: `pytest -v` in `backend/`

| Test Suite | Test Name | Result | Coverage |
|---|---|---|---|
| `test_dataset_integrity.py` | `test_dataset_validation_all_checks_pass` | **PASS** | All 11 relational, date, arithmetic, and reconciliation checks |
| `test_dataset_integrity.py` | `test_health_endpoint` | **PASS** | `/api/health` readiness, validation status, `live_llm_enabled=false` |
| `test_dataset_integrity.py` | `test_executive_metrics_strict_separation_and_export` | **PASS** | ARR vs. TCV vs. Recognized Revenue separation, New+Exp+Ren sum, CSV export |
| `test_dataset_integrity.py` | `test_forecast_holdout_evaluates_same_model_as_live` | **PASS** | 72 holdout observations, same calibrated model deployed to 2027-Q1, separated What-If |
| `test_four_scenarios.py` | `test_scenario1_northeast_forecast_deterioration` | **PASS** | WAPE/bias degradation, aging multiple (`1.75x`), win-rate drop (`42.0% -> 30.6%`), exact 3-driver attribution sum |
| `test_four_scenarios.py` | `test_scenario2_commercial_territory_imbalance` | **PASS** | Commercial Central overload (`185.3%`), Commercial South slack (`67.4%`), simulator recalculation & ramp constraints |
| `test_four_scenarios.py` | `test_scenario3_incorrect_commercial_booking_end_to_end` | **PASS** | Initial `BLOCKED` (`1/5`), negative UAT rejection (`HTTP 400`) on premature booking, Finance/Legal escalation, controlled remediation -> `READY` (`5/5`) -> `BOOKED` + audit trail |
| `test_four_scenarios.py` | `test_scenario4_enterprise_account_expansion` | **PASS** | `ACC-0014` priority score (`100/100`), stakeholder gap (`Priya Nair`, `18/100`), `$310K` unrecorded signals, exact ROI math (`$861.3K` value, `192.0%` ROI, `4.1` mo payback) |
| `test_modules_and_security.py` | `test_readonly_sql_blocks_mutations` | **PASS** | Read-only SQLite rejects `DELETE`, `DROP`, `UPDATE`, `INSERT`, and multi-statement SQL injection |
| `test_modules_and_security.py` | `test_revops_data_quality_and_controlled_correction` | **PASS** | Ownership conflict remediation + immutable audit log + ticket resolution lifecycle |
| `test_modules_and_security.py` | `test_salesops_roster_lead_routing_and_headcount` | **PASS** | 54 active AEs, ramping tracker, misrouted lead fix + audit log |
| `test_modules_and_security.py` | `test_copilot_rag_citations_abstention_and_prompt_injection` | **PASS** | Live SQL + RAG citations, `POL-DISC-002` lookup, out-of-domain `ABSTAINED`, prompt injection & bypass `BLOCKED_SECURITY` |
| `test_modules_and_security.py` | `test_admin_reset_synthetic_snapshot_restore` | **PASS** | Low-memory WAL-checkpointed snapshot restore returns mutated `OPP-1042` cleanly to baseline `BLOCKED` |

---

## 3. Frontend Build & Browser QA Verification

- **TypeScript & Vite Production Build**: `tsc -b && vite build` passed with `0` TypeScript errors.
- **Desktop (`1440×900`) Interactive Verification**:
  - Zero console errors across all 8 modules.
  - Verified Period and Segment dropdown filters on Executive Overview dynamically recalculate all KPI cards and territory tables.
  - Verified Scenarios 1, 2, 3, and 4 end-to-end, including interactive simulator slider recalculation, negative DealOps booking rejection (`HTTP 400`), full 5-gate remediation of `OPP-1042` to `BOOKED`, `Reset Synthetic DB`, Operations Copilot SQL + RAG citations + `ABSTAINED` + `BLOCKED_SECURITY`, and Methodology `11/11 PASSED`.
- **Mobile (`390×844`) Verification**:
  - Verified single-column stacking, zero horizontal page overflow (`374.67px` body width; wide tables scroll inside dedicated `.table-wrap` containers), and responsive slide-out navigation drawer.
- **UI & Resilience Fixes Applied**:
  - Consolidated Deal Desk Validation Queue `Quote ARR` and `Discount` into a stacked `ARR / Disc` column with widened left column grid (`minmax(370px, 1.08fr)`) so `STATUS` badges never clip at `1440×900` (verified `+25.66px` clearance on live Render URL).
  - Replaced full ORM re-seeding on `POST /api/admin/reset-synthetic` with a WAL-checkpointed golden SQLite snapshot copy (`baseline_seed_202604.db`), eliminating free-tier 512 MB OOM spikes during demo resets.

---

## 4. Skeptical Business-User Review & Fixes Applied

An independent business-user audit was conducted on the underlying quantitative outputs prior to release. Three analytical discrepancies were identified and fixed in code rather than merely documented:

1. **Unrealistic Initial Quota Attainment (`133.8%`) & 2027-Q1 Projection (`237.9%`)**:
   - *Finding*: Initial synthetic territory quotas (`$14.63M/qtr`) were undersized relative to total New + Expansion + Renewal bookings (`~$20M/qtr`), and the live 2027-Q1 forecast summed open pipeline across both 2027-Q1 and 2027-Q2.
   - *Fix*: Recalibrated territory quarterly quotas to `$21.41M/qtr` and scoped the live 2027-Q1 calibrated projection strictly to `2026-Q4` rollover + `2027-Q1` closing pipeline with empirical in-quarter close calibration. Result: realistic `88.8%` 2026-Q4 attainment and `101.7%` calibrated 2027-Q1 projection (`$21.77M` vs. `$21.41M` quota).
2. **Weak Initial Scenario 1 Conversion Compression (`42.0% -> 40.7%`)**:
   - *Finding*: Random sampling variance in Northeast Enterprise renewals muted the trailing 2-quarter win-rate decline.
   - *Fix*: Calibrated Northeast Enterprise Q3–Q4 conversion parameters across New, Expansion, and Renewal motions so trailing 2Q win rate measurably drops from `42.0%` baseline to `30.6%` (`-11.4 pp`), aligning cleanly with the `26.85%` WAPE deterioration and `$1.17M` uncalibrated stage-weight attribution.
3. **Clarified YTD Recognized Revenue Scope**:
   - *Finding*: Displaying `$2.45M` 2026 YTD recognized revenue alongside `$37.28M` Q4 TCV bookings could confuse a reader without noting it reflects pro-rata 2026 recognition from deals signed in the selected period.
   - *Fix*: Updated the Executive Overview sub-label to explicitly state `2026 YTD Rec. Rev (period deals)` alongside inline SQL formula definitions.
