import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "../components/layout/AppShell";
import { CompanyResearchPage } from "../pages/CompanyResearchPage";
import { DashboardPage } from "../pages/DashboardPage";
import { PlaceholderStagePage } from "../pages/PlaceholderStagePage";

export function AppRouter() {
  return (
    <BrowserRouter>
      <AppShell>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/research" element={<CompanyResearchPage />} />
          <Route
            path="/evidence"
            element={
              <PlaceholderStagePage
                title="Evidence Explorer"
                phase="Planned: Phase 2 / Day 2"
                description="Inspect claim-level citations, passage texts, cutoff eligibility, and verification statuses."
              />
            }
          />
          <Route
            path="/forecasts"
            element={
              <PlaceholderStagePage
                title="Forecasts & Calibration"
                phase="Planned: Phase 4 / Day 4"
                description="Immutable probabilistic forecast commitments, horizons, benchmarks, and reliability plots."
              />
            }
          />
          <Route
            path="/portfolio"
            element={
              <PlaceholderStagePage
                title="Paper Portfolio"
                phase="Planned: Phase 4 / Day 4"
                description="Constraint-validated paper allocations, cash weight, sector caps, and stress metrics."
              />
            }
          />
          <Route
            path="/shocks"
            element={
              <PlaceholderStagePage
                title="Market Shock Lab"
                phase="Planned: Phase 5 / Day 5"
                description="Controlled macro shock, false-rumour quarantine, and poisoned-document resistance scenarios."
              />
            }
          />
          <Route
            path="/evaluation"
            element={
              <PlaceholderStagePage
                title="Evaluation"
                phase="Planned: Phase 5 / Day 5"
                description="Brier score, citation faithfulness, manipulation detection, and portfolio evaluation metrics."
              />
            }
          />
        </Routes>
      </AppShell>
    </BrowserRouter>
  );
}
