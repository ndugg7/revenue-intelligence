import React, { useEffect, useState } from "react";
import { apiGet } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";

export const MethodologyEvidence: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet<any>("/api/methodology").then(setData);
  }, []);

  if (!data) return <div className="panel">Loading methodology and validation evidence...</div>;

  return (
    <div>
      <div className="callout">
        <strong>Independent Proof of Concept Disclosure:</strong> {data.independence_notice}
      </div>

      <div className="grid-2">
        <div className="panel">
          <div className="panel-header">
            <h3 className="panel-title">Execution & Model Transparency</h3>
            <StatusBadge value={data.live_llm_enabled ? "Live LLM Enabled" : "Deterministic Mode"} />
          </div>
          <table className="data-table">
            <tbody>
              <tr>
                <td><strong>Live External LLM Enabled</strong></td>
                <td className="mono">{String(data.live_llm_enabled)}</td>
              </tr>
              <tr>
                <td><strong>Copilot Architecture</strong></td>
                <td>{data.copilot_execution_mode}</td>
              </tr>
              <tr>
                <td><strong>Synthetic Dataset Seed</strong></td>
                <td className="mono">{data.dataset_seed}</td>
              </tr>
              <tr>
                <td><strong>Forecasting Model</strong></td>
                <td>{data.forecasting_methodology.model}</td>
              </tr>
              <tr>
                <td><strong>Holdout Evaluation</strong></td>
                <td>{data.forecasting_methodology.holdout_validation}</td>
              </tr>
              <tr>
                <td><strong>Account Priority Rubric</strong></td>
                <td>{data.scoring_methodology.rubric}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="panel">
          <div className="panel-header">
            <h3 className="panel-title">Retrieval & Security Controls</h3>
          </div>
          <div style={{ fontSize: 12.5, marginBottom: 10 }}>
            <div><strong>Lexical Retrieval:</strong> {data.retrieval_architecture.lexical}</div>
            <div style={{ marginTop: 4 }}><strong>Vector Retrieval:</strong> {data.retrieval_architecture.vector}</div>
            <div style={{ marginTop: 4 }}><strong>Hybrid Fusion:</strong> {data.retrieval_architecture.fusion}</div>
          </div>
          <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 4 }}>Active Security Controls:</div>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.2, color: "var(--charcoal-700)" }}>
            {data.security_controls.map((c: string, i: number) => (
              <li key={i} style={{ marginBottom: 3 }}>{c}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* Live Synthetic Dataset Validation Report */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h3 className="panel-title">Live Synthetic Dataset Integrity & Validation Report</h3>
            <p className="panel-subtitle">
              Programmatically verified against live SQLite database ({data.dataset_validation.passed_checks}/{data.dataset_validation.total_checks} checks passed)
            </p>
          </div>
          <StatusBadge value={data.dataset_validation.status} />
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Validation Check</th>
                <th>Status</th>
                <th>Measured Evidence</th>
              </tr>
            </thead>
            <tbody>
              {data.dataset_validation.checks.map((c: any) => (
                <tr key={c.check}>
                  <td style={{ fontWeight: 600 }}>{c.check}</td>
                  <td><StatusBadge value={c.passed ? "PASS" : "FAIL"} /></td>
                  <td>{c.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Documented Metric Definitions */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h3 className="panel-title">Documented Financial & Operational Metric Definitions</h3>
            <p className="panel-subtitle">Strict accounting discipline: Bookings (TCV), ARR Bookings, Active Installed ARR, Recognized Revenue, and Open Pipeline are never conflated.</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Metric</th>
                <th>Exact Formula</th>
                <th>Governance Notes</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.metric_definitions).map(([k, def]: [string, any]) => (
                <tr key={k}>
                  <td style={{ fontWeight: 600 }}>{def.label}</td>
                  <td className="mono">{def.formula}</td>
                  <td style={{ fontSize: 12.2 }}>{def.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Analytical Limitations */}
      <div className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Known Analytical & Operational Limitations</h3>
        </div>
        <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13, color: "var(--charcoal-700)" }}>
          {data.limitations.map((l: string, i: number) => (
            <li key={i} style={{ marginBottom: 5 }}>{l}</li>
          ))}
        </ul>
      </div>
    </div>
  );
};
