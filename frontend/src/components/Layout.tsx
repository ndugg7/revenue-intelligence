import React, { useState } from "react";
import {
  BarChart3,
  BookOpen,
  Building2,
  ClipboardCheck,
  Database,
  Menu,
  MessageSquareText,
  RotateCcw,
  TrendingUp,
  Users,
  X,
} from "lucide-react";

export type ModuleKey =
  | "executive"
  | "revops"
  | "salesops"
  | "dealops"
  | "gtm"
  | "forecasting"
  | "copilot"
  | "methodology";

interface LayoutProps {
  activeModule: ModuleKey;
  onSelectModule: (key: ModuleKey) => void;
  onLaunchScenario: (scenario: 1 | 2 | 3 | 4) => void;
  onResetDemo: () => Promise<void>;
  resetting: boolean;
  children: React.ReactNode;
}

const NAV_ITEMS: { key: ModuleKey; label: string; group: "Analytics & Operations" | "Intelligence & Evidence"; icon: React.ReactNode }[] = [
  { key: "executive", label: "Executive Overview", group: "Analytics & Operations", icon: <BarChart3 size={16} /> },
  { key: "revops", label: "Revenue Operations", group: "Analytics & Operations", icon: <Database size={16} /> },
  { key: "salesops", label: "Commercial Sales Ops", group: "Analytics & Operations", icon: <Users size={16} /> },
  { key: "dealops", label: "Deal Operations", group: "Analytics & Operations", icon: <ClipboardCheck size={16} /> },
  { key: "gtm", label: "Enterprise GTM", group: "Intelligence & Evidence", icon: <Building2 size={16} /> },
  { key: "forecasting", label: "Forecasting & Scenarios", group: "Intelligence & Evidence", icon: <TrendingUp size={16} /> },
  { key: "copilot", label: "Operations Copilot (RAG)", group: "Intelligence & Evidence", icon: <MessageSquareText size={16} /> },
  { key: "methodology", label: "Methodology & Evidence", group: "Intelligence & Evidence", icon: <BookOpen size={16} /> },
];

const MODULE_HEADERS: Record<ModuleKey, { title: string; subtitle: string }> = {
  executive: {
    title: "Executive Revenue Overview",
    subtitle: "ARR, bookings, pipeline coverage, quota attainment, and strictly separated financial metrics.",
  },
  revops: {
    title: "Revenue Operations Workspace",
    subtitle: "CRM data-quality monitoring, operational request queue, SLA tracking, controlled fixes, and audit log.",
  },
  salesops: {
    title: "Commercial Sales Operations",
    subtitle: "Sales roster, territory capacity, lead routing exceptions, headcount ramp, and redistribution simulator.",
  },
  dealops: {
    title: "Deal Operations & Quote-to-Cash Desk",
    subtitle: "Deterministic 5-gate order validation, policy citations, Finance/Legal escalation, and booking readiness.",
  },
  gtm: {
    title: "Enterprise GTM & Account Intelligence",
    subtitle: "Explainable account scoring, buying-committee maps, expansion signals, events, and illustrative workflow ROI.",
  },
  forecasting: {
    title: "Forecasting & Scenario Analytics",
    subtitle: "Chronological holdout-validated forecasting, regional deterioration diagnostics, and separated what-if scenarios.",
  },
  copilot: {
    title: "Operations Copilot & Policy RAG",
    subtitle: "Deterministic hybrid BM25 + local vector policy retrieval paired with parameterized read-only SQL analytics.",
  },
  methodology: {
    title: "Methodology, Validation & Governance",
    subtitle: "Dataset generation, metric definitions, holdout verification, retrieval architecture, security controls, and limitations.",
  },
};

export const Layout: React.FC<LayoutProps> = ({
  activeModule,
  onSelectModule,
  onLaunchScenario,
  onResetDemo,
  resetting,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleNav = (key: ModuleKey) => {
    onSelectModule(key);
    setMobileOpen(false);
  };

  return (
    <div className="app-shell">
      <div
        className={`mobile-backdrop ${mobileOpen ? "open" : ""}`}
        onClick={() => setMobileOpen(false)}
      />

      <aside className={`sidebar ${mobileOpen ? "open" : ""}`} aria-label="Primary Navigation">
        <div className="sidebar-brand">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h1 className="sidebar-brand-title">Revenue Intelligence</h1>
            <button
              type="button"
              className="mobile-menu-btn"
              onClick={() => setMobileOpen(false)}
              style={{ background: "transparent", borderColor: "#334c6e", color: "#fff" }}
              aria-label="Close navigation"
            >
              <X size={16} />
            </button>
          </div>
          <div className="sidebar-brand-sub">Veridian Cloud Systems (Synthetic)</div>
        </div>

        <div className="sidebar-section-label">Analytics & Operations</div>
        {NAV_ITEMS.filter((i) => i.group === "Analytics & Operations").map((item) => (
          <button
            key={item.key}
            type="button"
            className={`nav-item ${activeModule === item.key ? "active" : ""}`}
            onClick={() => handleNav(item.key)}
          >
            {item.icon}
            <span>{item.label}</span>
          </button>
        ))}

        <div className="sidebar-section-label">Intelligence & Evidence</div>
        {NAV_ITEMS.filter((i) => i.group === "Intelligence & Evidence").map((item) => (
          <button
            key={item.key}
            type="button"
            className={`nav-item ${activeModule === item.key ? "active" : ""}`}
            onClick={() => handleNav(item.key)}
          >
            {item.icon}
            <span>{item.label}</span>
          </button>
        ))}

        <div className="sidebar-section-label">Guided Scenarios</div>
        <div style={{ padding: "4px 12px 12px", display: "flex", flexDirection: "column", gap: 6 }}>
          {[
            { id: 1 as const, label: "1. NE Forecast Miss" },
            { id: 2 as const, label: "2. Territory Imbalance" },
            { id: 3 as const, label: "3. Blocked Deal OPP-1042" },
            { id: 4 as const, label: "4. Northstar Expansion" },
          ].map((sc) => (
            <button
              key={sc.id}
              type="button"
              onClick={() => {
                onLaunchScenario(sc.id);
                setMobileOpen(false);
              }}
              style={{
                background: "#132238",
                border: "1px solid #263d5e",
                borderRadius: 4,
                color: "#cfe0f5",
                fontSize: 12,
                padding: "6px 9px",
                textAlign: "left",
                cursor: "pointer",
              }}
            >
              {sc.label}
            </button>
          ))}
        </div>

        <div className="sidebar-footer">
          <div style={{ marginBottom: 8 }}>
            <strong style={{ color: "#e2e8f0" }}>Mode:</strong> Deterministic SQL + Hybrid RAG (Live LLM Off)
          </div>
          <button
            type="button"
            className="btn btn-sm"
            disabled={resetting}
            onClick={onResetDemo}
            style={{
              width: "100%",
              justifyContent: "center",
              background: "#16263d",
              borderColor: "#2d4669",
              color: "#e2e8f0",
            }}
          >
            <RotateCcw size={13} />
            <span>{resetting ? "Resetting..." : "Reset Synthetic DB"}</span>
          </button>
        </div>
      </aside>

      <div className="main-area">
        <div className="synthetic-banner">
          <span>
            <strong>Independent Portfolio Proof of Concept:</strong> All accounts, personnel, contracts, and policies belong to fictional{" "}
            <em>Veridian Cloud Systems</em> (deterministic synthetic dataset, seed 202604). Not affiliated with any employer.
          </span>
          <span className="mono" style={{ fontSize: 11.5, color: "#93c5fd" }}>
            As-of: 2026-12-28 | SQLite + Hybrid RAG
          </span>
        </div>

        <header className="topbar">
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <button
              type="button"
              className="mobile-menu-btn"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <div>
              <h2 style={{ margin: 0, fontSize: 17, fontWeight: 700, color: "var(--charcoal-900)" }}>
                {MODULE_HEADERS[activeModule].title}
              </h2>
              <div style={{ fontSize: 12.5, color: "var(--charcoal-500)" }}>
                {MODULE_HEADERS[activeModule].subtitle}
              </div>
            </div>
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>
    </div>
  );
};
