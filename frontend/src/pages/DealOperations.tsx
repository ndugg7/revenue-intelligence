import React, { useEffect, useState } from "react";
import { ShieldAlert, CheckCircle2, XCircle } from "lucide-react";
import { apiGet, apiPost, fmtCurrency, fmtPct } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import { StatusBadge } from "../components/StatusBadge";

interface DealOperationsProps {
  initialOppCode?: string;
}

export const DealOperations: React.FC<DealOperationsProps> = ({ initialOppCode = "OPP-1042" }) => {
  const [queue, setQueue] = useState<any>(null);
  const [selectedCode, setSelectedCode] = useState<string>(initialOppCode);
  const [detail, setDetail] = useState<any>(null);
  const [statusFilter, setStatusFilter] = useState("all");
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setSelectedCode(initialOppCode);
  }, [initialOppCode]);

  const loadQueue = async () => {
    try {
      const res = await apiGet<any>(`/api/dealops/deals?status=${statusFilter}`);
      setQueue(res);
    } catch (e: any) {
      setActionErr(e.message);
    }
  };

  const loadDetail = async (code: string) => {
    try {
      const res = await apiGet<any>(`/api/dealops/deals/${code}`);
      setDetail(res);
    } catch (e: any) {
      setActionErr(e.message);
    }
  };

  useEffect(() => {
    loadQueue();
  }, [statusFilter]);

  useEffect(() => {
    if (selectedCode) {
      loadDetail(selectedCode).catch(() => {});
    }
  }, [selectedCode]);

  const runAction = async (action: string, actor: string, notes: string) => {
    setBusy(true);
    setActionMsg(null);
    setActionErr(null);
    try {
      const updated = await apiPost<any>(`/api/dealops/deals/${selectedCode}/action`, {
        action,
        actor,
        notes,
      });
      setDetail(updated);
      setActionMsg(
        `Action '${action}' executed by ${actor}. Deterministic booking readiness recalculated: ${updated.readiness.readiness_status} (${updated.readiness.passed_gates}/${updated.readiness.total_gates} gates).`
      );
      await loadQueue();
    } catch (e: any) {
      setActionErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (!queue) return <div className="panel">Loading Deal Operations workbench...</div>;

  return (
    <div>
      <div className="callout">
        <strong>Deterministic Validation Governance (POL-Q2C-001):</strong> Booking readiness is enforced strictly by 5 deterministic reconciliation and approval gates. Automated AI responses cannot override a failed gate or approve an order.
      </div>

      <div className="grid-kpi">
        <MetricCard label="Blocked Orders" value={String(queue.summary.blocked)} subtext="Failing deterministic gates" tone={queue.summary.blocked > 0 ? "err" : "ok"} />
        <MetricCard label="Escalated to Fin/Legal" value={String(queue.summary.escalated)} subtext="Awaiting executive sign-off" tone="warn" />
        <MetricCard label="Ready to Book" value={String(queue.summary.ready_to_book)} subtext="5/5 gates passed" tone="ok" />
        <MetricCard label="Blocked / Escalated ARR" value={fmtCurrency(queue.summary.blocked_or_escalated_arr, true)} subtext="Revenue held pending Q2C remediation" />
      </div>

      <div className="grid-2" style={{ gridTemplateColumns: "minmax(370px, 1.08fr) minmax(440px, 1.45fr)" }}>
        {/* Left: Deal Desk Exception Queue */}
        <div className="panel">
          <div className="panel-header">
            <div>
              <h3 className="panel-title">Deal Desk Validation Queue</h3>
              <p className="panel-subtitle">Select a deal to inspect Opportunity, Quote & Contract discrepancies.</p>
            </div>
            <select className="select-input" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} aria-label="Filter deal status">
              <option value="all">All Statuses</option>
              <option value="BLOCKED">Blocked</option>
              <option value="ESCALATED">Escalated</option>
              <option value="READY">Ready</option>
              <option value="BOOKED">Booked</option>
            </select>
          </div>
          <div className="table-wrap" style={{ maxHeight: 620, overflowY: "auto", overflowX: "auto" }}>
            <table className="data-table" style={{ fontSize: 12.2 }}>
              <thead>
                <tr>
                  <th style={{ padding: "7px 8px" }}>Deal / Account</th>
                  <th className="num-col" style={{ padding: "7px 8px" }}>ARR / Disc</th>
                  <th style={{ padding: "7px 6px" }}>Gates</th>
                  <th style={{ padding: "7px 8px" }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {queue.deals.map((d: any) => (
                  <tr
                    key={d.opp_code}
                    className={d.opp_code === selectedCode ? "row-selected" : ""}
                    style={{ cursor: "pointer" }}
                    onClick={() => {
                      setSelectedCode(d.opp_code);
                      setActionMsg(null);
                      setActionErr(null);
                    }}
                  >
                    <td style={{ padding: "7px 8px" }}>
                      <div style={{ fontWeight: 600 }}>
                        <span className="mono">{d.opp_code}</span> {d.is_scenario_3_anchor && <span className="status-pill status-accent" style={{ marginLeft: 4 }}>Scenario 3</span>}
                      </div>
                      <div style={{ fontSize: 11.5, color: "var(--charcoal-600)" }}>{d.account_name}</div>
                    </td>
                    <td className="num-col" style={{ padding: "7px 8px" }}>
                      <div>{fmtCurrency(d.quote_net_arr)}</div>
                      <div style={{ fontSize: 11, color: "var(--charcoal-500)" }}>{fmtPct(d.discount_pct)} disc</div>
                    </td>
                    <td className="mono" style={{ padding: "7px 6px" }}>{d.passed_gates}/{d.total_gates}</td>
                    <td style={{ padding: "7px 8px" }}><StatusBadge value={d.readiness_status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right: Three-Way Reconciliation & Remediation Workbench */}
        {detail && (
          <div className="panel">
            <div className="panel-header">
              <div>
                <h3 className="panel-title">
                  {detail.opportunity.opp_code} — {detail.account.name}
                </h3>
                <p className="panel-subtitle">
                  {detail.account.segment} | {detail.account.territory} | Owner: {detail.account.owner}
                </p>
              </div>
              <StatusBadge value={detail.readiness.readiness_status} />
            </div>

            {actionMsg && <div className="callout callout-ok">{actionMsg}</div>}
            {actionErr && <div className="callout callout-err">{actionErr}</div>}

            {/* Three-Way Side-by-Side Comparison */}
            <div style={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", color: "var(--charcoal-500)", marginBottom: 6 }}>
              Three-Way System Comparison (CRM vs. CPQ Quote vs. Contract)
            </div>
            <div className="table-wrap" style={{ marginBottom: 14 }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Field</th>
                    <th>CRM Opportunity ({detail.opportunity.opp_code})</th>
                    <th>CPQ Quote ({detail.quote.quote_code})</th>
                    <th>Contract ({detail.contract?.contract_code || "Pending"})</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><strong>Annualized ARR</strong></td>
                    <td className="tabular" style={{ color: Math.abs(detail.opportunity.acv_arr - detail.quote.net_arr) > 1 ? "var(--err-text)" : "inherit", fontWeight: 600 }}>
                      {fmtCurrency(detail.opportunity.acv_arr)}
                    </td>
                    <td className="tabular">{fmtCurrency(detail.quote.net_arr)} (List {fmtCurrency(detail.quote.list_price_arr)})</td>
                    <td className="tabular">{detail.contract ? fmtCurrency(detail.contract.contract_arr) : "—"}</td>
                  </tr>
                  <tr>
                    <td><strong>Discount / Terms</strong></td>
                    <td>{detail.opportunity.term_months} months</td>
                    <td style={{ color: detail.quote.discount_pct > 20 ? "var(--err-text)" : "inherit", fontWeight: 600 }}>
                      {fmtPct(detail.quote.discount_pct)} | {detail.quote.payment_terms}
                    </td>
                    <td>{detail.contract ? `${detail.contract.term_months}m | ${detail.contract.payment_terms}` : "—"}</td>
                  </tr>
                  <tr>
                    <td><strong>Start / Billing Date</strong></td>
                    <td className="mono">Close: {detail.opportunity.close_date}</td>
                    <td className="mono">Start: {detail.quote.proposed_start_date}</td>
                    <td className="mono">
                      {detail.contract ? (
                        <>
                          Start: {detail.contract.start_date}
                          <div style={{ color: detail.contract.billing_start_date !== detail.contract.start_date ? "var(--err-text)" : "inherit", fontWeight: 600 }}>
                            Billing: {detail.contract.billing_start_date}
                          </div>
                        </>
                      ) : "—"}
                    </td>
                  </tr>
                  <tr>
                    <td><strong>Legal Clause</strong></td>
                    <td>—</td>
                    <td>{detail.quote.non_standard_terms || "Standard"}</td>
                    <td style={{ color: detail.contract?.termination_clause !== "Standard Annual" ? "var(--err-text)" : "inherit", fontWeight: 600 }}>
                      {detail.contract?.termination_clause || "—"}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* 5 Deterministic Gates */}
            <div style={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", color: "var(--charcoal-500)", marginBottom: 6 }}>
              Deterministic Readiness Gates ({detail.readiness.passed_gates}/{detail.readiness.total_gates} Passed)
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 14 }}>
              {detail.readiness.gates.map((g: any) => (
                <div
                  key={g.gate_id}
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    justifyContent: "space-between",
                    gap: 10,
                    padding: "8px 10px",
                    border: "1px solid var(--border)",
                    borderRadius: 5,
                    background: g.passed ? "#f9fcfa" : "#fffaf9",
                  }}
                >
                  <div style={{ display: "flex", gap: 8, alignItems: "flex-start" }}>
                    {g.passed ? (
                      <CheckCircle2 size={16} color="#146c43" style={{ flexShrink: 0, marginTop: 2 }} />
                    ) : (
                      <XCircle size={16} color="#a61b1b" style={{ flexShrink: 0, marginTop: 2 }} />
                    )}
                    <div>
                      <div style={{ fontSize: 12.5, fontWeight: 600 }}>
                        {g.gate_id}: {g.name} <span className="mono" style={{ color: "var(--accent)" }}>[{g.policy_ref}]</span>
                      </div>
                      <div style={{ fontSize: 12, color: "var(--charcoal-600)" }}>{g.detail}</div>
                    </div>
                  </div>
                  <StatusBadge value={g.status} />
                </div>
              ))}
            </div>

            {/* Controlled Remediation Actions */}
            <div style={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", color: "var(--charcoal-500)", marginBottom: 6 }}>
              Controlled Deal Operations & Escalation Actions
            </div>
            <div className="controls-row" style={{ marginBottom: 16 }}>
              <button
                type="button"
                className="btn btn-sm"
                disabled={busy || detail.readiness.readiness_status === "BOOKED"}
                onClick={() => runAction("escalate_finance_legal", "Natalie Pierce (Deal Desk)", "Escalated open pricing, billing, and legal exceptions to Finance & Legal.")}
              >
                <ShieldAlert size={13} /> Escalate to Fin & Legal
              </button>
              <button
                type="button"
                className="btn btn-sm"
                disabled={busy || detail.readiness.gates[0].passed}
                onClick={() => runAction("sync_crm_arr", "Natalie Pierce (Deal Desk)", "Reconciled CRM Opportunity ARR to match signed Quote/Contract.")}
              >
                Sync CRM ARR
              </button>
              <button
                type="button"
                className="btn btn-sm"
                disabled={busy || detail.readiness.gates[3].passed}
                onClick={() => runAction("align_billing_date", "Natalie Pierce (Deal Desk)", "Aligned Contract billing start date to match subscription start date per POL-Q2C-004.")}
              >
                Align Billing Date
              </button>
              <button
                type="button"
                className="btn btn-sm"
                disabled={busy || detail.readiness.gates[2].passed}
                onClick={() => runAction("approve_finance", "Arthur Caldwell (Finance Director)", "Approved commercial discount exception and payment terms per POL-DISC-002.")}
              >
                Record Finance Approval
              </button>
              <button
                type="button"
                className="btn btn-sm"
                disabled={busy || detail.readiness.gates[4].passed}
                onClick={() => runAction("approve_legal", "Rebecca Sterling (Legal)", "Approved amended termination clause per POL-LEG-003.")}
              >
                Record Legal Approval
              </button>
              <button
                type="button"
                className="btn btn-sm btn-primary"
                disabled={busy || detail.readiness.readiness_status === "BOOKED"}
                onClick={() => runAction("finalize_booking", "Natalie Pierce (Deal Desk)", "All 5 deterministic gates verified; released order for booking and billing.")}
              >
                Finalize Booking
              </button>
            </div>

            {/* Retrieved Controlling Policies */}
            <div style={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", color: "var(--charcoal-500)", marginBottom: 6 }}>
              Retrieved Controlling Synthetic Policies (Hybrid RAG)
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 14 }}>
              {detail.readiness.policy_citations.slice(0, 3).map((c: any) => (
                <div key={c.chunk_id} style={{ padding: "8px 10px", background: "var(--surface-subtle)", border: "1px solid var(--border)", borderRadius: 4, fontSize: 12 }}>
                  <div style={{ fontWeight: 600, color: "var(--accent)" }}>
                    {c.policy_ref} — {c.title} ({c.section})
                  </div>
                  <div style={{ color: "var(--charcoal-700)", marginTop: 2 }}>{c.excerpt}</div>
                </div>
              ))}
            </div>

            {/* Deal Audit Trail */}
            {detail.audit_history.length > 0 && (
              <div>
                <div style={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", color: "var(--charcoal-500)", marginBottom: 6 }}>
                  Auditable Decision & Resolution History ({detail.audit_history.length})
                </div>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Time (UTC)</th>
                      <th>Actor</th>
                      <th>Action</th>
                      <th>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detail.audit_history.slice(0, 8).map((h: any, idx: number) => (
                      <tr key={idx}>
                        <td className="mono">{h.timestamp.replace("T", " ").slice(0, 19)}</td>
                        <td>{h.actor}</td>
                        <td className="mono">{h.action}</td>
                        <td>{h.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
