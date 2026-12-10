import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "../components/layout/AppShell";
import { CompanyResearchPage } from "../pages/CompanyResearchPage";
import { DashboardPage } from "../pages/DashboardPage";
import { EvaluationPage } from "../pages/EvaluationPage";
import { EvidencePage } from "../pages/EvidencePage";
import { ForecastsPage } from "../pages/ForecastsPage";
import { MarketShockPage } from "../pages/MarketShockPage";
import { PortfolioPage } from "../pages/PortfolioPage";

export function AppRouter() {
  return (
    <BrowserRouter>
      <AppShell>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/research" element={<CompanyResearchPage />} />
          <Route path="/evidence" element={<EvidencePage />} />
          <Route path="/forecasts" element={<ForecastsPage />} />
          <Route path="/portfolio" element={<PortfolioPage />} />
          <Route path="/shocks" element={<MarketShockPage />} />
          <Route path="/evaluation" element={<EvaluationPage />} />
        </Routes>
      </AppShell>
    </BrowserRouter>
  );
}
