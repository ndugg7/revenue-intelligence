import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiGet, apiPost, fmtCurrency, fmtPct } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import { StatusBadge } from "../components/StatusBadge";

interface CommercialSalesOpsProps {
  initialTab?: "capacity" | "simulator" | "roster" | "routing";
}

export const CommercialSalesOps: React.FC<CommercialSalesOpsProps> = ({ initialTab = "capacity" }) => {
  const [tab, setTab] = useState<"capacity" | "simulator" | "roster" | "routing">(initialTab);
  const [cap, setCap] = useState<any>(null);
  const [roster, setRoster] = useState<any>(null);
  const [routing, setRouting] = useState<any>(null);
  const [headcount, setHeadcount] = useState<any>(null);

  // Simulator controls (Scenario 2 default: Commercial Central -> Commercial South)
  const [srcCode, setSrcCode] = useState("TER-COM-CEN");
  const [tgtCode, setTgtCode] = useState("TER-COM-S");
  const [transferN, setTransferN] = useState(45);
  const [addHires, setAddHires] = useState(2);
  const [rampMonths, setRampMonths] = useState(6);
  const [qAhead, setQAhead] = useState(1);
  const [simResult, setSimResult] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  const loadData = async () => {
    const [c, r, lr, hc] = await Promise.all([
      apiGet<any>("/api/salesops/territories"),
      apiGet<any>("/api/salesops/roster"),
      apiGet<any>("/api/salesops/lead-routing?only_exceptions=true"),
      apiGet<any>("/api/salesops/headcount"),
    ]);
    setCap(c);
    setRoster(r);
    setRouting(lr);
    setHeadcount(hc);
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (srcCode === tgtCode) return;
    apiPost<any>("/api/salesops/simulate", {
      source_territory_code: srcCode,
      target_territory_code: tgtCode,
      accounts_to_transfer: transferN,
      additional_hires: addHires,
      ramp_months: rampMonths,
      quarters_ahead: qAhead,
    })
      .then(setSimResult)
      .catch(() => {});
  }, [srcCode, tgtCode, transferN, addHires, rampMonths, qAhead]);

  const handleFixLead = async (leadId: number, leadCode: string) => {
    await apiPost(`/api/salesops/lead-routing/${leadId}/fix`, {
      actor: "Liam O'Donnell (SalesOps)",
      reason: "Corrected territory routing per POL-ROUT-001",
    });
    setMsg(`Re-routed ${leadCode} to expected territory AE and logged audit record.`);
    await loadData();
  };

  if (!cap || !roster || !routing || !headcount) {
    return <div className="panel">Loading Commercial Sales Operations...</div>;
  }

  const overloaded = cap.territories.filter((t: any) => t.status === "Overloaded");

  return (
    <div>
      {msg && <div className="callout callout-ok">{msg}</div>}

      <div className="grid-kpi">
        <MetricCard label="Active AEs" value={String(roster.summary.active_aes)} subtext={`${roster.summary.ramping_aes} currently ramping`} />
        <MetricCard label="Effective Ramped Capacity" value={`${roster.summary.effective_ramped_aes} FTE`} subtext="Weighted by 6-month ramp curve" />
        <MetricCard label="Overloaded Territories" value={String(overloaded.length)} subtext={overloaded.map((o: any) => o.name).join(", ") || "None"} tone={overloaded.length > 0 ? "err" : "ok"} />
        <MetricCard label="Lead Routing Accuracy" value={fmtPct(routing.summary.routing_accuracy_pct)} subtext={`${routing.summary.misrouted_leads} misrouted | ${routing.summary.unassigned_leads} unassigned`} tone="warn" />
        <MetricCard label="Open / Offer Headcount" value={String(headcount.summary.open_or_offer)} subtext={`+${fmtCurrency(headcount.summary.planned_incremental_quarterly_quota, true)} planned qtr quota`} />
      </div>

      <div className="tabs">
        <button type="button" className={`tab-btn ${tab === "capacity" ? "active" : ""}`} onClick={() => setTab("capacity")}>
          Territory Capacity & Headcount
        </button>
        <button type="button" className={`tab-btn ${tab === "simulator" ? "active" : ""}`} onClick={() => setTab("simulator")}>
          Territory Redistribution Simulator (Scenario 2)
        </button>
        <button type="button" className={`tab-btn ${tab === "roster" ? "active" : ""}`} onClick={() => setTab("roster")}>
          Sales Roster & Ramp ({roster.roster.length})
        </button>
        <button type="button" className={`tab-btn ${tab === "routing" ? "active" : ""}`} onClick={() => setTab("routing")}>
          Lead Routing Exceptions ({routing.summary.misrouted_leads})
        </button>
      </div>

      {tab === "capacity" && (
        <div>
          <div className="panel">
            <div className="panel-header">
              <div>
                <h3 className="panel-title">Territory Account Capacity Utilization (% of Policy Target)</h3>
                <p className="panel-subtitle">Policy POL-TER-001 flags territories exceeding 125% of target active accounts per effective ramped rep as Overloaded.</p>
              </div>
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setTab("simulator")}>
                Open Scenario 2 Simulator
              </button>
            </div>
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer>
                <BarChart data={cap.territories} margin={{ top: 10, right: 20, left: 4, bottom: 28 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="code" tick={{ fontSize: 11 }} angle={-18} textAnchor="end" />
                  <YAxis tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v: number) => `${v}%`} />
                  <ReferenceLine y={125} stroke="#a61b1b" strokeDasharray="4 4" label={{ value: "125% Overload Cap", position: "insideTopRight", fontSize: 11, fill: "#a61b1b" }} />
                  <ReferenceLine y={80} stroke="#146c43" strokeDasharray="3 3" />
                  <Bar dataKey="capacity_utilization_pct" name="Capacity Utilization %" fill="#1d5fa7" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="panel">
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Territory</th>
                    <th>Segment</th>
                    <th className="num-col">AEs (Eff. Ramped)</th>
                    <th className="num-col">Active Accts</th>
                    <th className="num-col">Accts / Eff. Rep</th>
                    <th className="num-col">Util %</th>
                    <th className="num-col">2Q Win Rate</th>
                    <th className="num-col">Lead SLA Breach</th>
                    <th className="num-col">Open Reqs</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {cap.territories.map((t: any) => (
                    <tr key={t.code} className={t.code === "TER-COM-CEN" ? "row-selected" : ""}>
                      <td>
                        <strong>{t.name}</strong>
                        <div className="mono" style={{ fontSize: 11, color: "var(--charcoal-500)" }}>{t.code}</div>
                      </td>
                      <td>{t.segment}</td>
                      <td className="num-col">{t.headcount} ({t.effective_ramped_reps})</td>
                      <td className="num-col">{t.active_accounts}</td>
                      <td className="num-col">{t.accounts_per_eff_rep} / {t.target_accounts_per_rep}</td>
                      <td className="num-col" style={{ fontWeight: 600 }}>{fmtPct(t.capacity_utilization_pct)}</td>
                      <td className="num-col">{fmtPct(t.trailing_2q_win_rate_pct)}</td>
                      <td className="num-col">{fmtPct(t.lead_sla_breach_pct)}</td>
                      <td className="num-col">{t.open_hiring_reqs}</td>
                      <td><StatusBadge value={t.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Headcount & Hiring Tracker */}
          <div className="panel">
            <div className="panel-header">
              <div>
                <h3 className="panel-title">Hiring Plan & Ramp Schedule Tracker</h3>
                <p className="panel-subtitle">Standard 6-month productivity ramp: M1 0% | M2 15% | M3 35% | M4 60% | M5 80% | M6 100% (POL-ONB-001)</p>
              </div>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Req Code</th>
                    <th>Territory</th>
                    <th>Role Title</th>
                    <th>Type</th>
                    <th>Target Start</th>
                    <th className="num-col">Ramp</th>
                    <th className="num-col">Quarterly Quota</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {headcount.hiring_plans.map((h: any) => (
                    <tr key={h.req_code}>
                      <td className="mono">{h.req_code}</td>
                      <td><strong>{h.territory}</strong></td>
                      <td>{h.role_title}</td>
                      <td>{h.req_type}</td>
                      <td className="mono">{h.target_start_date}</td>
                      <td className="num-col">{h.ramp_months} mo</td>
                      <td className="num-col">{fmtCurrency(h.target_quarterly_quota)}</td>
                      <td><StatusBadge value={h.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "simulator" && (
        <div>
          <div className="callout">
            <strong>Scenario 2 — Commercial Territory Imbalance (What-If Capacity Simulator):</strong> Commercial Central carries{" "}
            <strong>{cap.territories.find((t: any) => t.code === "TER-COM-CEN")?.accounts_per_eff_rep} accounts per effective rep</strong>{" "}
            against a 38-account policy cap while Commercial South and West hold slack capacity. Adjust account transfer, hires, and ramp length below to observe immediate Q+1 vs. steady-state trade-offs.
          </div>

          <div className="grid-2">
            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Simulation Parameters</h3>
              </div>
              <div className="form-field">
                <label>Source (Overloaded) Territory</label>
                <select className="select-input" value={srcCode} onChange={(e) => setSrcCode(e.target.value)} aria-label="Source territory">
                  {cap.territories.map((t: any) => (
                    <option key={t.code} value={t.code}>{t.name} ({t.capacity_utilization_pct}% util)</option>
                  ))}
                </select>
              </div>
              <div className="form-field">
                <label>Receiving (Slack) Territory</label>
                <select className="select-input" value={tgtCode} onChange={(e) => setTgtCode(e.target.value)} aria-label="Target territory">
                  {cap.territories.filter((t: any) => t.code !== srcCode).map((t: any) => (
                    <option key={t.code} value={t.code}>{t.name} ({t.capacity_utilization_pct}% util)</option>
                  ))}
                </select>
              </div>
              <div className="form-field">
                <label><span>Accounts to Transfer</span><strong className="mono">{transferN} accounts</strong></label>
                <input type="range" min={0} max={90} step={5} value={transferN} onChange={(e) => setTransferN(Number(e.target.value))} />
              </div>
              <div className="form-field">
                <label><span>Additional Planned AE Hires</span><strong className="mono">+{addHires} reps</strong></label>
                <input type="range" min={0} max={4} step={1} value={addHires} onChange={(e) => setAddHires(Number(e.target.value))} />
              </div>
              <div className="form-field">
                <label><span>New-Hire Ramp Duration</span><strong className="mono">{rampMonths} months</strong></label>
                <input type="range" min={3} max={9} step={1} value={rampMonths} onChange={(e) => setRampMonths(Number(e.target.value))} />
              </div>
              <div className="form-field">
                <label><span>Evaluation Horizon</span><strong className="mono">Quarter +{qAhead}</strong></label>
                <input type="range" min={1} max={4} step={1} value={qAhead} onChange={(e) => setQAhead(Number(e.target.value))} />
              </div>
            </div>

            {simResult && (
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h3 className="panel-title">Recalculated Capacity & Revenue Impact</h3>
                    <p className="panel-subtitle">Classification: Deterministic What-If Simulation (distinct from holdout forecasts)</p>
                  </div>
                </div>
                <table className="data-table" style={{ marginBottom: 14 }}>
                  <thead>
                    <tr>
                      <th>Metric</th>
                      <th className="num-col">Original</th>
                      <th className="num-col">Revised ({simResult.source_territory.revised_horizon.quarter_label})</th>
                      <th className="num-col">Steady State</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td><strong>{simResult.source_territory.name}</strong> Active Accts</td>
                      <td className="num-col">{simResult.source_territory.original.active_accounts}</td>
                      <td className="num-col">{simResult.source_territory.revised_horizon.active_accounts}</td>
                      <td className="num-col">{simResult.source_territory.revised_steady_state.active_accounts}</td>
                    </tr>
                    <tr>
                      <td>Effective Ramped Reps</td>
                      <td className="num-col">{simResult.source_territory.original.effective_reps}</td>
                      <td className="num-col">{simResult.source_territory.revised_horizon.effective_reps}</td>
                      <td className="num-col">{simResult.source_territory.revised_steady_state.effective_reps}</td>
                    </tr>
                    <tr>
                      <td>Accounts / Eff. Rep</td>
                      <td className="num-col">{simResult.source_territory.original.accounts_per_eff_rep}</td>
                      <td className="num-col">{simResult.source_territory.revised_horizon.accounts_per_eff_rep}</td>
                      <td className="num-col">{simResult.source_territory.revised_steady_state.accounts_per_eff_rep}</td>
                    </tr>
                    <tr>
                      <td>Capacity Utilization</td>
                      <td className="num-col"><StatusBadge value={`${simResult.source_territory.original.capacity_utilization_pct}%`} /></td>
                      <td className="num-col"><StatusBadge value={`${simResult.source_territory.revised_horizon.capacity_utilization_pct}%`} /></td>
                      <td className="num-col"><StatusBadge value={`${simResult.source_territory.revised_steady_state.capacity_utilization_pct}%`} /></td>
                    </tr>
                    <tr>
                      <td><strong>{simResult.target_territory.name}</strong> Util %</td>
                      <td className="num-col">{fmtPct(simResult.target_territory.original.capacity_utilization_pct)}</td>
                      <td className="num-col">{fmtPct(simResult.target_territory.revised.capacity_utilization_pct)}</td>
                      <td className="num-col">{fmtPct(simResult.target_territory.revised.capacity_utilization_pct)}</td>
                    </tr>
                    <tr>
                      <td><strong>Projected Quarterly Bookings Lift</strong></td>
                      <td className="num-col">—</td>
                      <td className="num-col" style={{ color: "var(--ok-text)", fontWeight: 700 }}>
                        +{fmtCurrency(simResult.revenue_implications.net_quarterly_lift_horizon_arr)}
                      </td>
                      <td className="num-col" style={{ color: "var(--ok-text)", fontWeight: 700 }}>
                        +{fmtCurrency(simResult.revenue_implications.net_quarterly_lift_steady_arr)}
                      </td>
                    </tr>
                  </tbody>
                </table>

                <div style={{ marginBottom: 10 }}>
                  <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 4 }}>Remaining Constraints:</div>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.2, color: "var(--warn-text)" }}>
                    {simResult.remaining_constraints.map((c: string, i: number) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ul>
                </div>

                <div>
                  <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 4 }}>Documented Model Assumptions:</div>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 11.8, color: "var(--charcoal-600)" }}>
                    {simResult.assumptions.map((a: string, i: number) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "roster" && (
        <div className="panel">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Emp ID</th>
                  <th>Name & Role</th>
                  <th>Territory</th>
                  <th>Manager</th>
                  <th>Ramp</th>
                  <th className="num-col">Active Accts</th>
                  <th className="num-col">Open Pipeline</th>
                  <th className="num-col">Q4 Ramped Quota</th>
                  <th className="num-col">Q4 Actual ARR</th>
                  <th className="num-col">Attainment</th>
                </tr>
              </thead>
              <tbody>
                {roster.roster.map((u: any) => (
                  <tr key={u.employee_code}>
                    <td className="mono">{u.employee_code}</td>
                    <td>
                      <strong>{u.name}</strong> <span style={{ fontSize: 11.5, color: "var(--charcoal-500)" }}>({u.role})</span>
                    </td>
                    <td>{u.territory}</td>
                    <td>{u.manager_name}</td>
                    <td>
                      <StatusBadge value={u.ramp_factor < 1 ? `M${u.ramp_month} (${Math.round(u.ramp_factor * 100)}%)` : "Ramped"} />
                    </td>
                    <td className="num-col">{u.active_accounts}</td>
                    <td className="num-col">{fmtCurrency(u.open_pipeline_arr)}</td>
                    <td className="num-col">{fmtCurrency(u.ramped_quarterly_quota)}</td>
                    <td className="num-col">{fmtCurrency(u.q4_closed_won_arr)}</td>
                    <td className="num-col">{u.q4_attainment_pct !== null ? fmtPct(u.q4_attainment_pct) : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "routing" && (
        <div>
          <div className="panel">
            <div className="panel-header">
              <h3 className="panel-title">Deterministic Lead Routing Policy Rules (POL-ROUT-001)</h3>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Rule ID</th>
                    <th>Priority</th>
                    <th>Deterministic Routing Logic</th>
                    <th>Response SLA</th>
                  </tr>
                </thead>
                <tbody>
                  {routing.routing_rules.map((r: any) => (
                    <tr key={r.rule_id}>
                      <td className="mono">{r.rule_id}</td>
                      <td>#{r.priority}</td>
                      <td>{r.logic}</td>
                      <td className="mono">{r.sla}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h3 className="panel-title">Detected Misrouted & Unassigned Lead Exceptions ({routing.summary.misrouted_leads})</h3>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Lead</th>
                    <th>Expected Territory</th>
                    <th>Assigned</th>
                    <th>Issue Reason</th>
                    <th className="num-col">Resp Hrs</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {routing.leads.slice(0, 15).map((l: any) => (
                    <tr key={l.id}>
                      <td>
                        <span className="mono">{l.lead_code}</span> — <strong>{l.company_name}</strong>
                      </td>
                      <td>{l.expected_territory}</td>
                      <td>{l.assigned_territory} ({l.assigned_owner})</td>
                      <td style={{ fontSize: 12, color: "var(--err-text)" }}>{l.routing_issue_reason}</td>
                      <td className="num-col">{l.first_response_hours}h / {l.sla_target_hours}h</td>
                      <td>
                        <button type="button" className="btn btn-sm btn-primary" onClick={() => handleFixLead(l.id, l.lead_code)}>
                          Re-Route
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
