"""Module A: Executive Revenue Overview & Weekly Commercial Reporting service.

Maintains strict separation between Bookings (TCV), Annualized ARR Bookings,
Active Installed ARR, Recognized Revenue (pro-rata YTD), and Unweighted Pipeline Value.
"""

from __future__ import annotations

import csv
import io
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    Account,
    ApprovalException,
    Contract,
    Opportunity,
    QuarterlyForecast,
    Quote,
    Territory,
    User,
)

METRIC_DEFINITIONS: dict[str, dict[str, str]] = {
    "active_arr": {
        "label": "Active Installed ARR",
        "formula": "SUM(accounts.current_arr) WHERE status = 'Customer'",
        "notes": "Recurring annualized subscription run-rate of active customers. Distinct from period bookings and recognized revenue.",
    },
    "bookings_arr": {
        "label": "Net Bookings (ARR)",
        "formula": "SUM(opportunities.acv_arr) WHERE stage = 'Closed Won' IN selected period",
        "notes": "Annualized Contract Value (New + Expansion + Renewal) closed-won in the period. Does not equal multi-year TCV or cash collected.",
    },
    "tcv_bookings": {
        "label": "Total Contract Value (TCV Bookings)",
        "formula": "SUM(opportunities.tcv_bookings) WHERE stage = 'Closed Won' IN selected period",
        "notes": "Full contracted multi-year value (ACV ARR × term_months / 12). Never conflated with ARR or recognized revenue.",
    },
    "recognized_revenue_ytd": {
        "label": "Recognized Revenue (2026 YTD)",
        "formula": "SUM(acv_arr × active_2026_service_days / 365) FOR Closed Won contracts",
        "notes": "Pro-rata earned revenue in calendar year 2026 based on elapsed service delivery days.",
    },
    "open_pipeline_arr": {
        "label": "Open Pipeline Value (Unweighted)",
        "formula": "SUM(opportunities.acv_arr) WHERE stage NOT IN ('Closed Won', 'Closed Lost')",
        "notes": "Unweighted ACV value of all active open opportunities. Distinct from probability-weighted forecast.",
    },
    "pipeline_coverage": {
        "label": "Pipeline Coverage Ratio",
        "formula": "Open Pipeline ARR / Quarterly Quota ARR",
        "notes": "Measures open unweighted pipeline relative to quarterly quota target (healthy benchmark >= 3.0x).",
    },
    "win_rate_pct": {
        "label": "Win Rate (%)",
        "formula": "Closed Won Count / (Closed Won Count + Closed Lost Count) × 100",
        "notes": "Count-based closed opportunity conversion rate over the selected period.",
    },
    "avg_sales_cycle_days": {
        "label": "Average Sales Cycle (Days)",
        "formula": "AVG(close_date - created_date) WHERE stage = 'Closed Won'",
        "notes": "Mean elapsed calendar days from opportunity creation to Closed Won.",
    },
    "quota_attainment_pct": {
        "label": "Quota Attainment (%)",
        "formula": "Actual ARR Bookings / Period Quota ARR × 100",
        "notes": "Ratio of closed-won ARR bookings to assigned territory quota.",
    },
    "forecast_variance_pct": {
        "label": "Forecast vs. Actual Variance (%)",
        "formula": "(Actual ARR Bookings - Submitted Forecast ARR) / Submitted Forecast ARR × 100",
        "notes": "Negative values indicate over-forecasting (actuals missed submitted forecast).",
    },
    "exception_rate_pct": {
        "label": "Operational Exception Rate (%)",
        "formula": "Quotes with Open/Blocked Exceptions / Total Quotes × 100",
        "notes": "Percentage of commercial/enterprise quotes currently flagged with unresolved pricing, ARR, billing, or legal exceptions.",
    },
}


def get_executive_overview(
    db: Session,
    quarter: str | None = None,
    segment: str | None = None,
    territory_id: int | None = None,
) -> dict[str, Any]:
    ter_q = db.query(Territory)
    if segment and segment != "all":
        ter_q = ter_q.filter(Territory.segment == segment)
    if territory_id:
        ter_q = ter_q.filter(Territory.id == territory_id)
    matching_territories = ter_q.all()
    ter_ids = [t.id for t in matching_territories]
    ter_map = {t.id: t for t in matching_territories}

    if not ter_ids:
        return {"kpis": {}, "metric_definitions": METRIC_DEFINITIONS, "trends_by_quarter": [], "by_segment": [], "by_territory": []}

    # Active Installed ARR
    active_arr = (
        db.query(func.sum(Account.current_arr))
        .filter(Account.status == "Customer", Account.territory_id.in_(ter_ids))
        .scalar()
        or 0.0
    )

    # Opportunities filtered by territory + optional quarter
    opp_base = db.query(Opportunity).filter(Opportunity.territory_id.in_(ter_ids))
    closed_q = opp_base.filter(Opportunity.stage.in_(["Closed Won", "Closed Lost"]))
    if quarter and quarter != "all":
        closed_q = closed_q.filter(Opportunity.close_quarter == quarter)

    closed_opps = closed_q.all()
    won_opps = [o for o in closed_opps if o.stage == "Closed Won"]
    lost_opps = [o for o in closed_opps if o.stage == "Closed Lost"]

    bookings_arr = sum(o.acv_arr for o in won_opps)
    tcv_bookings = sum(o.tcv_bookings for o in won_opps)
    recognized_ytd = sum(o.recognized_revenue_ytd for o in won_opps)
    new_arr = sum(o.acv_arr for o in won_opps if o.opp_type == "New Business")
    expansion_arr = sum(o.acv_arr for o in won_opps if o.opp_type == "Expansion")
    renewal_arr = sum(o.acv_arr for o in won_opps if o.opp_type == "Renewal")

    win_rate = (len(won_opps) / len(closed_opps) * 100.0) if closed_opps else 0.0
    avg_cycle = (
        sum((o.close_date - o.created_date).days for o in won_opps) / len(won_opps)
        if won_opps
        else 0.0
    )

    # Open Pipeline
    open_opps = opp_base.filter(Opportunity.stage.notin_(["Closed Won", "Closed Lost"])).all()
    open_pipeline_arr = sum(o.acv_arr for o in open_opps)

    # Quarterly Forecasts for quota & forecast vs actual
    qf_query = db.query(QuarterlyForecast).filter(QuarterlyForecast.territory_id.in_(ter_ids))
    if quarter and quarter != "all":
        qf_query = qf_query.filter(QuarterlyForecast.quarter == quarter)
    qf_rows = qf_query.all()

    total_quota = sum(r.quota_arr for r in qf_rows)
    total_submitted_fcst = sum(r.submitted_forecast_arr for r in qf_rows)
    total_actual_qf = sum(r.actual_bookings_arr for r in qf_rows)

    latest_q_quota = sum(t.quarterly_quota for t in matching_territories)
    pipeline_coverage = (open_pipeline_arr / latest_q_quota) if latest_q_quota > 0 else 0.0
    quota_attainment = (total_actual_qf / total_quota * 100.0) if total_quota > 0 else 0.0
    forecast_variance = (
        ((total_actual_qf - total_submitted_fcst) / total_submitted_fcst * 100.0)
        if total_submitted_fcst > 0
        else 0.0
    )

    # Operational exception rate
    ter_opp_ids = [r[0] for r in db.query(Opportunity.id).filter(Opportunity.territory_id.in_(ter_ids)).all()]
    total_quotes = db.query(Quote).filter(Quote.opportunity_id.in_(ter_opp_ids)).count() if ter_opp_ids else 0
    open_exc_quotes = (
        db.query(func.count(func.distinct(ApprovalException.quote_id)))
        .filter(ApprovalException.opportunity_id.in_(ter_opp_ids), ApprovalException.status.in_(["Open", "Escalated"]))
        .scalar()
        or 0
    ) if ter_opp_ids else 0
    exception_rate = (open_exc_quotes / total_quotes * 100.0) if total_quotes > 0 else 0.0

    # Trends across all 8 quarters (respecting segment/territory filters)
    all_qf = db.query(QuarterlyForecast).filter(QuarterlyForecast.territory_id.in_(ter_ids)).all()
    by_q: dict[str, dict[str, Any]] = {}
    for r in all_qf:
        if r.quarter not in by_q:
            by_q[r.quarter] = {
                "quarter": r.quarter,
                "quota_arr": 0.0,
                "submitted_forecast_arr": 0.0,
                "weighted_pipeline_forecast_arr": 0.0,
                "actual_bookings_arr": 0.0,
                "actual_tcv_bookings": 0.0,
                "actual_new_arr": 0.0,
                "actual_expansion_arr": 0.0,
                "actual_renewal_arr": 0.0,
            }
        entry = by_q[r.quarter]
        entry["quota_arr"] += r.quota_arr
        entry["submitted_forecast_arr"] += r.submitted_forecast_arr
        entry["weighted_pipeline_forecast_arr"] += r.weighted_pipeline_forecast_arr
        entry["actual_bookings_arr"] += r.actual_bookings_arr
        entry["actual_tcv_bookings"] += r.actual_tcv_bookings
        entry["actual_new_arr"] += r.actual_new_arr
        entry["actual_expansion_arr"] += r.actual_expansion_arr
        entry["actual_renewal_arr"] += r.actual_renewal_arr

    trends_by_quarter = []
    for q_key in sorted(by_q.keys()):
        row = by_q[q_key]
        row["attainment_pct"] = round(row["actual_bookings_arr"] / row["quota_arr"] * 100.0, 1) if row["quota_arr"] else 0.0
        row["forecast_error_pct"] = (
            round((row["actual_bookings_arr"] - row["submitted_forecast_arr"]) / row["submitted_forecast_arr"] * 100.0, 1)
            if row["submitted_forecast_arr"]
            else 0.0
        )
        trends_by_quarter.append({k: round(v, 2) if isinstance(v, float) else v for k, v in row.items()})

    # Breakdown by segment and territory
    seg_agg: dict[str, dict[str, Any]] = {}
    ter_agg: dict[int, dict[str, Any]] = {}
    for r in qf_rows:
        t = ter_map[r.territory_id]
        if t.segment not in seg_agg:
            seg_agg[t.segment] = {"segment": t.segment, "quota_arr": 0.0, "actual_bookings_arr": 0.0, "submitted_forecast_arr": 0.0, "expansion_arr": 0.0, "renewal_arr": 0.0}
        seg_agg[t.segment]["quota_arr"] += r.quota_arr
        seg_agg[t.segment]["actual_bookings_arr"] += r.actual_bookings_arr
        seg_agg[t.segment]["submitted_forecast_arr"] += r.submitted_forecast_arr
        seg_agg[t.segment]["expansion_arr"] += r.actual_expansion_arr
        seg_agg[t.segment]["renewal_arr"] += r.actual_renewal_arr

        if t.id not in ter_agg:
            ter_agg[t.id] = {
                "territory_id": t.id,
                "code": t.code,
                "territory": t.name,
                "segment": t.segment,
                "region": t.region,
                "quota_arr": 0.0,
                "actual_bookings_arr": 0.0,
                "submitted_forecast_arr": 0.0,
                "open_pipeline_arr": 0.0,
            }
        ter_agg[t.id]["quota_arr"] += r.quota_arr
        ter_agg[t.id]["actual_bookings_arr"] += r.actual_bookings_arr
        ter_agg[t.id]["submitted_forecast_arr"] += r.submitted_forecast_arr

    for o in open_opps:
        if o.territory_id in ter_agg:
            ter_agg[o.territory_id]["open_pipeline_arr"] += o.acv_arr

    by_segment = []
    for s in seg_agg.values():
        s["attainment_pct"] = round(s["actual_bookings_arr"] / s["quota_arr"] * 100.0, 1) if s["quota_arr"] else 0.0
        s["forecast_variance_pct"] = (
            round((s["actual_bookings_arr"] - s["submitted_forecast_arr"]) / s["submitted_forecast_arr"] * 100.0, 1)
            if s["submitted_forecast_arr"]
            else 0.0
        )
        by_segment.append({k: round(v, 2) if isinstance(v, float) else v for k, v in s.items()})

    by_territory = []
    for t_row in ter_agg.values():
        t_row["attainment_pct"] = round(t_row["actual_bookings_arr"] / t_row["quota_arr"] * 100.0, 1) if t_row["quota_arr"] else 0.0
        t_row["forecast_variance_pct"] = (
            round((t_row["actual_bookings_arr"] - t_row["submitted_forecast_arr"]) / t_row["submitted_forecast_arr"] * 100.0, 1)
            if t_row["submitted_forecast_arr"]
            else 0.0
        )
        t_obj = ter_map[t_row["territory_id"]]
        t_row["pipeline_coverage"] = round(t_row["open_pipeline_arr"] / t_obj.quarterly_quota, 2) if t_obj.quarterly_quota else 0.0
        by_territory.append({k: round(v, 2) if isinstance(v, float) else v for k, v in t_row.items()})

    by_territory.sort(key=lambda x: x["actual_bookings_arr"], reverse=True)

    return {
        "filters": {"quarter": quarter or "all", "segment": segment or "all", "territory_id": territory_id},
        "kpis": {
            "active_arr": round(active_arr, 2),
            "bookings_arr": round(bookings_arr, 2),
            "tcv_bookings": round(tcv_bookings, 2),
            "recognized_revenue_ytd": round(recognized_ytd, 2),
            "open_pipeline_arr": round(open_pipeline_arr, 2),
            "pipeline_coverage": round(pipeline_coverage, 2),
            "win_rate_pct": round(win_rate, 1),
            "avg_sales_cycle_days": round(avg_cycle, 1),
            "quota_attainment_pct": round(quota_attainment, 1),
            "forecast_variance_pct": round(forecast_variance, 1),
            "new_bookings_arr": round(new_arr, 2),
            "expansion_bookings_arr": round(expansion_arr, 2),
            "renewal_bookings_arr": round(renewal_arr, 2),
            "exception_rate_pct": round(exception_rate, 1),
            "open_exception_quotes": int(open_exc_quotes),
            "total_quotes": int(total_quotes),
            "closed_won_count": len(won_opps),
            "closed_lost_count": len(lost_opps),
        },
        "metric_definitions": METRIC_DEFINITIONS,
        "trends_by_quarter": trends_by_quarter,
        "by_segment": by_segment,
        "by_territory": by_territory,
        "territories_list": [{"id": t.id, "code": t.code, "name": t.name, "segment": t.segment} for t in db.query(Territory).order_by(Territory.id).all()],
        "quarters_list": ["2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"],
    }


def export_executive_csv(
    db: Session,
    quarter: str | None = None,
    segment: str | None = None,
    territory_id: int | None = None,
) -> str:
    data = get_executive_overview(db, quarter=quarter, segment=segment, territory_id=territory_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Territory Code", "Territory", "Segment", "Region",
        "Quota ARR (USD)", "Submitted Forecast ARR (USD)", "Actual ARR Bookings (USD)",
        "Quota Attainment (%)", "Forecast Variance (%)", "Open Pipeline ARR (USD)", "Pipeline Coverage (x)",
    ])
    for row in data["by_territory"]:
        writer.writerow([
            row["code"], row["territory"], row["segment"], row["region"],
            row["quota_arr"], row["submitted_forecast_arr"], row["actual_bookings_arr"],
            row["attainment_pct"], row["forecast_variance_pct"], row["open_pipeline_arr"], row["pipeline_coverage"],
        ])
    return buf.getvalue()
