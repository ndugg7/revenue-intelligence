import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiGet, apiPost, fmtCurrency } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import { StatusBadge } from "../components/StatusBadge";

export const RevenueOperations: React.FC = () => {
  const [tab, setTab] = useState<"hygiene" | "queue" | "audit">("hygiene");
  const [dq, setDq] = useState<any>(null);
  const [queue, setQueue] = useState<any>(null);
  const [audits, setAudits] = useState<any[]>([]);
  const [queueFilter, setQueueFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [feedbackMsg, setFeedbackMsg] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadAll = async () => {
    const [dqRes, qRes, aRes] = await Promise.all([
      apiGet<any>("/api/revops/data-quality"),
      apiGet<any>(`/api/revops/queue?queue_type=${queueFilter}&status=${statusFilter}`),
      apiGet<any>("/api/revops/audit"),
    ]);
    setDq(dqRes);
    setQueue(qRes);
    setAudits(aRes.logs || []);
  };

  useEffect(() => {
    loadAll();
  }, [queueFilter, statusFilter]);

  const handleAccountFix = async (accountId: number, accountCode: string, action: string, reason: string) => {
    setBusyId(`acc-${accountId}-${action}`);
    setFeedbackMsg(null);
    try {
      await apiPost(`/api/revops/records/account/${accountId}/correct`, {
        action,
        actor: "Maya Lin (RevOps)",
        reason,
      });
      setFeedbackMsg(`Applied controlled correction (${action}) on ${accountCode} and recorded audit entry.`);
      await loadAll();
    } catch (e: any) {
      setFeedbackMsg(`Error: ${e.message}`);
    } finally {
      setBusyId(null);
    }
  };

  const handleOppScrub = async (oppId: number, oppCode: string) => {
    setBusyId(`opp-${oppId}`);
    setFeedbackMsg(null);
    try {
      await apiPost(`/api/revops/records/opportunity/${oppId}/correct`, {
        new_close_date: "2027-02-15",
        next_step: "Executive sponsor alignment call scheduled (RevOps scrubbed)",
        has_economic_buyer: true,
        forecast_category: "Best Case",
        actor: "Maya Lin (RevOps)",
        reason: "Cleared past-due close date & documented next step per POL-CRM-001",
      });
      setFeedbackMsg(`Scrubbed opportunity ${oppCode} hygiene fields and recorded audit entry.`);
      await loadAll();
    } catch (e: any) {
      setFeedbackMsg(`Error: ${e.message}`);
    } finally {
      setBusyId(null);
    }
  };

  const handleResolveTicket = async (ticketCode: string, newStatus: string) => {
    setBusyId(`tkt-${ticketCode}`);
    setFeedbackMsg(null);
    try {
      await apiPost(`/api/revops/queue/${ticketCode}/resolve`, {
        new_status: newStatus,
        resolution_notes:
          newStatus === "Resolved"
            ? "Root cause verified, controlled CRM correction completed, and requester notified."
            : "Triaged by RevOps analyst and investigation started.",
        actor: "Maya Lin (RevOps)",
      });
      setFeedbackMsg(`Ticket ${ticketCode} transitioned to ${newStatus} with audit log.`);
      await loadAll();
    } catch (e: any) {
      setFeedbackMsg(`Error: ${e.message}`);
    } finally {
      setBusyId(null);
    }
  };

  if (!dq || !queue) return <div className="panel">Loading Revenue Operations workspace...</div>;

  return (
    <div>
      {feedbackMsg && (
        <div className={`callout ${feedbackMsg.startsWith("Error:") ? "callout-err" : "callout-ok"}`}>{feedbackMsg}</div>
      )}

      <div className="grid-kpi">
        <MetricCard label="Duplicate Accounts" value={String(dq.summary.duplicate_accounts)} subtext="Matching root domains" tone={dq.summary.duplicate_accounts > 0 ? "warn" : "ok"} />
        <MetricCard label="Ownership Conflicts" value={String(dq.summary.ownership_conflicts)} subtext="Dual-owner overrides (POL-TER-001)" tone={dq.summary.ownership_conflicts > 0 ? "err" : "ok"} />
        <MetricCard label="Missing CRM Fields" value={String(dq.summary.missing_field_accounts)} subtext="Incomplete account profiles" tone="warn" />
        <MetricCard label="Hygiene At-Risk Pipeline" value={fmtCurrency(dq.summary.hygiene_at_risk_pipeline_arr, true)} subtext={`${dq.summary.past_due_opportunities} past-due | ${dq.summary.stalled_opportunities} stalled`} tone="err" />
        <MetricCard label="Active Ops Queue" value={String(queue.summary.active_open)} subtext={`${queue.summary.active_sla_breaches} active SLA breaches`} tone={queue.summary.active_sla_breaches > 0 ? "warn" : "ok"} />
        <MetricCard label="Queue SLA Compliance" value={`${queue.summary.sla_compliance_pct}%`} subtext={`${queue.summary.total} tracked requests`} />
      </div>

      <div className="tabs">
        <button type="button" className={`tab-btn ${tab === "hygiene" ? "active" : ""}`} onClick={() => setTab("hygiene")}>
          CRM Data Quality & Controlled Fixes
        </button>
        <button type="button" className={`tab-btn ${tab === "queue" ? "active" : ""}`} onClick={() => setTab("queue")}>
          Operational Request Queue ({queue.summary.active_open} Active)
        </button>
        <button type="button" className={`tab-btn ${tab === "audit" ? "active" : ""}`} onClick={() => setTab("audit")}>
          Controlled Audit History ({audits.length})
        </button>
      </div>

      {tab === "hygiene" && (
        <div>
          {/* Ownership Conflicts */}
          <div className="panel">
            <div className="panel-header">
              <div>
                <h3 className="panel-title">Account Ownership Conflicts ({dq.summary.ownership_conflicts})</h3>
                <p className="panel-subtitle">Dual-owner assignments across territories violate POL-TER-001. Click Resolve Conflict to apply a controlled auditable fix.</p>
              </div>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Account</th>
                    <th>Territory</th>
                    <th>Primary Owner</th>
                    <th>Conflicting Owner</th>
                    <th className="num-col">Current ARR</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {dq.ownership_conflicts.slice(0, 10).map((c: any) => (
                    <tr key={c.id}>
                      <td>
                        <span className="mono">{c.account_code}</span> — <strong>{c.name}</strong>
                      </td>
                      <td>{c.territory}</td>
                      <td>{c.primary_owner}</td>
                      <td style={{ color: "var(--err-text)", fontWeight: 500 }}>{c.conflicting_owner}</td>
                      <td className="num-col">{fmtCurrency(c.current_arr)}</td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-sm btn-primary"
                          disabled={busyId === `acc-${c.id}-resolve_ownership_conflict`}
                          onClick={() =>
                            handleAccountFix(
                              c.id,
                              c.account_code,
                              "resolve_ownership_conflict",
                              "Cleared cross-territory secondary owner per POL-TER-001."
                            )
                          }
                        >
                          Resolve Conflict
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Open Opportunity Stage & Close-Date Hygiene */}
          <div className="panel">
            <div className="panel-header">
              <div>
                <h3 className="panel-title">Open Opportunity Stage & Close-Date Hygiene ({dq.opportunity_hygiene.length} Flagged)</h3>
                <p className="panel-subtitle">Past-due close dates, &gt;45d stalled deals, and missing Economic Buyers directly inflate regional forecasts.</p>
              </div>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Opp Code</th>
                    <th>Account & Territory</th>
                    <th>Stage / Cat</th>
                    <th className="num-col">ACV ARR</th>
                    <th>Close Date</th>
                    <th>Detected Flags</th>
                    <th>Controlled Action</th>
                  </tr>
                </thead>
                <tbody>
                  {dq.opportunity_hygiene.slice(0, 12).map((o: any) => (
                    <tr key={o.id}>
                      <td className="mono">{o.opp_code}</td>
                      <td>
                        <strong>{o.account_name}</strong>
                        <div style={{ fontSize: 11.5, color: "var(--charcoal-500)" }}>{o.territory} | {o.owner}</div>
                      </td>
                      <td>
                        {o.stage} / <span className="mono">{o.forecast_category}</span>
                      </td>
                      <td className="num-col">{fmtCurrency(o.acv_arr)}</td>
                      <td className="mono">{o.close_date}</td>
                      <td>
                        <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                          {o.flags.map((f: string) => (
                            <StatusBadge key={f} value={f} />
                          ))}
                        </div>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-sm"
                          disabled={busyId === `opp-${o.id}`}
                          onClick={() => handleOppScrub(o.id, o.opp_code)}
                        >
                          Scrub Hygiene
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Duplicates & Missing Fields */}
          <div className="grid-2">
            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Duplicate Accounts ({dq.summary.duplicate_accounts})</h3>
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Duplicate</th>
                      <th>Primary Target</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dq.duplicates.slice(0, 8).map((d: any) => (
                      <tr key={d.id}>
                        <td>
                          <span className="mono">{d.account_code}</span> {d.name}
                        </td>
                        <td>
                          <span className="mono">{d.duplicate_of_code}</span> {d.duplicate_of_name}
                        </td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-sm"
                            disabled={busyId === `acc-${d.id}-merge_duplicate`}
                            onClick={() =>
                              handleAccountFix(d.id, d.account_code, "merge_duplicate", `Merged duplicate into ${d.duplicate_of_code}.`)
                            }
                          >
                            Merge
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Missing Required CRM Fields ({dq.summary.missing_field_accounts})</h3>
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Account</th>
                      <th>Missing Detail</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dq.missing_fields.slice(0, 8).map((m: any) => (
                      <tr key={m.id}>
                        <td>
                          <span className="mono">{m.account_code}</span> {m.name}
                        </td>
                        <td style={{ fontSize: 12 }}>{m.detail}</td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-sm"
                            disabled={busyId === `acc-${m.id}-populate_missing_fields`}
                            onClick={() =>
                              handleAccountFix(m.id, m.account_code, "populate_missing_fields", "Enriched and verified missing CRM fields.")
                            }
                          >
                            Enrich
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "queue" && (
        <div>
          <div className="grid-2">
            <div className="panel">
              <div className="panel-header">
                <div>
                  <h3 className="panel-title">Queue Filters</h3>
                  <p className="panel-subtitle">Investigate and transition operational support tickets from intake to resolution.</p>
                </div>
              </div>
              <div className="controls-row">
                <select className="select-input" value={queueFilter} onChange={(e) => setQueueFilter(e.target.value)} aria-label="Filter queue type">
                  <option value="all">All Queues (RevOps / SalesOps / DealOps)</option>
                  <option value="RevOps">RevOps</option>
                  <option value="SalesOps">SalesOps</option>
                  <option value="DealOps">DealOps</option>
                </select>
                <select className="select-input" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} aria-label="Filter ticket status">
                  <option value="all">All Statuses</option>
                  <option value="Open">Open</option>
                  <option value="In Progress">In Progress</option>
                  <option value="Escalated">Escalated</option>
                  <option value="Resolved">Resolved</option>
                </select>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Root-Cause Distribution</h3>
              </div>
              <div style={{ width: "100%", height: 150 }}>
                <ResponsiveContainer>
                  <BarChart data={queue.root_cause_breakdown} layout="vertical" margin={{ left: 30, right: 16 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="root_cause" width={140} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#1d5fa7" radius={[0, 3, 3, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="panel">
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Ticket</th>
                    <th>Queue / Category</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>SLA</th>
                    <th>Summary & Suggested Resolution</th>
                    <th>Workflow Action</th>
                  </tr>
                </thead>
                <tbody>
                  {queue.tickets.slice(0, 25).map((t: any) => (
                    <tr key={t.ticket_code}>
                      <td className="mono" style={{ fontWeight: 600 }}>{t.ticket_code}</td>
                      <td>
                        <strong>{t.queue_type}</strong>
                        <div style={{ fontSize: 11.5, color: "var(--charcoal-500)" }}>{t.category} ({t.root_cause})</div>
                      </td>
                      <td><StatusBadge value={t.severity} /></td>
                      <td><StatusBadge value={t.status} /></td>
                      <td className="mono">
                        {t.elapsed_hours}h / {t.sla_hours}h
                        {t.sla_breached && <div style={{ color: "var(--err-text)", fontSize: 11 }}>Breached</div>}
                      </td>
                      <td style={{ maxWidth: 380 }}>
                        <div>{t.summary}</div>
                        <div style={{ fontSize: 11.5, color: "var(--charcoal-500)", marginTop: 3 }}>
                          <strong>Suggested:</strong> {t.suggested_resolution}
                        </div>
                      </td>
                      <td>
                        {t.status !== "Resolved" ? (
                          <div style={{ display: "flex", gap: 6 }}>
                            {t.status === "Open" && (
                              <button
                                type="button"
                                className="btn btn-sm"
                                disabled={busyId === `tkt-${t.ticket_code}`}
                                onClick={() => handleResolveTicket(t.ticket_code, "In Progress")}
                              >
                                Start
                              </button>
                            )}
                            <button
                              type="button"
                              className="btn btn-sm btn-primary"
                              disabled={busyId === `tkt-${t.ticket_code}`}
                              onClick={() => handleResolveTicket(t.ticket_code, "Resolved")}
                            >
                              Resolve
                            </button>
                          </div>
                        ) : (
                          <span style={{ fontSize: 11.5, color: "var(--ok-text)" }}>Completed</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "audit" && (
        <div className="panel">
          <div className="panel-header">
            <div>
              <h3 className="panel-title">Immutable Controlled Remediation Audit Log</h3>
              <p className="panel-subtitle">Every CRM correction, lead reroute, ticket transition, and deal approval records actor, timestamp, and before/after state.</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Timestamp (UTC)</th>
                  <th>Module</th>
                  <th>Actor</th>
                  <th>Entity</th>
                  <th>Action</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {audits.map((a) => (
                  <tr key={a.id}>
                    <td className="mono">{a.timestamp.replace("T", " ").slice(0, 19)}</td>
                    <td><StatusBadge value={a.module} /></td>
                    <td>{a.actor}</td>
                    <td className="mono">{a.entity_type}: {a.entity_id}</td>
                    <td className="mono" style={{ fontWeight: 600 }}>{a.action}</td>
                    <td>{a.reason}</td>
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
