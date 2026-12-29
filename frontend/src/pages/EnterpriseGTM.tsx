import React, { useEffect, useState } from "react";
import { apiGet, apiPost, fmtCurrency, fmtPct } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import { StatusBadge } from "../components/StatusBadge";

interface EnterpriseGTMProps {
  initialAccountCode?: string;
}

export const EnterpriseGTM: React.FC<EnterpriseGTMProps> = ({ initialAccountCode = "ACC-0014" }) => {
  const [tab, setTab] = useState<"accounts" | "events">("accounts");
  const [listData, setListData] = useState<any>(null);
  const [selectedCode, setSelectedCode] = useState(initialAccountCode);
  const [detail, setDetail] = useState<any>(null);
  const [eventsData, setEventsData] = useState<any>(null);
  const [onlyExp, setOnlyExp] = useState(true);

  // Illustrative AI Workflow ROI inputs
  const [targetUsers, setTargetUsers] = useState(30);
  const [hoursSaved, setHoursSaved] = useState(5.5);
  const [hourlyRate, setHourlyRate] = useState(145);
  const [adoptionPct, setAdoptionPct] = useState(75);
  const [expansionAcv, setExpansionAcv] = useState(270000);
  const [roi, setRoi] = useState<any>(null);

  useEffect(() => {
    setSelectedCode(initialAccountCode);
  }, [initialAccountCode]);

  useEffect(() => {
    apiGet<any>(`/api/gtm/accounts?only_expansion_ready=${onlyExp}`).then(setListData);
    apiGet<any>("/api/gtm/events").then(setEventsData);
  }, [onlyExp]);

  useEffect(() => {
    if (selectedCode) {
      apiGet<any>(`/api/gtm/accounts/${selectedCode}`).then(setDetail).catch(() => {});
    }
  }, [selectedCode]);

  useEffect(() => {
    apiPost<any>("/api/gtm/roi", {
      target_users: targetUsers,
      hours_saved_per_user_weekly: hoursSaved,
      loaded_hourly_rate_usd: hourlyRate,
      adoption_rate_pct: adoptionPct,
      working_weeks_per_year: 48,
      proposed_expansion_acv_usd: expansionAcv,
      implementation_cost_usd: 25000,
    })
      .then(setRoi)
      .catch(() => {});
  }, [targetUsers, hoursSaved, hourlyRate, adoptionPct, expansionAcv]);

  if (!listData) return <div className="panel">Loading Enterprise GTM & Account Intelligence...</div>;

  return (
    <div>
      <div className="grid-kpi">
        <MetricCard label="Expansion Signals Detected" value={String(listData.summary.total_expansion_signals)} subtext={`${listData.summary.unrecorded_signals} currently unrecorded in CRM`} tone="warn" />
        <MetricCard label="Unrecorded Expansion ARR" value={fmtCurrency(listData.summary.unrecorded_expansion_arr, true)} subtext="Potential pipeline not yet in CRM" />
        <MetricCard label="Tier 1 Accounts Scored" value={String(listData.summary.tier1_accounts_evaluated)} subtext="Transparent 100-pt rubric" />
        <MetricCard label="Pending Event Follow-Ups" value={String(eventsData?.summary?.pending_followups ?? 0)} subtext={`${eventsData?.summary?.meetings_booked ?? 0} meetings booked`} />
      </div>

      <div className="tabs">
        <button type="button" className={`tab-btn ${tab === "accounts" ? "active" : ""}`} onClick={() => setTab("accounts")}>
          Account Intelligence & Expansion Dossier (Scenario 4)
        </button>
        <button type="button" className={`tab-btn ${tab === "events" ? "active" : ""}`} onClick={() => setTab("events")}>
          Event-Driven Pipeline & Follow-Up Queue
        </button>
      </div>

      {tab === "accounts" && (
        <div className="grid-2" style={{ gridTemplateColumns: "minmax(310px, 1fr) minmax(440px, 1.55fr)" }}>
          {/* Left: Ranked Account Table */}
          <div className="panel">
            <div className="panel-header">
              <div>
                <h3 className="panel-title">Prioritized Enterprise Accounts</h3>
                <p className="panel-subtitle">{listData.scoring_methodology}</p>
              </div>
              <label style={{ fontSize: 12, display: "flex", alignItems: "center", gap: 6 }}>
                <input type="checkbox" checked={onlyExp} onChange={(e) => setOnlyExp(e.target.checked)} />
                Expansion Signals Only
              </label>
            </div>
            <div className="table-wrap" style={{ maxHeight: 740, overflowY: "auto" }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Account</th>
                    <th>ICP</th>
                    <th className="num-col">Score</th>
                    <th className="num-col">Est. Expansion</th>
                  </tr>
                </thead>
                <tbody>
                  {listData.accounts.map((a: any) => (
                    <tr
                      key={a.account_code}
                      className={a.account_code === selectedCode ? "row-selected" : ""}
                      style={{ cursor: "pointer" }}
                      onClick={() => setSelectedCode(a.account_code)}
                    >
                      <td>
                        <div style={{ fontWeight: 600 }}>
                          {a.name} {a.is_scenario_4_anchor && <span className="status-pill status-accent" style={{ marginLeft: 4 }}>Scenario 4</span>}
                        </div>
                        <div style={{ fontSize: 11.5, color: "var(--charcoal-500)" }}>
                          <span className="mono">{a.account_code}</span> | {a.industry} | ARR {fmtCurrency(a.current_arr, true)}
                        </div>
                      </td>
                      <td><StatusBadge value={a.icp_tier} /></td>
                      <td className="num-col" style={{ fontWeight: 700, color: "var(--accent)" }}>{a.priority_score}/100</td>
                      <td className="num-col">{fmtCurrency(a.estimated_expansion_arr, true)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Right: Selected Account Dossier */}
          {detail && (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="panel" style={{ marginBottom: 0 }}>
                <div className="panel-header">
                  <div>
                    <h3 className="panel-title">
                      {detail.account.name} <span className="mono" style={{ color: "var(--charcoal-500)" }}>({detail.account.account_code})</span>
                    </h3>
                    <p className="panel-subtitle">
                      {detail.account.industry} | {detail.account.employee_count.toLocaleString()} employees | Current ARR{" "}
                      <strong>{fmtCurrency(detail.account.current_arr)}</strong> | Seats {detail.account.seats_active}/{detail.account.seats_purchased} ({detail.priority_scoring.seat_utilization_pct}%) | NPS {detail.account.nps_score ?? "N/A"}
                    </p>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    <div style={{ fontSize: 11, textTransform: "uppercase", color: "var(--charcoal-500)" }}>Priority Score</div>
                    <div style={{ fontSize: 22, fontWeight: 700, color: "var(--accent)" }}>{detail.priority_scoring.total_score} / 100</div>
                  </div>
                </div>

                {/* Explainable Score Factors */}
                <div className="grid-2" style={{ gap: 8, marginBottom: 12 }}>
                  {Object.entries(detail.priority_scoring.factors).map(([key, f]: [string, any]) => (
                    <div key={key} style={{ padding: "8px 10px", background: "var(--surface-subtle)", border: "1px solid var(--border)", borderRadius: 4 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, fontWeight: 600 }}>
                        <span style={{ textTransform: "capitalize" }}>{key.replace(/_/g, " ")}</span>
                        <span className="mono">{f.score}/{f.max}</span>
                      </div>
                      <div style={{ fontSize: 11.5, color: "var(--charcoal-600)", marginTop: 2 }}>{f.detail}</div>
                    </div>
                  ))}
                </div>

                {/* Buying Committee Stakeholder Map */}
                <div style={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", color: "var(--charcoal-500)", marginBottom: 6 }}>
                  Buying Committee & Stakeholder Map
                </div>
                {detail.coverage_gaps.length > 0 && (
                  <div className="callout callout-warn" style={{ marginBottom: 8 }}>
                    <strong>Stakeholder Coverage Gap:</strong> {detail.coverage_gaps.join(" ")}
                  </div>
                )}
                <div className="table-wrap" style={{ marginBottom: 14 }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Name & Title</th>
                        <th>Department</th>
                        <th>Buying Role</th>
                        <th className="num-col">Engagement</th>
                        <th>Coverage</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.stakeholders.map((s: any) => (
                        <tr key={s.contact_code}>
                          <td>
                            <strong>{s.name}</strong>
                            <div style={{ fontSize: 11.5, color: "var(--charcoal-500)" }}>{s.title}</div>
                          </td>
                          <td>{s.department}</td>
                          <td>{s.buying_role}</td>
                          <td className="num-col">{s.engagement_score}/100</td>
                          <td><StatusBadge value={s.coverage_status} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Expansion Signals & Discovery Bottlenecks */}
                <div style={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", color: "var(--charcoal-500)", marginBottom: 6 }}>
                  Department Expansion Signals & Customer Discovery Bottlenecks
                </div>
                {detail.expansion_signals.length > 0 ? (
                  <div className="table-wrap" style={{ marginBottom: 12 }}>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Department</th>
                          <th>Signal</th>
                          <th className="num-col">Est. ARR</th>
                          <th>CRM Status</th>
                          <th>Summary</th>
                        </tr>
                      </thead>
                      <tbody>
                        {detail.expansion_signals.map((s: any) => (
                          <tr key={s.signal_code}>
                            <td><strong>{s.target_department}</strong></td>
                            <td>{s.signal_type}</td>
                            <td className="num-col" style={{ fontWeight: 600 }}>{fmtCurrency(s.estimated_expansion_arr)}</td>
                            <td><StatusBadge value={s.recorded_in_crm ? "Recorded" : "Unrecorded"} /></td>
                            <td style={{ fontSize: 12 }}>{s.summary}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="callout">No expansion signals logged for this account yet.</div>
                )}

                {detail.discovery_and_feedback.length > 0 && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 12 }}>
                    {detail.discovery_and_feedback.map((f: any) => (
                      <div key={f.feedback_code} style={{ padding: "8px 10px", background: "var(--surface-subtle)", border: "1px solid var(--border)", borderRadius: 4, fontSize: 12 }}>
                        <strong>{f.department} — {f.theme}</strong>{" "}
                        {f.estimated_hours_wasted_weekly > 0 && (
                          <span className="mono" style={{ color: "var(--err-text)" }}>({f.estimated_hours_wasted_weekly} hrs/wk manual effort)</span>
                        )}
                        <div style={{ marginTop: 2, color: "var(--charcoal-700)" }}>{f.summary}</div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Reasoned Expansion Recommendation */}
                <div style={{ padding: "10px 12px", background: "var(--accent-soft)", border: "1px solid #c5daf4", borderRadius: 5 }}>
                  <div style={{ fontSize: 12.5, fontWeight: 700, color: "var(--accent)" }}>
                    Recommended Play: {detail.recommendation.recommended_play} ({fmtCurrency(detail.recommendation.estimated_expansion_arr)} Est. Expansion ARR)
                  </div>
                  <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 12.2, color: "var(--charcoal-800)" }}>
                    {detail.recommendation.action_steps.map((st: string, i: number) => (
                      <li key={i}>{st}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Illustrative AI Workflow ROI Calculator */}
              <div className="panel" style={{ marginBottom: 0 }}>
                <div className="panel-header">
                  <div>
                    <h3 className="panel-title">Illustrative AI Workflow ROI Calculator</h3>
                    <p className="panel-subtitle">Explicitly assumption-based productivity model supporting executive business cases (not guaranteed realized savings).</p>
                  </div>
                  <StatusBadge value="Illustrative Model" />
                </div>

                <div className="grid-2" style={{ marginBottom: 10 }}>
                  <div>
                    <div className="form-field">
                      <label><span>Target Analysts / Counsel</span><strong className="mono">{targetUsers} users</strong></label>
                      <input type="range" min={5} max={120} step={5} value={targetUsers} onChange={(e) => setTargetUsers(Number(e.target.value))} />
                    </div>
                    <div className="form-field">
                      <label><span>Reclaimed Hours / User / Week</span><strong className="mono">{hoursSaved} hrs/wk</strong></label>
                      <input type="range" min={1} max={15} step={0.5} value={hoursSaved} onChange={(e) => setHoursSaved(Number(e.target.value))} />
                    </div>
                    <div className="form-field">
                      <label><span>Fully Loaded Hourly Rate</span><strong className="mono">${hourlyRate}/hr</strong></label>
                      <input type="range" min={60} max={300} step={5} value={hourlyRate} onChange={(e) => setHourlyRate(Number(e.target.value))} />
                    </div>
                    <div className="form-field">
                      <label><span>Expected Adoption Rate</span><strong className="mono">{adoptionPct}%</strong></label>
                      <input type="range" min={30} max={100} step={5} value={adoptionPct} onChange={(e) => setAdoptionPct(Number(e.target.value))} />
                    </div>
                    <div className="form-field">
                      <label><span>Proposed Expansion ACV</span><strong className="mono">{fmtCurrency(expansionAcv)}</strong></label>
                      <input type="range" min={50000} max={500000} step={10000} value={expansionAcv} onChange={(e) => setExpansionAcv(Number(e.target.value))} />
                    </div>
                  </div>

                  {roi && (
                    <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 8 }}>
                      <div className="grid-2" style={{ gap: 8, marginBottom: 0 }}>
                        <MetricCard label="Adoption-Adj. Hours/Yr" value={roi.outputs.adoption_adjusted_hours_reclaimed.toLocaleString()} subtext={`of ${roi.outputs.gross_annual_hours_reclaimed.toLocaleString()} gross`} />
                        <MetricCard label="Annual Productivity Value" value={fmtCurrency(roi.outputs.annual_productivity_value_usd, true)} />
                        <MetricCard label="Year-1 Net Value" value={fmtCurrency(roi.outputs.year1_net_value_usd, true)} tone={roi.outputs.year1_net_value_usd > 0 ? "ok" : "err"} />
                        <MetricCard label="Year-1 ROI / Payback" value={fmtPct(roi.outputs.year1_roi_pct)} subtext={`${roi.outputs.value_to_cost_multiple}x value | ${roi.outputs.payback_months} mo payback`} tone="ok" />
                      </div>
                      <div className="callout" style={{ marginBottom: 0, fontSize: 11.5 }}>
                        {roi.disclaimer}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "events" && eventsData && (
        <div className="panel">
          <div className="panel-header">
            <div>
              <h3 className="panel-title">Event & Field Marketing Follow-Up Queue</h3>
              <p className="panel-subtitle">Prioritized executive roundtables, industry conferences, and technical workshops linked directly to CRM accounts.</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Event / Campaign</th>
                  <th>Account & Contact</th>
                  <th>Date</th>
                  <th className="num-col">Priority</th>
                  <th>Status</th>
                  <th>Discovery / Follow-Up Notes</th>
                </tr>
              </thead>
              <tbody>
                {eventsData.engagements.map((e: any) => (
                  <tr key={e.engagement_code}>
                    <td>
                      <strong>{e.campaign_name}</strong>
                      <div style={{ fontSize: 11.5, color: "var(--charcoal-500)" }}>{e.campaign_type}</div>
                    </td>
                    <td>
                      <strong>{e.account_name}</strong> (<span className="mono">{e.account_code}</span>)
                      <div style={{ fontSize: 11.5, color: "var(--charcoal-600)" }}>{e.contact_name} — {e.contact_title}</div>
                    </td>
                    <td className="mono">{e.engaged_date}</td>
                    <td className="num-col" style={{ fontWeight: 700 }}>{e.priority_score}</td>
                    <td><StatusBadge value={e.follow_up_status} /></td>
                    <td style={{ fontSize: 12, maxWidth: 340 }}>{e.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
