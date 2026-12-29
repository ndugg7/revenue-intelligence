# Data Dictionary

All tables in `revenue_intelligence.db` contain strictly **synthetic** records representing the fictional enterprise B2B SaaS company **Veridian Cloud Systems** across a 24-month operating window (`2025-01-01` to `2026-12-31`, reference as-of date `2026-12-28`, deterministic seed `202604`). Every operational table includes an explicit `is_synthetic = TRUE` flag.

---

## Entity-Relationship Overview

| Table | Approx. Rows | Primary Key | Foreign Keys | Purpose |
|---|---|---|---|---|
| `territories` | 12 | `id` | — | Geographic & segment territory definitions, quotas, and capacity targets |
| `users` | 75 | `id` | `territory_id` | AEs (54), Sales Managers (9), and RevOps/SalesOps/DealDesk/Finance/Legal/GTM staff (12) |
| `accounts` | 2,000 | `id` | `territory_id`, `owner_id`, `secondary_owner_id`, `duplicate_of_id` | Synthetic B2B prospects, customers, and churned accounts with planted hygiene flags |
| `contacts` | 8,000 | `id` | `account_id` | Buying-committee contacts with department, buying role, seniority, and engagement score |
| `opportunities` | 5,000 | `id` | `account_id`, `owner_id`, `territory_id` | Historical closed and open pipeline opportunities with strictly separated financial fields |
| `opportunity_stage_history` | ~16,289 | `id` | `opportunity_id` | Stage entry/exit dates and days-in-stage lineage for aging analysis |
| `leads` | 1,500 | `id` | `expected_territory_id`, `assigned_territory_id`, `assigned_owner_id` | Inbound/outbound leads with routing rules, misrouting exceptions, and response SLAs |
| `quotes` | 1,000 | `id` | `opportunity_id`, `account_id` | CPQ quotes storing list ARR, discount %, net ARR, term, TCV, seats, and payment terms |
| `contracts` | 800 | `id` | `account_id`, `opportunity_id`, `quote_id` | Order forms / subscriptions storing contracted ARR, billing start date, legal clause, and booking status |
| `approval_exceptions` | 400 | `id` | `opportunity_id`, `quote_id`, `contract_id` | Policy exceptions tied to Discount, ARR Mismatch, Billing Date, Payment Terms, or Legal Clauses |
| `operational_requests` | 500 | `id` | `account_id`, `opportunity_id` | RevOps, SalesOps, and DealOps ticketing queue with severity, SLA, and root-cause taxonomy |
| `customer_feedback` | 300 | `id` | `account_id`, `contact_id` | Customer discovery notes and quantified manual workflow bottleneck hours |
| `expansion_signals` | 200 | `id` | `account_id` | Department-level expansion signals including unrecorded CRM whitespace |
| `campaign_engagements` | 600 | `id` | `account_id`, `contact_id` | Executive roundtables, conferences, workshops, and follow-up priority queue |
| `quarterly_forecasts` | 96 | `id` | `territory_id` | 8 quarters × 12 territories historical quotas, submitted forecasts, and reconciled actual bookings |
| `hiring_plans` | 12 | `id` | `territory_id` | Open requisitions, backfills, target start dates, and 6-month ramp schedules |
| `audit_logs` | Dynamic | `id` | — | Immutable log of controlled CRM/SalesOps/DealOps actions with before/after JSON state |

---

## Key Field Definitions & Accounting Rules

### `opportunities`
- `acv_arr`: Annualized Contract Value / Annual Recurring Revenue (USD). Used for ARR bookings and unweighted open pipeline.
- `term_months`: Contract duration in months (`12`, `24`, or `36`).
- `tcv_bookings`: Total Contract Value bookings = `ROUND(acv_arr * term_months / 12, 2)`. Explicitly separate from `acv_arr`.
- `recognized_revenue_ytd`: Pro-rata earned revenue in calendar year 2026 based on active service days (`acv_arr * active_days_in_2026 / 365`). Zero for open or Closed Lost opportunities.
- `stage_probability`: Default CRM stage weight (`Discovery=0.10`, `Qualification=0.25`, `Proposal=0.50`, `Negotiation=0.80`, `Closed Won=1.00`, `Closed Lost=0.00`).
- `is_stalled`: Boolean flag indicating `days_in_current_stage > 45` in an open stage.

### `accounts`
- `current_arr`: Active installed recurring subscription ARR for `status = 'Customer'`. Distinct from period bookings.
- `duplicate_of_id`: Nullable self-FK planting intentional duplicate records for Module B remediation.
- `secondary_owner_id`: Nullable FK to `users.id` planting intentional cross-territory ownership conflicts.
- `missing_fields_flag` & `missing_fields_detail`: Planted CRM completeness defects.

### `quotes` & `contracts`
- `list_price_arr`, `discount_pct`, `net_arr`: Satisfy `net_arr = ROUND(list_price_arr * (1 - discount_pct / 100), 2)`.
- `start_date` vs. `billing_start_date`: Evaluated deterministically against the 5-day tolerance in policy `POL-Q2C-004`.
- `termination_clause`: `"Standard Annual"` vs. `"30-Day Convenience"` (triggers Legal approval gate `POL-LEG-003`).
- `booking_status`: `"Booked"`, `"Pending Validation"`, `"Blocked"`, or `"Escalated"`.

### `quarterly_forecasts`
- `actual_bookings_arr`: Computed directly from `SUM(opportunities.acv_arr)` for `Closed Won` opportunities in `(territory_id, quarter)` so financial totals reconcile to `$0.00` variance.
- `submitted_forecast_arr`: Mid-quarter sales forecast submission used to evaluate forecast accuracy (`WAPE`, `MAPE`, `Bias %`).
