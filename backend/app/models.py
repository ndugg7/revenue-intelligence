"""Normalized SQLAlchemy ORM models for the synthetic Revenue Intelligence enterprise dataset."""

from __future__ import annotations

from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Territory(Base):
    __tablename__ = "territories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    segment: Mapped[str] = mapped_column(String(32), index=True)  # Enterprise, Mid-Market, Commercial
    region: Mapped[str] = mapped_column(String(32))
    manager_name: Mapped[str] = mapped_column(String(80))
    target_accounts_per_rep: Mapped[int] = mapped_column(Integer, default=35)
    target_pipeline_per_rep: Mapped[float] = mapped_column(Float, default=1800000.0)
    quarterly_quota: Mapped[float] = mapped_column(Float)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120), unique=True)
    role: Mapped[str] = mapped_column(String(32), index=True)  # AE, Manager, RevOps, SalesOps, DealDesk, Finance, Legal, GTM
    segment: Mapped[str] = mapped_column(String(32))
    territory_id: Mapped[int | None] = mapped_column(ForeignKey("territories.id"), nullable=True, index=True)
    manager_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    hire_date: Mapped[date] = mapped_column(Date)
    ramp_month: Mapped[int] = mapped_column(Integer, default=6)  # 1..6 (6 = fully ramped)
    ramp_factor: Mapped[float] = mapped_column(Float, default=1.0)
    annual_quota: Mapped[float] = mapped_column(Float, default=0.0)
    quarterly_quota: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32), default="Active")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    domain: Mapped[str] = mapped_column(String(120))
    industry: Mapped[str] = mapped_column(String(64), index=True)
    segment: Mapped[str] = mapped_column(String(32), index=True)
    employee_count: Mapped[int] = mapped_column(Integer)
    annual_revenue_usd: Mapped[float] = mapped_column(Float)
    territory_id: Mapped[int] = mapped_column(ForeignKey("territories.id"), index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    secondary_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(24), index=True)  # Customer, Prospect, Churned
    icp_tier: Mapped[str] = mapped_column(String(16), index=True)  # Tier 1, Tier 2, Tier 3
    current_arr: Mapped[float] = mapped_column(Float, default=0.0)
    seats_purchased: Mapped[int] = mapped_column(Integer, default=0)
    seats_active: Mapped[int] = mapped_column(Integer, default=0)
    nps_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duplicate_of_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True)
    missing_fields_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    missing_fields_detail: Mapped[str | None] = mapped_column(String(200), nullable=True)
    last_activity_date: Mapped[date] = mapped_column(Date)
    created_date: Mapped[date] = mapped_column(Date)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contact_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120))
    title: Mapped[str] = mapped_column(String(80))
    department: Mapped[str] = mapped_column(String(64))
    buying_role: Mapped[str] = mapped_column(String(32))  # Economic Buyer, Champion, Technical Evaluator, Legal/Procurement, Department Lead, End User
    seniority: Mapped[str] = mapped_column(String(24))  # C-Suite, VP, Director, Manager, IC
    engagement_score: Mapped[int] = mapped_column(Integer, default=0)
    last_engaged_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Opportunity(Base):
    __tablename__ = "opportunities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opp_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    territory_id: Mapped[int] = mapped_column(ForeignKey("territories.id"), index=True)
    name: Mapped[str] = mapped_column(String(140))
    opp_type: Mapped[str] = mapped_column(String(24), index=True)  # New Business, Expansion, Renewal
    stage: Mapped[str] = mapped_column(String(24), index=True)  # Discovery, Qualification, Proposal, Negotiation, Closed Won, Closed Lost
    forecast_category: Mapped[str] = mapped_column(String(24), index=True)  # Commit, Best Case, Pipeline, Omitted, Closed
    acv_arr: Mapped[float] = mapped_column(Float)
    term_months: Mapped[int] = mapped_column(Integer, default=12)
    tcv_bookings: Mapped[float] = mapped_column(Float)
    recognized_revenue_ytd: Mapped[float] = mapped_column(Float, default=0.0)
    stage_probability: Mapped[float] = mapped_column(Float)
    created_date: Mapped[date] = mapped_column(Date)
    close_date: Mapped[date] = mapped_column(Date, index=True)
    stage_entered_date: Mapped[date] = mapped_column(Date)
    days_in_current_stage: Mapped[int] = mapped_column(Integer)
    next_step: Mapped[str | None] = mapped_column(String(200), nullable=True)
    has_economic_buyer: Mapped[bool] = mapped_column(Boolean, default=True)
    is_stalled: Mapped[bool] = mapped_column(Boolean, default=False)
    close_quarter: Mapped[str] = mapped_column(String(10), index=True)  # e.g. 2026-Q4
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class OpportunityStageHistory(Base):
    __tablename__ = "opportunity_stage_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"), index=True)
    stage: Mapped[str] = mapped_column(String(24))
    entered_date: Mapped[date] = mapped_column(Date)
    exited_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    days_in_stage: Mapped[int] = mapped_column(Integer)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lead_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    company_name: Mapped[str] = mapped_column(String(120))
    contact_name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120))
    source: Mapped[str] = mapped_column(String(40))
    segment: Mapped[str] = mapped_column(String(32))
    region: Mapped[str] = mapped_column(String(32))
    expected_territory_id: Mapped[int] = mapped_column(ForeignKey("territories.id"), index=True)
    assigned_territory_id: Mapped[int | None] = mapped_column(ForeignKey("territories.id"), nullable=True, index=True)
    assigned_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    routing_rule_applied: Mapped[str] = mapped_column(String(80))
    is_misrouted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    routing_issue_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    first_response_hours: Mapped[float] = mapped_column(Float)
    sla_target_hours: Mapped[float] = mapped_column(Float, default=4.0)
    sla_breached: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(24))
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Quote(Base):
    __tablename__ = "quotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quote_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    list_price_arr: Mapped[float] = mapped_column(Float)
    discount_pct: Mapped[float] = mapped_column(Float)
    net_arr: Mapped[float] = mapped_column(Float)
    term_months: Mapped[int] = mapped_column(Integer)
    tcv_amount: Mapped[float] = mapped_column(Float)
    seats: Mapped[int] = mapped_column(Integer)
    payment_terms: Mapped[str] = mapped_column(String(24))
    proposed_start_date: Mapped[date] = mapped_column(Date)
    proposed_billing_start_date: Mapped[date] = mapped_column(Date)
    non_standard_terms: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(32))
    created_date: Mapped[date] = mapped_column(Date)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Contract(Base):
    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contract_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"), index=True)
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id"), index=True)
    contract_arr: Mapped[float] = mapped_column(Float)
    term_months: Mapped[int] = mapped_column(Integer)
    tcv_amount: Mapped[float] = mapped_column(Float)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    billing_start_date: Mapped[date] = mapped_column(Date)
    renewal_date: Mapped[date] = mapped_column(Date)
    seats_licensed: Mapped[int] = mapped_column(Integer)
    seats_utilized: Mapped[int] = mapped_column(Integer)
    payment_terms: Mapped[str] = mapped_column(String(24))
    termination_clause: Mapped[str] = mapped_column(String(64), default="Standard Annual")
    booking_status: Mapped[str] = mapped_column(String(32), index=True)  # Booked, Pending Validation, Blocked, Escalated
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class ApprovalException(Base):
    __tablename__ = "approval_exceptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exception_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"), index=True)
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id"), index=True)
    contract_id: Mapped[int | None] = mapped_column(ForeignKey("contracts.id"), nullable=True)
    exception_type: Mapped[str] = mapped_column(String(48), index=True)
    policy_ref: Mapped[str] = mapped_column(String(32))
    severity: Mapped[str] = mapped_column(String(16))
    required_approver_role: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(24), index=True)  # Open, Escalated, Approved, Resolved, Rejected
    description: Mapped[str] = mapped_column(Text)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_date: Mapped[date] = mapped_column(Date)
    resolved_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class OperationalRequest(Base):
    __tablename__ = "operational_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ticket_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    queue_type: Mapped[str] = mapped_column(String(24), index=True)  # RevOps, SalesOps, DealOps
    category: Mapped[str] = mapped_column(String(48))
    root_cause: Mapped[str] = mapped_column(String(48), index=True)
    severity: Mapped[str] = mapped_column(String(16), index=True)  # P1-Critical, P2-High, P3-Medium, P4-Low
    status: Mapped[str] = mapped_column(String(24), index=True)  # Open, In Progress, Escalated, Resolved
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True)
    opportunity_id: Mapped[int | None] = mapped_column(ForeignKey("opportunities.id"), nullable=True)
    requester_name: Mapped[str] = mapped_column(String(80))
    assignee_name: Mapped[str] = mapped_column(String(80))
    sla_hours: Mapped[int] = mapped_column(Integer)
    elapsed_hours: Mapped[float] = mapped_column(Float)
    sla_breached: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[str] = mapped_column(Text)
    suggested_resolution: Mapped[str] = mapped_column(Text)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class CustomerFeedback(Base):
    __tablename__ = "customer_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feedback_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    contact_id: Mapped[int | None] = mapped_column(ForeignKey("contacts.id"), nullable=True)
    department: Mapped[str] = mapped_column(String(64))
    theme: Mapped[str] = mapped_column(String(48))
    sentiment: Mapped[str] = mapped_column(String(24))
    summary: Mapped[str] = mapped_column(Text)
    estimated_hours_wasted_weekly: Mapped[float] = mapped_column(Float, default=0.0)
    created_date: Mapped[date] = mapped_column(Date)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class ExpansionSignal(Base):
    __tablename__ = "expansion_signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    signal_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    target_department: Mapped[str] = mapped_column(String(64))
    signal_type: Mapped[str] = mapped_column(String(48))
    estimated_expansion_arr: Mapped[float] = mapped_column(Float)
    confidence_score: Mapped[int] = mapped_column(Integer)
    recorded_in_crm: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[str] = mapped_column(Text)
    detected_date: Mapped[date] = mapped_column(Date)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class CampaignEngagement(Base):
    __tablename__ = "campaign_engagements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    engagement_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    campaign_name: Mapped[str] = mapped_column(String(100))
    campaign_type: Mapped[str] = mapped_column(String(48))
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey("contacts.id"), index=True)
    engaged_date: Mapped[date] = mapped_column(Date)
    follow_up_status: Mapped[str] = mapped_column(String(32))
    priority_score: Mapped[int] = mapped_column(Integer)
    notes: Mapped[str] = mapped_column(Text)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class QuarterlyForecast(Base):
    __tablename__ = "quarterly_forecasts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quarter: Mapped[str] = mapped_column(String(10), index=True)  # 2025-Q1 .. 2026-Q4
    territory_id: Mapped[int] = mapped_column(ForeignKey("territories.id"), index=True)
    quota_arr: Mapped[float] = mapped_column(Float)
    submitted_forecast_arr: Mapped[float] = mapped_column(Float)
    weighted_pipeline_forecast_arr: Mapped[float] = mapped_column(Float)
    actual_bookings_arr: Mapped[float] = mapped_column(Float)
    actual_tcv_bookings: Mapped[float] = mapped_column(Float)
    actual_new_arr: Mapped[float] = mapped_column(Float)
    actual_expansion_arr: Mapped[float] = mapped_column(Float)
    actual_renewal_arr: Mapped[float] = mapped_column(Float)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class HiringPlan(Base):
    __tablename__ = "hiring_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    req_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    territory_id: Mapped[int] = mapped_column(ForeignKey("territories.id"), index=True)
    role_title: Mapped[str] = mapped_column(String(64))
    req_type: Mapped[str] = mapped_column(String(24))  # New Headcount, Backfill
    status: Mapped[str] = mapped_column(String(24))  # Open, Offer Extended, Filled, On Hold
    target_start_date: Mapped[date] = mapped_column(Date)
    ramp_months: Mapped[int] = mapped_column(Integer, default=6)
    target_quarterly_quota: Mapped[float] = mapped_column(Float)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    actor: Mapped[str] = mapped_column(String(80))
    module: Mapped[str] = mapped_column(String(32), index=True)
    entity_type: Mapped[str] = mapped_column(String(48))
    entity_id: Mapped[str] = mapped_column(String(48))
    action: Mapped[str] = mapped_column(String(64))
    before_json: Mapped[str] = mapped_column(Text)
    after_json: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)
