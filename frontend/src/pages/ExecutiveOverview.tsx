import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet, fmtCurrency, fmtPct } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import { StatusBadge } from "../components/StatusBadge";

interface ExecutiveOverviewProps {
  onLaunchScenario: (scenario: 1 | 2 | 3 | 4) => void;
}

export const ExecutiveOverview: React.FC<ExecutiveOverviewProps> = ({ onLaunchScenario }) => {
  const [quarter, setQuarter] = useState("2026-Q4");
  const [segment, setSegment] = useState("all");
  const [territoryId, setTerritoryId] = useState<string>("all");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    const params = new URLSearchParams();
    params.set("quarter", quarter);
    params.set("segment", segment);
    if (territoryId !== "all") params.set("territory_id", territoryId);
    apiGet<any>(`/api/executive/overview?${params.toString()}`)
      .then((res) => {
        if (active) {
          setData(res);
          setError(null);
        }
      })
      .catch((e) => active && setError(e.message))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [quarter, segment, territoryId]);

  const handleExport = () => {
    const params = new URLSearchParams({ quarter, segment });
    if (territoryId !== "all") params.set("territory_id", territoryId);
    window.open(`/api/executive/export?${params.toString()}`, "_blank");
  };

  if (loading && !data) {
    return <div className="panel">Loading executive revenue overview...</div>;
  }
  if (error) {
    return <div className="callout callout-err">Error loading overview: {error}</div>;
  }
  if (!data) return null;

  const k = data.kpis;
  const defs = data.metric_definitions;

  return (
    <div>
      {/* Guided Four Scenarios Strip */}
      <div className="scenario-strip">
        <button type="button" className="scenario-btn" onClick={() => onLaunchScenario(1)}>
          <div className="scenario-btn-kicker">Scenario 1 — Forecast Accuracy</div>
          <div className="scenario-btn-title">Northeast Enterprise Forecast Miss</div>
          <div className="scenario-btn-desc">Inspect stage aging, conversion drift & CRM hygiene inflation.</div>
        </button>
        <button type="button" className="scenario-btn" onClick={() => onLaunchScenario(2)}>
          <div className="scenario-btn-kicker">Scenario 2 — Commercial Capacity</div>
          <div className="scenario-btn-title">Commercial Central Overload</div>
          <div className="scenario-btn-desc">Simulate account redistribution & 6-month new-hire ramp.</div>
        </button>
        <button type="button" className="scenario-btn" onClick={() => onLaunchScenario(3)}>
          <div className="scenario-btn-kicker">Scenario 3 — Quote-to-Cash</div>
          <div className="scenario-btn-title">Blocked Deal OPP-1042 (Apex Meridian)</div>
          <div className="scenario-btn-desc">Resolve 28% discount, $18K ARR gap & billing date mismatch.</div>
        </button>
        <button type="button" className="scenario-btn" onClick={() => onLaunchScenario(4)}>
          <div className="scenario-btn-kicker">Scenario 4 — Enterprise GTM</div>
          <div className="scenario-btn-title">Northstar Capital Expansion</div>
          <div className="scenario-btn-desc">Map buying committee, bottlenecks & illustrative workflow ROI.</div>
        </button>
      </div>

      {/* Filters & Export */}
      <div className="panel" style={{ padding: "12px 16px" }}>
        <div className="controls-row" style={{ justifyContent: "space-between" }}>
          <div className="controls-row">
            <label style={{ fontSize: 12, fontWeight: 600, color: "var(--charcoal-600)" }}>
              Period
              <select
                className="select-input"
                style={{ marginLeft: 8 }}
                value={quarter}
                onChange={(e) => setQuarter(e.target.value)}
                aria-label="Filter by quarter"
              >
                <option value="all">All 8 Quarters (24 Months)</option>
                {(data.quarters_list || []).map((q: string) => (
                  <option key={q} value={q}>
                    {q}
                  </option>
                ))}
              </select>
            </label>

            <label style={{ fontSize: 12, fontWeight: 600, color: "var(--charcoal-600)" }}>
              Segment
              <select
                className="select-input"
                style={{ marginLeft: 8 }}
                value={segment}
                onChange={(e) => {
                  setSegment(e.target.value);
                  setTerritoryId("all");
                }}
                aria-label="Filter by segment"
              >
                <option value="all">All Segments</option>
                <option value="Enterprise">Enterprise</option>
                <option value="Mid-Market">Mid-Market</option>
                <option value="Commercial">Commercial</option>
              </select>
            </label>

            <label style={{ fontSize: 12, fontWeight: 600, color: "var(--charcoal-600)" }}>
              Territory
              <select
                className="select-input"
                style={{ marginLeft: 8 }}
                value={territoryId}
                onChange={(e) => setTerritoryId(e.target.value)}
                aria-label="Filter by territory"
              >
                <option value="all">All Territories</option>
                {(data.territories_list || [])
                  .filter((t: any) => segment === "all" || t.segment === segment)
                  .map((t: any) => (
                    <option key={t.id} value={String(t.id)}>
                      {t.name}
                    </option>
                  ))}
              </select>
            </label>
          </div>

          <button type="button" className="btn" onClick={handleExport}>
            <Download size={14} />
            <span>Export CSV Report</span>
          </button>
        </div>
      </div>

      {/* KPI Grid — Strict Accounting Separation */}
      <div className="grid-kpi">
        <MetricCard
          label="Active Installed ARR"
          value={fmtCurrency(k.active_arr, true)}
          subtext="Customer recurring run-rate"
          definition={defs.active_arr}
        />
        <MetricCard
          label="Period Bookings (ARR)"
          value={fmtCurrency(k.bookings_arr, true)}
          subtext={`New ${fmtCurrency(k.new_bookings_arr, true)} | Exp ${fmtCurrency(k.expansion_bookings_arr, true)}`}
          definition={defs.bookings_arr}
        />
        <MetricCard
          label="TCV Bookings (Multi-Year)"
          value={fmtCurrency(k.tcv_bookings, true)}
          subtext={`2026 YTD Rec. Rev (period deals): ${fmtCurrency(k.recognized_revenue_ytd, true)}`}
          definition={defs.tcv_bookings}
        />
        <MetricCard
          label="Open Pipeline (Unweighted)"
          value={fmtCurrency(k.open_pipeline_arr, true)}
          subtext={`Coverage: ${k.pipeline_coverage}x quarterly quota`}
          definition={defs.open_pipeline_arr}
        />
        <MetricCard
          label="Quota Attainment"
          value={fmtPct(k.quota_attainment_pct)}
          subtext={`Forecast variance: ${k.forecast_variance_pct > 0 ? "+" : ""}${fmtPct(k.forecast_variance_pct)}`}
          tone={k.quota_attainment_pct >= 95 ? "ok" : k.quota_attainment_pct >= 80 ? "warn" : "err"}
          definition={defs.quota_attainment_pct}
        />
        <MetricCard
          label="Win Rate & Sales Cycle"
          value={fmtPct(k.win_rate_pct)}
          subtext={`Avg cycle: ${k.avg_sales_cycle_days}d (${k.closed_won_count}W / ${k.closed_lost_count}L)`}
          definition={defs.win_rate_pct}
        />
        <MetricCard
          label="Renewals & Expansion"
          value={fmtCurrency(k.renewal_bookings_arr + k.expansion_bookings_arr, true)}
          subtext={`Renewals ${fmtCurrency(k.renewal_bookings_arr, true)} | Exp ${fmtCurrency(k.expansion_bookings_arr, true)}`}
          definition={defs.bookings_arr}
        />
        <MetricCard
          label="Order Exception Rate"
          value={fmtPct(k.exception_rate_pct)}
          subtext={`${k.open_exception_quotes} open exception quote(s) of ${k.total_quotes}`}
          tone={k.exception_rate_pct > 5 ? "warn" : "ok"}
          definition={defs.exception_rate_pct}
        />
      </div>

      {/* Charts */}
      <div className="grid-2">
        <div className="panel">
          <div className="panel-header">
            <div>
              <h3 className="panel-title">Quarterly Bookings vs. Forecast & Quota (ARR)</h3>
              <p className="panel-subtitle">Actual Closed-Won ARR vs. Mid-Quarter Submitted Forecast and Territory Quota</p>
            </div>
          </div>
          <div style={{ width: "100%", height: 270 }}>
            <ResponsiveContainer>
              <ComposedChart data={data.trends_by_quarter} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="quarter" tick={{ fontSize: 11.5 }} />
                <YAxis tickFormatter={(v) => `$${(v / 1e6).toFixed(0)}M`} tick={{ fontSize: 11.5 }} />
                <Tooltip formatter={(val: number) => fmtCurrency(val)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="actual_bookings_arr" name="Actual Bookings ARR" fill="#1d5fa7" radius={[3, 3, 0, 0]} />
                <Line type="monotone" dataKey="submitted_forecast_arr" name="Submitted Forecast" stroke="#b45309" strokeWidth={2} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="quota_arr" name="Quota Target" stroke="#334155" strokeWidth={2} strokeDasharray="4 4" dot={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <div>
              <h3 className="panel-title">Bookings Composition by Motion (ARR)</h3>
              <p className="panel-subtitle">New Business, Expansion, and Renewal ARR across 8 quarters</p>
            </div>
          </div>
          <div style={{ width: "100%", height: 270 }}>
            <ResponsiveContainer>
              <BarChart data={data.trends_by_quarter} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="quarter" tick={{ fontSize: 11.5 }} />
                <YAxis tickFormatter={(v) => `$${(v / 1e6).toFixed(0)}M`} tick={{ fontSize: 11.5 }} />
                <Tooltip formatter={(val: number) => fmtCurrency(val)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="actual_new_arr" name="New Business ARR" stackId="a" fill="#163a63" />
                <Bar dataKey="actual_expansion_arr" name="Expansion ARR" stackId="a" fill="#1d5fa7" />
                <Bar dataKey="actual_renewal_arr" name="Renewal ARR" stackId="a" fill="#7aa6d6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Territory Performance Table */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h3 className="panel-title">Territory Performance & Forecast Accuracy ({quarter === "all" ? "24-Month Cumulative" : quarter})</h3>
            <p className="panel-subtitle">Click info icons on KPI cards above to inspect exact SQL metric formulas. Bookings ARR and Open Pipeline are never conflated.</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Territory</th>
                <th>Segment</th>
                <th className="num-col">Quota ARR</th>
                <th className="num-col">Submitted Forecast</th>
                <th className="num-col">Actual ARR Bookings</th>
                <th className="num-col">Attainment</th>
                <th className="num-col">Fcst Variance</th>
                <th className="num-col">Open Pipeline</th>
                <th className="num-col">Coverage</th>
              </tr>
            </thead>
            <tbody>
              {(data.by_territory || []).map((row: any) => (
                <tr key={row.code}>
                  <td className="mono">{row.code}</td>
                  <td style={{ fontWeight: 600 }}>{row.territory}</td>
                  <td>{row.segment}</td>
                  <td className="num-col">{fmtCurrency(row.quota_arr)}</td>
                  <td className="num-col">{fmtCurrency(row.submitted_forecast_arr)}</td>
                  <td className="num-col" style={{ fontWeight: 600 }}>{fmtCurrency(row.actual_bookings_arr)}</td>
                  <td className="num-col">
                    <StatusBadge value={`${row.attainment_pct}%`} />
                  </td>
                  <td className="num-col" style={{ color: row.forecast_variance_pct < -12 ? "var(--err-text)" : "inherit", fontWeight: row.forecast_variance_pct < -12 ? 600 : 400 }}>
                    {row.forecast_variance_pct > 0 ? "+" : ""}
                    {fmtPct(row.forecast_variance_pct)}
                  </td>
                  <td className="num-col">{fmtCurrency(row.open_pipeline_arr)}</td>
                  <td className="num-col">{row.pipeline_coverage}x</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
