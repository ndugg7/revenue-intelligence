# System Architecture

## Overview

**Revenue Intelligence** is a full-stack analytical and operational decision-support web application built with **React + TypeScript + Vite** on the frontend and **FastAPI + SQLAlchemy + SQLite** on the backend, packaged into a **single multi-stage Docker container** so both the REST API (`/api/*`) and compiled Single Page Application (SPA) are served from one origin.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     Single Origin (FastAPI / Uvicorn)                   │
│                                                                         │
│   GET /*  ──► Compiled React + TypeScript + Recharts SPA (/app/static)  │
│   /api/*  ──► FastAPI Modular Service Layer                             │
│               ├── Executive Service (Module A + CSV Export)             │
│               ├── RevOps Service (Module B + Controlled Audit Fixes)    │
│               ├── SalesOps Service (Module C + Capacity Simulator)      │
│               ├── DealOps Service (Module D + 5-Gate Q2C Engine)        │
│               ├── GTM Service (Module E + Scoring + Workflow ROI)       │
│               ├── Forecasting Service (Module F + Holdout + What-If)    │
│               └── Operations Copilot (Module G)                         │
│                     ├── Prompt-Injection & Mutation Guardrail           │
│                     ├── Hybrid Retriever (BM25 + TF-IDF/SVD Cosine)     │
│                     └── Read-Only SQLite Executor (PRAGMA query_only)   │
│                                                                         │
│   Persistence: SQLite (WAL mode, FK enforced)                           │
│   Auto-seeded deterministically on startup (seed=202604)                │
└─────────────────────────────────────────────────────────────────────────┘
```

## Technology Stack

| Layer | Technology | Rationale |
|---|---|---|
| Frontend | React 18, TypeScript, Vite 6, Recharts, Lucide React | Strict typing, responsive layout, clean tabular & chart visualizations, lightweight bundle |
| Backend API | Python 3.12, FastAPI, Pydantic v2, Uvicorn | High-performance typed API, clean OpenAPI schemas, native static SPA serving |
| Data & Analytics | SQLAlchemy 2.0, SQLite 3 (WAL + FK ON), NumPy, Pandas | Zero-cost reproducible relational storage, exact SQL reconciliation, deterministic generation |
| Hybrid RAG | Pure-Python BM25 + scikit-learn `TfidfVectorizer` + `TruncatedSVD` | Deterministic lexical + dense semantic similarity with zero external API keys or GPU dependencies |
| Testing | Pytest, FastAPI `TestClient`, Playwright/Browser E2E | Automated integrity, negative UAT, security guardrail, and desktop/mobile UI verification |
| Deployment | Multi-stage Docker (`node:22-alpine` -> `python:3.12-slim`), Render Free Web Service | Single free-tier container serving frontend and backend from one origin with `/api/health` |

## Data Flow & Controlled Mutations

1. **Deterministic Startup Seeding**: On container startup (if the SQLite file is empty or absent), `seed_database(seed=202604)` populates all 17 relational tables (~3 seconds) and enforces `PRAGMA foreign_keys=ON`.
2. **Read-Only Analytical Queries**: The Operations Copilot executes analytical SQL strictly through `execute_readonly_sql()`, which opens SQLite in URI `mode=ro`, sets `PRAGMA query_only = ON`, rejects multiple statements, rejects mutating keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `ATTACH`, `PRAGMA`), and requires parameterized bindings.
3. **Controlled Operational Mutations**: Mutations are allowed **only** through explicit workflow endpoints:
   - RevOps CRM corrections (`/api/revops/records/account/{id}/correct`, `/api/revops/records/opportunity/{id}/correct`)
   - Operational queue transitions (`/api/revops/queue/{ticket_code}/resolve`)
   - Lead routing fixes (`/api/salesops/lead-routing/{lead_id}/fix`)
   - Deal Operations escalations, reconciliations, approvals, and booking finalization (`/api/dealops/deals/{opp_code}/action`)
   Every mutation writes a before/after JSON snapshot, actor, timestamp, and reason to the `audit_logs` table.
4. **Deterministic Deal Approval Gate Enforcement**: The `finalize_booking` action re-runs `evaluate_deal_readiness()` across all 5 deterministic gates before allowing a contract to transition to `Booked`. Neither UI state nor copilot text can bypass failed gates.

## Deployment Architecture (Render Free Plan)

- Defined in `render.yaml` as a single Docker Web Service (`plan: free`, `healthCheckPath: /api/health`).
- No external paid database, paid vector store, or paid LLM API is required.
- Because free-tier container filesystems are ephemeral across restarts, the deterministic seeder automatically reconstructs the exact baseline dataset on cold start, and users can also reset any in-session demo edits via the **Reset Synthetic DB** button (`POST /api/admin/reset-synthetic`).
