import React from "react";

interface StatusBadgeProps {
  value: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ value }) => {
  const v = (value || "").toLowerCase();
  let cls = "status-neutral";
  if (
    ["passed", "pass", "ready", "booked", "resolved", "approved", "balanced", "strong", "positive", "answered", "filled", "converted to opp"].includes(v)
  ) {
    cls = "status-ok";
  } else if (
    ["blocked", "fail", "overloaded", "p1-critical", "critical", "coverage gap", "friction", "blocked_security", "breached"].includes(v)
  ) {
    cls = "status-err";
  } else if (
    ["escalated", "pending", "open", "in progress", "p2-high", "high", "moderate", "abstained", "onboarding", "offer extended"].includes(v)
  ) {
    cls = "status-warn";
  } else if (["slack capacity", "tier 1", "commit"].includes(v)) {
    cls = "status-accent";
  }

  return <span className={`status-pill ${cls}`}>{value}</span>;
};
