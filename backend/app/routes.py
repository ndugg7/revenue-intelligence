"""FastAPI API routes for all eight Revenue Intelligence modules."""

from __future__ import annotations

import gc
from pathlib import Path
import shutil
import threading
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import BACKEND_DIR, settings
from app.data_gen import seed_database
from app.db import engine, get_db
from app.knowledge.retriever import retriever
from app.services.copilot import answer_copilot_query
from app.services.dealops import apply_deal_action, get_deal_detail, list_deals_queue
from app.services.executive import METRIC_DEFINITIONS, export_executive_csv, get_executive_overview
from app.services.forecasting import (
    get_forecast_deterioration_diagnostics,
    get_forecasting_overview,
    run_what_if_scenario,
)
from app.services.gtm import (
    calculate_workflow_roi,
    get_account_intelligence_detail,
    list_event_followups,
    list_gtm_accounts,
)
from app.services.revops import (
    apply_account_correction,
    apply_opportunity_correction,
    get_audit_logs,
    get_data_quality_summary,
    get_operational_queue,
    update_operational_ticket,
)
from app.services.salesops import (
    fix_lead_routing,
    get_headcount_plan,
    get_lead_routing_status,
    get_sales_roster,
    get_territory_capacity,
    simulate_territory_redistribution,
)
from app.validator import validate_dataset

router = APIRouter(prefix="/api")


# --- Request Schemas ---

class AccountCorrectionRequest(BaseModel):
    action: str = Field(..., description="resolve_ownership_conflict | merge_duplicate | populate_missing_fields")
    actor: str = "RevOps Analyst"
    reason: str = "Controlled CRM hygiene remediation"


class OpportunityCorrectionRequest(BaseModel):
    new_close_date: str | None = None
    next_step: str | None = None
    has_economic_buyer: bool | None = None
    forecast_category: str | None = None
    actor: str = "RevOps Analyst"
    reason: str = "Controlled CRM pipeline hygiene scrub"


class TicketUpdateRequest(BaseModel):
    new_status: str = Field(..., description="Open | In Progress | Escalated | Resolved")
    resolution_notes: str = ""
    actor: str = "RevOps Analyst"


class LeadFixRequest(BaseModel):
    actor: str = "SalesOps Analyst"
    reason: str = "Corrected territory lead routing per POL-ROUT-001"


class TerritorySimulationRequest(BaseModel):
    source_territory_code: str = "TER-COM-CEN"
    target_territory_code: str = "TER-COM-S"
    accounts_to_transfer: int = Field(default=45, ge=0, le=150)
    additional_hires: int = Field(default=2, ge=0, le=6)
    ramp_months: int = Field(default=6, ge=3, le=9)
    quarters_ahead: int = Field(default=1, ge=1, le=4)


class DealActionRequest(BaseModel):
    action: str = Field(
        ...,
        description="escalate_finance_legal | sync_crm_arr | align_billing_date | approve_finance | approve_legal | finalize_booking",
    )
    actor: str = "Deal Operations Analyst"
    notes: str = ""


class WorkflowROIRequest(BaseModel):
    target_users: int = Field(default=30, ge=1, le=5000)
    hours_saved_per_user_weekly: float = Field(default=5.5, ge=0.5, le=30.0)
    loaded_hourly_rate_usd: float = Field(default=145.0, ge=25.0, le=600.0)
    adoption_rate_pct: float = Field(default=75.0, ge=10.0, le=100.0)
    working_weeks_per_year: int = Field(default=48, ge=20, le=52)
    proposed_expansion_acv_usd: float = Field(default=270000.0, ge=10000.0)
    implementation_cost_usd: float = Field(default=25000.0, ge=0.0)


class WhatIfScenarioRequest(BaseModel):
    territory_code: str | None = None
    win_rate_delta_pp: float = Field(default=0.0, ge=-15.0, le=15.0)
    pipeline_volume_delta_pct: float = Field(default=0.0, ge=-30.0, le=50.0)
    additional_ramped_reps: int = Field(default=0, ge=0, le=10)
    cycle_time_reduction_pct: float = Field(default=0.0, ge=-20.0, le=30.0)


class CopilotQueryRequest(BaseModel):
    question: str


# --- Health ---

@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    validation = validate_dataset(db)
    return {
        "status": "ok",
        "application": "Revenue Intelligence (Synthetic Portfolio Prototype)",
        "company_entity": "Veridian Cloud Systems (Fictional / Synthetic)",
        "live_llm_enabled": settings.live_llm_enabled,
        "dataset_validation_status": validation["status"],
        "record_counts": validation["counts"],
    }


# --- Module A: Executive Overview ---

@router.get("/executive/overview")
def api_executive_overview(
    quarter: str | None = Query(default="all"),
    segment: str | None = Query(default="all"),
    territory_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_executive_overview(db, quarter=quarter, segment=segment, territory_id=territory_id)


@router.get("/executive/export")
def api_executive_export(
    quarter: str | None = Query(default="all"),
    segment: str | None = Query(default="all"),
    territory_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PlainTextResponse:
    csv_body = export_executive_csv(db, quarter=quarter, segment=segment, territory_id=territory_id)
    return PlainTextResponse(
        content=csv_body,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=revenue_intelligence_executive_report.csv"},
    )


# --- Module B: Revenue Operations ---

@router.get("/revops/data-quality")
def api_revops_data_quality(
    territory_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_data_quality_summary(db, territory_id=territory_id)


@router.get("/revops/queue")
def api_revops_queue(
    queue_type: str | None = Query(default="all"),
    status: str | None = Query(default="all"),
    severity: str | None = Query(default="all"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_operational_queue(db, queue_type=queue_type, status=status, severity=severity)


@router.post("/revops/queue/{ticket_code}/resolve")
def api_revops_resolve_ticket(
    ticket_code: str,
    payload: TicketUpdateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return update_operational_ticket(db, ticket_code, payload.new_status, payload.resolution_notes, payload.actor)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/revops/records/account/{account_id}/correct")
def api_revops_correct_account(
    account_id: int,
    payload: AccountCorrectionRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return apply_account_correction(db, account_id, payload.action, payload.actor, payload.reason)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/revops/records/opportunity/{opportunity_id}/correct")
def api_revops_correct_opportunity(
    opportunity_id: int,
    payload: OpportunityCorrectionRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return apply_opportunity_correction(
            db,
            opportunity_id,
            payload.new_close_date,
            payload.next_step,
            payload.has_economic_buyer,
            payload.forecast_category,
            payload.actor,
            payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/revops/audit")
def api_revops_audit(
    module: str | None = Query(default="all"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"logs": get_audit_logs(db, module=module)}


# --- Module C: Commercial Sales Operations ---

@router.get("/salesops/roster")
def api_salesops_roster(segment: str | None = Query(default="all"), db: Session = Depends(get_db)) -> dict[str, Any]:
    return get_sales_roster(db, segment=segment)


@router.get("/salesops/territories")
def api_salesops_territories(segment: str | None = Query(default="all"), db: Session = Depends(get_db)) -> dict[str, Any]:
    return get_territory_capacity(db, segment=segment)


@router.get("/salesops/lead-routing")
def api_salesops_lead_routing(
    territory_id: int | None = Query(default=None),
    only_exceptions: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_lead_routing_status(db, territory_id=territory_id, only_exceptions=only_exceptions)


@router.post("/salesops/lead-routing/{lead_id}/fix")
def api_salesops_fix_lead(lead_id: int, payload: LeadFixRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return fix_lead_routing(db, lead_id, payload.actor, payload.reason)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/salesops/headcount")
def api_salesops_headcount(db: Session = Depends(get_db)) -> dict[str, Any]:
    return get_headcount_plan(db)


@router.post("/salesops/simulate")
def api_salesops_simulate(payload: TerritorySimulationRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return simulate_territory_redistribution(
            db,
            source_territory_code=payload.source_territory_code,
            target_territory_code=payload.target_territory_code,
            accounts_to_transfer=payload.accounts_to_transfer,
            additional_hires=payload.additional_hires,
            ramp_months=payload.ramp_months,
            quarters_ahead=payload.quarters_ahead,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# --- Module D: Deal Operations ---

@router.get("/dealops/deals")
def api_dealops_deals(status: str | None = Query(default="all"), db: Session = Depends(get_db)) -> dict[str, Any]:
    return list_deals_queue(db, status_filter=status)


@router.get("/dealops/deals/{opp_code}")
def api_dealops_deal_detail(opp_code: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return get_deal_detail(db, opp_code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/dealops/deals/{opp_code}/action")
def api_dealops_deal_action(opp_code: str, payload: DealActionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return apply_deal_action(db, opp_code, payload.action, payload.actor, payload.notes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# --- Module E: Enterprise GTM & Account Intelligence ---

@router.get("/gtm/accounts")
def api_gtm_accounts(
    segment: str | None = Query(default="all"),
    industry: str | None = Query(default="all"),
    only_expansion_ready: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return list_gtm_accounts(db, segment=segment, industry=industry, only_expansion_ready=only_expansion_ready)


@router.get("/gtm/accounts/{account_code}")
def api_gtm_account_detail(account_code: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return get_account_intelligence_detail(db, account_code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/gtm/roi")
def api_gtm_roi(payload: WorkflowROIRequest) -> dict[str, Any]:
    return calculate_workflow_roi(
        target_users=payload.target_users,
        hours_saved_per_user_weekly=payload.hours_saved_per_user_weekly,
        loaded_hourly_rate_usd=payload.loaded_hourly_rate_usd,
        adoption_rate_pct=payload.adoption_rate_pct,
        working_weeks_per_year=payload.working_weeks_per_year,
        proposed_expansion_acv_usd=payload.proposed_expansion_acv_usd,
        implementation_cost_usd=payload.implementation_cost_usd,
    )


@router.get("/gtm/events")
def api_gtm_events(status: str | None = Query(default="all"), db: Session = Depends(get_db)) -> dict[str, Any]:
    return list_event_followups(db, status=status)


# --- Module F: Forecasting & Scenario Analytics ---

@router.get("/forecasting/overview")
def api_forecasting_overview(
    territory_code: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_forecasting_overview(db, territory_code=territory_code)


@router.get("/forecasting/diagnostics")
def api_forecasting_diagnostics(
    territory_code: str = Query(default="TER-NE-ENT"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return get_forecast_deterioration_diagnostics(db, territory_code=territory_code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/forecasting/what-if")
def api_forecasting_what_if(payload: WhatIfScenarioRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return run_what_if_scenario(
        db,
        territory_code=payload.territory_code,
        win_rate_delta_pp=payload.win_rate_delta_pp,
        pipeline_volume_delta_pct=payload.pipeline_volume_delta_pct,
        additional_ramped_reps=payload.additional_ramped_reps,
        cycle_time_reduction_pct=payload.cycle_time_reduction_pct,
    )


# --- Module G: Operations Copilot & Hybrid RAG ---

@router.post("/copilot/query")
def api_copilot_query(payload: CopilotQueryRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return answer_copilot_query(db, payload.question)


@router.get("/copilot/documents")
def api_copilot_documents() -> dict[str, Any]:
    return {
        "live_llm_enabled": settings.live_llm_enabled,
        "retrieval_architecture": "Hybrid BM25 Lexical Search + Local TF-IDF/TruncatedSVD Dense Cosine Similarity (0.58/0.42 fusion)",
        "documents": retriever.list_documents(),
    }


# --- Module H: Methodology, Validation & Evidence ---

@router.get("/methodology")
def api_methodology(db: Session = Depends(get_db)) -> dict[str, Any]:
    validation = validate_dataset(db)
    return {
        "independence_notice": (
            "Revenue Intelligence is an independently developed portfolio proof of concept built exclusively "
            "on synthetic enterprise data for the fictional company Veridian Cloud Systems. It is not affiliated "
            "with, endorsed by, or connected to Cyera, Harvey, Hebbia, Salesforce, or any prospective employer."
        ),
        "live_llm_enabled": settings.live_llm_enabled,
        "copilot_execution_mode": "Deterministic Analytical SQL + Local Hybrid BM25/Vector Retrieval (No External LLM API Required)",
        "dataset_seed": settings.dataset_seed,
        "dataset_validation": validation,
        "metric_definitions": METRIC_DEFINITIONS,
        "forecasting_methodology": {
            "model": "EWMA Territory Realization-Calibrated Weighted Pipeline Forecast",
            "holdout_validation": "Expanding chronological holdout across 6 quarters (2025-Q3 to 2026-Q4, 72 territory-quarter observations) using strictly historical training data (< Q_t).",
            "separation_from_simulations": "Holdout-validated live projections (2027-Q1) are explicitly separated from What-If scenario simulations and territory capacity simulators.",
        },
        "scoring_methodology": {
            "rubric": "100-point transparent Account Priority Score: ICP Fit (25) + Product Adoption & NPS (25) + Executive/Event Engagement (25) + Expansion Signals & Workflow Bottlenecks (25).",
            "roi_model": "Assumption-driven Illustrative Workflow ROI Calculator clearly labeled as non-guaranteed productivity estimation.",
        },
        "retrieval_architecture": {
            "lexical": "BM25 (k1=1.5, b=0.75) over policy, playbook, governance, and discovery chunks.",
            "vector": "Local scikit-learn TF-IDF (unigram+bigram) projected via deterministic TruncatedSVD (LSA) with L2-normalized cosine similarity.",
            "fusion": "Weighted score fusion (0.58 normalized BM25 + 0.42 cosine similarity) with abstention threshold for out-of-domain queries.",
        },
        "security_controls": [
            "Read-only analytical SQLite execution via URI mode=ro and PRAGMA query_only = ON.",
            "Parameterized SQL queries with strict regex rejection of INSERT/UPDATE/DELETE/DROP/ALTER/ATTACH/PRAGMA.",
            "Prompt-injection detection blocking instruction overrides, prompt extraction, and unauthorized deal approval bypass attempts.",
            "Deterministic 5-gate Deal Operations validation engine where AI text cannot override policy gates.",
            "Controlled mutations restricted to explicit RevOps/SalesOps/DealOps remediation endpoints with immutable before/after Audit Logs.",
        ],
        "limitations": [
            "All companies, people, financial totals, and commercial policies are synthetic.",
            "Copilot operates via transparent deterministic analytical routing and local hybrid retrieval rather than a live generative LLM.",
            "SQLite storage resets when the container restarts on ephemeral free-tier hosting, re-seeding deterministically from seed 202604.",
            "Illustrative AI workflow ROI and capacity elasticities rely on documented assumptions rather than causal customer A/B experiments.",
        ],
        "knowledge_documents": retriever.list_documents(),
    }


_RESET_LOCK = threading.Lock()


@router.post("/admin/reset-synthetic")
def api_reset_synthetic(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Reset the synthetic database back to its deterministic baseline via fast low-memory snapshot restore."""
    with _RESET_LOCK:
        db_file = Path(settings.database_path)
        if not db_file.is_absolute():
            db_file = (BACKEND_DIR / db_file).resolve()
        snap_file = db_file.with_name(f"baseline_seed_{settings.dataset_seed}.db")

        if snap_file.exists():
            db.close()
            engine.dispose()
            # Remove SQLite WAL/SHM sidecars so restored snapshot is clean
            for suffix in ("-wal", "-shm"):
                sidecar = Path(str(db_file) + suffix)
                if sidecar.exists():
                    sidecar.unlink()
            shutil.copy2(snap_file, db_file)
            return {"status": "reset_complete", "method": "snapshot_restore", "seed": settings.dataset_seed}

        counts = seed_database(db, force=True)
        gc.collect()
        return {"status": "reset_complete", "method": "full_reseed", "seed": settings.dataset_seed, "counts": counts}
