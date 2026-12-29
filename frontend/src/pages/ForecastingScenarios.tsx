import React, { useEffect, useState } from "react";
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
import { apiGet, apiPost, fmtCurrency, fmtPct } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import { StatusBadge } from "../components/StatusBadge";

interface ForecastingScenariosProps {
  initialTab?: "forecast" | "diagnostics" | "whatif";
}

export const ForecastingScenarios: React.FC<ForecastingScenariosProps> = ({ initialTab = "forecast" }) => {
  const [tab, setTab] = useState<"forecast" | "diagnostics" | "whatif">(initialTab);
  const [overview, setOverview] = useState<any>(null);
  const [diag, setDiag] = useState<any>(null);
  const [diagTer, setDiagTer] = useState("TER-NE-ENT");

  // What-If Scenario controls (clearly separated from holdout-validated forecast)
  const [wrDelta, setWrDelta] = useState(2.5);
  const [pipeDelta, setPipeDelta] = useState(10);
  const [addReps, setAddReps] = useState(2);
  const [cycleRed, setCycleRed] = useState(10);
  const [whatIf, setWhatIf] = useState<any>(null);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  useEffect(() => {
    apiGet<any>("/api/forecasting/overview").then(setOverview);
  }, []);

  useEffect(() => {
    apiGet<any>(`/api/forecasting/diagnostics?territory_code=${diagTer}`).then(setDiag);
  }, [diagTer]);

  useEffect(() => {
    apiPost<any>("/api/forecasting/what-if", {
      win_rate_delta_pp: wrDelta,
      pipeline_volume_delta_pct: pipeDelta,
      additional_ramped_reps: addReps,
      cycle_time_reduction_pct: cycleRed,
    })
      .then(setWhatIf)
      .catch(() => {});
  }, [wrDelta, pipeDelta, addReps, cycleRed]);

  if (!overview || !diag) return <div className="panel">Loading Forecasting & Scenario Analytics...</div>;

  const he = overview.holdout_evaluation;
  const live = overview.live_forward_projection;

  return (
    <div>
      <div className="grid-kpi">
        <MetricCard
          label="2027-Q1 Calibrated Forecast"
          value={fmtCurrency(live.calibrated_forecast_arr, true)}
          subtext={`Projected attainment: ${live.projected_attainment_pct}% of ${fmtCurrency(live.quota_arr, true)}`}
        />
        <MetricCard
          label="Calibrated Model Holdout WAPE"
          value={fmtPct(he.calibrated_model.wape_pct)}
          subtext={`vs. Raw Submitted ${fmtPct(he.raw_submitted_forecast.wape_pct)} (${he.observations} obs)`}
          tone="ok"
        />
        <MetricCard
          label="Calibrated Holdout Bias"
          value={`${he.calibrated_model.bias_pct > 0 ? "+" : ""}${fmtPct(he.calibrated_model.bias_pct)}`}
          subtext={`vs. Raw Submitted ${he.raw_submitted_forecast.bias_pct > 0 ? "+" : ""}${fmtPct(he.raw_submitted_forecast.bias_pct)}`}
        />
        <MetricCard
          label="NE Forecast Deterioration"
          value={`+${diag.deterioration_comparison.wape_degradation_pp} pp WAPE`}
          subtext={`Bias shifted to +${diag.deterioration_comparison.deteriorated_2026q3_to_2026q4.bias_pct}% in Q3-Q4`}
          tone="err"
        />
      </div>

      <div className="tabs">
        <button type="button" className={`tab-btn ${tab === "forecast" ? "active" : ""}`} onClick={() => setTab("forecast")}>
          Holdout-Validated Forecast Model
        </button>
        <button type="button" className={`tab-btn ${tab === "diagnostics" ? "active" : ""}`} onClick={() => setTab("diagnostics")}>
          Scenario 1: Regional Forecast Deterioration
        </button>
        <button type="button" className={`tab-btn ${tab === "whatif" ? "active" : ""}`} onClick={() => setTab("whatif")}>
          What-If Scenario Simulations (Separated)
        </button>
      </div>

      {tab === "forecast" && (
        <div>
          <div className="callout">
            <strong>Methodological Integrity (POL-FCST-001):</strong> Holdout metrics above are computed on 6 strictly chronological holdout quarters (2025-Q3–2026-Q4, 72 territory-quarters) using expanding past training windows (&lt; Q_t). The exact same EWMA realization-calibrated model produces the live 2027-Q1 forecast below.
          </div>

          <div className="panel">
            <div className="panel-header">
              <div>
                <h3 className="panel-title">Historical Actuals vs. Raw Submitted vs. Calibrated Model Forecast (ARR)</h3>
                <p className="panel-subtitle">Quarterly bookings comparison across all 12 territories</p>
              </div>
            </div>
            <div style={{ width: "100%", height: 280 }}>
              <ResponsiveContainer>
                <ComposedChart data={overview.quarterly_series} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="quarter" tick={{ fontSize: 11.5 }} />
                  <YAxis tickFormatter={(v) => `$${(v / 1e6).toFixed(0)}M`} tick={{ fontSize: 11.5 }} />
                  <Tooltip formatter={(val: number) => fmtCurrency(val)} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="actual_bookings_arr" name="Actual Bookings ARR" fill="#163a63" radius={[3, 3, 0, 0]} />
                  <Line type="monotone" dataKey="submitted_forecast_arr" name="Raw Submitted Forecast" stroke="#b45309" strokeWidth={2} />
                  <Line type="monotone" dataKey="calibrated_model_forecast_arr" name="Calibrated Model Forecast" stroke="#1d5fa7" strokeWidth={2.5} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h3 className="panel-title">2027-Q1 Live Calibrated Projection & Holdout Error by Territory</h3>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Territory</th>
                    <th>Segment</th>
                    <th className="num-col">2027-Q1 Quota</th>
                    <th className="num-col">Unweighted Pipe</th>
                    <th className="num-col">CRM Weighted</th>
                    <th className="num-col">Realization Factor</th>
                    <th className="num-col">Calibrated 2027-Q1</th>
                    <th className="num-col">Holdout WAPE</th>
                    <th className="num-col">Holdout Bias</th>
                  </tr>
                </thead>
                <tbody>
                  {overview.by_territory.map((t: any) => (
                    <tr key={t.territory_code} className={t.territory_code === "TER-NE-ENT" ? "row-selected" : ""}>
                      <td><strong>{t.territory}</strong></td>
                      <td>{t.segment}</td>
                      <td className="num-col">{fmtCurrency(t.q1_2027_quota_arr)}</td>
                      <td className="num-col">{fmtCurrency(t.open_pipeline_unweighted_arr)}</td>
                      <td className="num-col">{fmtCurrency(t.crm_weighted_pipeline_arr)}</td>
                      <td className="num-col mono">{t.realization_factor}x</td>
                      <td className="num-col" style={{ fontWeight: 700 }}>{fmtCurrency(t.calibrated_forecast_arr)}</td>
                      <td className="num-col" style={{ color: t.holdout_submitted_wape_pct > 12 ? "var(--err-text)" : "inherit", fontWeight: t.holdout_submitted_wape_pct > 12 ? 700 : 400 }}>
                        {fmtPct(t.holdout_submitted_wape_pct)}
                      </td>
                      <td className="num-col">{t.holdout_submitted_bias_pct > 0 ? "+" : ""}{fmtPct(t.holdout_submitted_bias_pct)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "diagnostics" && (
        <div>
          <div className="panel" style={{ padding: "12px 16px" }}>
            <div className="controls-row" style={{ justifyContent: "space-between" }}>
              <div>
                <strong>Scenario 1 — Regional Forecast Deterioration Investigation:</strong> Inspecting{" "}
                <strong>{diag.territory.name}</strong> (Manager: {diag.territory.manager})
              </div>
              <select className="select-input" value={diagTer} onChange={(e) => setDiagTer(e.target.value)} aria-label="Select territory for forecast diagnostics">
                {overview.by_territory.map((t: any) => (
                  <option key={t.territory_code} value={t.territory_code}>{t.territory} (WAPE {t.holdout_submitted_wape_pct}%)</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid-kpi">
            <MetricCard
              label="Baseline WAPE (Q1'25–Q2'26)"
              value={fmtPct(diag.deterioration_comparison.baseline_2025q1_to_2026q2.wape_pct)}
              subtext={`Bias: ${diag.deterioration_comparison.baseline_2025q1_to_2026q2.bias_pct > 0 ? "+" : ""}${diag.deterioration_comparison.baseline_2025q1_to_2026q2.bias_pct}%`}
              tone="ok"
            />
            <MetricCard
              label="Trailing 2Q WAPE (Q3–Q4'26)"
              value={fmtPct(diag.deterioration_comparison.deteriorated_2026q3_to_2026q4.wape_pct)}
              subtext={`Over-forecast bias: +${diag.deterioration_comparison.deteriorated_2026q3_to_2026q4.bias_pct}%`}
              tone="err"
            />
            <MetricCard
              label="Late-Stage Aging"
              value={`${diag.root_cause_metrics.late_stage_avg_days} days`}
              subtext={`${diag.root_cause_metrics.aging_multiple}x peer benchmark (${diag.root_cause_metrics.segment_peer_avg_days}d)`}
              tone="err"
            />
            <MetricCard
              label="Win-Rate Compression"
              value={`${diag.root_cause_metrics.trailing_2q_win_rate_pct}%`}
              subtext={`Down from ${diag.root_cause_metrics.baseline_win_rate_pct}% prior 4Q baseline`}
              tone="warn"
            />
          </div>

          <div className="grid-2">
            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">{diag.territory.name} — Submitted Forecast vs. Actual Bookings</h3>
              </div>
              <div style={{ width: "100%", height: 240 }}>
                <ResponsiveContainer>
                  <BarChart data={diag.quarterly_history}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="quarter" tick={{ fontSize: 11 }} />
                    <YAxis tickFormatter={(v) => `$${(v / 1e6).toFixed(1)}M`} tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(v: number) => fmtCurrency(v)} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="submitted_forecast_arr" name="Submitted Forecast" fill="#b45309" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="actual_bookings_arr" name="Actual Bookings" fill="#1d5fa7" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Quantified Open Weighted Pipeline Overstatement</h3>
              </div>
              <table className="data-table">
                <tbody>
                  <tr>
                    <td>Raw CRM Weighted Open Pipeline</td>
                    <td className="num-col" style={{ fontWeight: 700 }}>{fmtCurrency(diag.weighted_pipeline_attribution.raw_crm_weighted_pipeline_arr)}</td>
                  </tr>
                  <tr>
                    <td>Driver 1: CRM Hygiene Inflation ({diag.root_cause_metrics.past_due_deals_count} past-due / {diag.root_cause_metrics.hygiene_defect_deals_count} defective)</td>
                    <td className="num-col" style={{ color: "var(--err-text)" }}>-{fmtCurrency(diag.weighted_pipeline_attribution.driver_1_crm_hygiene_inflation_arr)}</td>
                  </tr>
                  <tr>
                    <td>Driver 2: Stalled Deal Slippage ({diag.root_cause_metrics.stalled_deals_count} stalled &gt;45d)</td>
                    <td className="num-col" style={{ color: "var(--err-text)" }}>-{fmtCurrency(diag.weighted_pipeline_attribution.driver_2_stalled_deal_slippage_arr)}</td>
                  </tr>
                  <tr>
                    <td>Driver 3: Uncalibrated Stage Conversion Weights</td>
                    <td className="num-col" style={{ color: "var(--err-text)" }}>-{fmtCurrency(diag.weighted_pipeline_attribution.driver_3_uncalibrated_stage_weights_arr)}</td>
                  </tr>
                  <tr>
                    <td><strong>Total Quantified Overstatement</strong></td>
                    <td className="num-col" style={{ color: "var(--err-text)", fontWeight: 700 }}>-{fmtCurrency(diag.weighted_pipeline_attribution.total_estimated_overstatement_arr)}</td>
                  </tr>
                  <tr>
                    <td><strong>Hygiene & Conversion-Adjusted Pipeline</strong></td>
                    <td className="num-col" style={{ color: "var(--ok-text)", fontWeight: 700 }}>{fmtCurrency(diag.weighted_pipeline_attribution.hygiene_and_conversion_adjusted_pipeline_arr)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h3 className="panel-title">Actionable Corrective Improvement Plan</h3>
            </div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Priority</th>
                  <th>Corrective Action</th>
                  <th>Quantified Impact</th>
                  <th>Owner</th>
                  <th>Policy</th>
                </tr>
              </thead>
              <tbody>
                {diag.actionable_improvement_plan.map((item: any, idx: number) => (
                  <tr key={idx}>
                    <td><StatusBadge value={item.priority === "P1" ? "P1-Critical" : "P2-High"} /></td>
                    <td style={{ fontWeight: 500 }}>{item.action}</td>
                    <td>{item.quantified_impact}</td>
                    <td>{item.owner}</td>
                    <td className="mono">{item.policy_ref}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "whatif" && (
        <div>
          <div className="callout callout-warn">
            <strong>What-If Sensitivity Simulation (Not an Empirical Forecast):</strong> Controls below model hypothetical changes relative to the holdout-validated 2027-Q1 calibrated baseline ({fmtCurrency(live.calibrated_forecast_arr)}).
          </div>
          <div className="grid-2">
            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Scenario Sensitivity Levers</h3>
              </div>
              <div className="form-field">
                <label><span>Win-Rate Shift (percentage points)</span><strong className="mono">{wrDelta > 0 ? "+" : ""}{wrDelta} pp</strong></label>
                <input type="range" min={-8} max={10} step={0.5} value={wrDelta} onChange={(e) => setWrDelta(Number(e.target.value))} />
              </div>
              <div className="form-field">
                <label><span>Pipeline Volume Shift (%)</span><strong className="mono">{pipeDelta > 0 ? "+" : ""}{pipeDelta}%</strong></label>
                <input type="range" min={-20} max={35} step={5} value={pipeDelta} onChange={(e) => setPipeDelta(Number(e.target.value))} />
              </div>
              <div className="form-field">
                <label><span>Additional Fully Ramped AEs</span><strong className="mono">+{addReps} AEs</strong></label>
                <input type="range" min={0} max={8} step={1} value={addReps} onChange={(e) => setAddReps(Number(e.target.value))} />
              </div>
              <div className="form-field">
                <label><span>Sales Cycle Reduction (%)</span><strong className="mono">{cycleRed}%</strong></label>
                <input type="range" min={-10} max={25} step={5} value={cycleRed} onChange={(e) => setCycleRed(Number(e.target.value))} />
              </div>
            </div>

            {whatIf && (
              <div className="panel">
                <div className="panel-header">
                  <h3 className="panel-title">Simulated Quarterly Bookings Outcome</h3>
                  <StatusBadge value="What-If Simulation" />
                </div>
                <div className="grid-2" style={{ gap: 10 }}>
                  <MetricCard label="Calibrated Baseline" value={fmtCurrency(whatIf.baseline_calibrated_forecast_arr, true)} />
                  <MetricCard label="Simulated Bookings" value={fmtCurrency(whatIf.simulated_quarterly_bookings_arr, true)} tone={whatIf.delta_vs_baseline_arr >= 0 ? "ok" : "err"} />
                  <MetricCard
                    label="Delta vs. Baseline"
                    value={`${whatIf.delta_vs_baseline_arr >= 0 ? "+" : ""}${fmtCurrency(whatIf.delta_vs_baseline_arr, true)}`}
                    subtext={`${whatIf.delta_vs_baseline_pct >= 0 ? "+" : ""}${whatIf.delta_vs_baseline_pct}%`}
                    tone={whatIf.delta_vs_baseline_arr >= 0 ? "ok" : "err"}
                  />
                  <MetricCard label="Simulated Attainment" value={fmtPct(whatIf.simulated_quota_attainment_pct)} />
                </div>
                <div className="callout" style={{ marginBottom: 0, fontSize: 12 }}>
                  {whatIf.disclaimer}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
