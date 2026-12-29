# Limitations & Boundaries

This document outlines known analytical, technical, and operational limitations of the **Revenue Intelligence** prototype.

## 1. Synthetic Data & Generalizability
- All accounts, contacts, revenue figures, stage histories, approval exceptions, and commercial policies belong to the fictional entity **Veridian Cloud Systems**.
- While foreign keys, date constraints, financial arithmetic, and aggregate bookings totals are strictly reconciled, synthetic data cannot replicate every idiosyncratic CRM customization, ERP integration, or real-world macroeconomic shock.

## 2. Deterministic Copilot vs. Live Generative LLM
- To guarantee reproducibility, zero external API cost, and deterministic policy grounding, `LIVE_LLM_ENABLED` is `false` by default.
- The Operations Copilot executes parameterized read-only SQL queries for core analytical intents and hybrid BM25 + TF-IDF/SVD vector retrieval for policy questions. It does not synthesize arbitrary free-form SQL for novel ad-hoc questions outside its vetted analytical templates and honestly abstains when evidence is insufficient.

## 3. Forecasting Model Scope
- The holdout-validated EWMA territory realization model operates on 8 synthetic quarters (6 chronological holdout quarters). In production environments with 3–5+ years of CRM snapshots, richer stage-transition Markov models, seasonality terms, and rep-level variance priors would further refine forecast calibration.
- What-if scenario tools (Forecasting What-If and Territory Redistribution Simulator) use transparent deterministic elasticities and are explicitly separated from empirical holdout forecasts.

## 4. Illustrative Workflow ROI
- The Enterprise GTM Workflow ROI Calculator estimates reclaimed knowledge-worker hours from customer discovery inputs. Reclaimed hours represent theoretical capacity rather than guaranteed headcount cash savings and are explicitly labeled `ILLUSTRATIVE_WORKFLOW_ROI_MODEL`.

## 5. Free-Tier Hosting Persistence
- On Render's Free Docker Web Service tier, local disk storage is ephemeral across container restarts or idle spin-downs. Any in-session controlled mutations (such as finalizing `OPP-1042` or resolving RevOps tickets) persist during the active container lifecycle and deterministically reset to the clean `seed=202604` baseline on restart or when **Reset Synthetic DB** is clicked.
- Free-tier Render instances may experience a 30–60 second cold start after periods of inactivity.

## 6. Authentication & Multi-Tenancy
- Because this is a public portfolio demonstration using synthetic data, user login/SSO and role-based access control (RBAC) enforcement are simplified to actor attribution in the immutable `audit_logs` table. Production deployment would enforce OAuth2/OIDC SSO and role-scoped approval permissions (e.g., restricting Finance/Legal approval buttons to verified Finance/Legal identity claims).
