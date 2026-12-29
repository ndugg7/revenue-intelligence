import React, { useState } from "react";
import { Info } from "lucide-react";

interface MetricCardProps {
  label: string;
  value: string;
  subtext?: string;
  definition?: { label: string; formula: string; notes: string };
  tone?: "default" | "ok" | "warn" | "err";
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  subtext,
  definition,
  tone = "default",
}) => {
  const [showDef, setShowDef] = useState(false);
  const valColor =
    tone === "ok"
      ? "var(--ok-text)"
      : tone === "warn"
      ? "var(--warn-text)"
      : tone === "err"
      ? "var(--err-text)"
      : "var(--charcoal-900)";

  return (
    <div className="kpi-card">
      <div className="kpi-label">
        <span>{label}</span>
        {definition && (
          <button
            type="button"
            title={`${definition.formula} — ${definition.notes}`}
            onClick={() => setShowDef((s) => !s)}
            style={{
              background: "none",
              border: "none",
              padding: 0,
              cursor: "pointer",
              color: showDef ? "var(--accent)" : "var(--charcoal-500)",
              display: "inline-flex",
              alignItems: "center",
            }}
            aria-label={`Metric definition for ${label}`}
          >
            <Info size={13} />
          </button>
        )}
      </div>
      <div className="kpi-value tabular" style={{ color: valColor }}>
        {value}
      </div>
      {subtext && <div className="kpi-sub">{subtext}</div>}
      {showDef && definition && (
        <div
          style={{
            marginTop: 6,
            padding: "6px 8px",
            background: "var(--surface-subtle)",
            border: "1px solid var(--border)",
            borderRadius: 4,
            fontSize: 11.5,
            color: "var(--charcoal-700)",
          }}
        >
          <div className="mono" style={{ fontSize: 11, color: "var(--accent)", marginBottom: 3 }}>
            {definition.formula}
          </div>
          <div>{definition.notes}</div>
        </div>
      )}
    </div>
  );
};
