import React, { useState } from "react";
import { apiPost } from "./api/client";
import { Layout, ModuleKey } from "./components/Layout";
import { CommercialSalesOps } from "./pages/CommercialSalesOps";
import { DealOperations } from "./pages/DealOperations";
import { EnterpriseGTM } from "./pages/EnterpriseGTM";
import { ExecutiveOverview } from "./pages/ExecutiveOverview";
import { ForecastingScenarios } from "./pages/ForecastingScenarios";
import { MethodologyEvidence } from "./pages/MethodologyEvidence";
import { OperationsCopilot } from "./pages/OperationsCopilot";
import { RevenueOperations } from "./pages/RevenueOperations";

export const App: React.FC = () => {
  const [activeModule, setActiveModule] = useState<ModuleKey>("executive");
  const [salesOpsTab, setSalesOpsTab] = useState<"capacity" | "simulator" | "roster" | "routing">("capacity");
  const [forecastTab, setForecastTab] = useState<"forecast" | "diagnostics" | "whatif">("forecast");
  const [dealOppCode, setDealOppCode] = useState("OPP-1042");
  const [gtmAccountCode, setGtmAccountCode] = useState("ACC-0014");
  const [resetting, setResetting] = useState(false);
  const [refreshNonce, setRefreshNonce] = useState(0);

  const handleLaunchScenario = (scenario: 1 | 2 | 3 | 4) => {
    if (scenario === 1) {
      setForecastTab("diagnostics");
      setActiveModule("forecasting");
    } else if (scenario === 2) {
      setSalesOpsTab("simulator");
      setActiveModule("salesops");
    } else if (scenario === 3) {
      setDealOppCode("OPP-1042");
      setActiveModule("dealops");
    } else if (scenario === 4) {
      setGtmAccountCode("ACC-0014");
      setActiveModule("gtm");
    }
  };

  const handleResetDemo = async () => {
    setResetting(true);
    try {
      await apiPost("/api/admin/reset-synthetic", {});
      setRefreshNonce((n) => n + 1);
    } finally {
      setResetting(false);
    }
  };

  return (
    <Layout
      activeModule={activeModule}
      onSelectModule={setActiveModule}
      onLaunchScenario={handleLaunchScenario}
      onResetDemo={handleResetDemo}
      resetting={resetting}
    >
      <div key={refreshNonce}>
        {activeModule === "executive" && <ExecutiveOverview onLaunchScenario={handleLaunchScenario} />}
        {activeModule === "revops" && <RevenueOperations />}
        {activeModule === "salesops" && <CommercialSalesOps initialTab={salesOpsTab} />}
        {activeModule === "dealops" && <DealOperations initialOppCode={dealOppCode} />}
        {activeModule === "gtm" && <EnterpriseGTM initialAccountCode={gtmAccountCode} />}
        {activeModule === "forecasting" && <ForecastingScenarios initialTab={forecastTab} />}
        {activeModule === "copilot" && <OperationsCopilot />}
        {activeModule === "methodology" && <MethodologyEvidence />}
      </div>
    </Layout>
  );
};

export default App;
