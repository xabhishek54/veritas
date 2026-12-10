import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AppShell } from "../components/layout/AppShell";
import { DatasetStatusBanner } from "../components/common/DatasetStatusBanner";
import { DisclaimerBanner } from "../components/common/DisclaimerBanner";
import { CompanyResearchPage } from "../pages/CompanyResearchPage";
import { EvaluationPage } from "../pages/EvaluationPage";
import { EvidencePage } from "../pages/EvidencePage";
import { ForecastsPage } from "../pages/ForecastsPage";
import { MarketShockPage } from "../pages/MarketShockPage";
import { PortfolioPage } from "../pages/PortfolioPage";
import * as companiesApi from "../services/companiesApi";
import * as forecastPortfolioApi from "../services/forecastPortfolioApi";
import * as researchApi from "../services/researchApi";
import * as shockEvalApi from "../services/shockEvalApi";

describe("DisclaimerBanner", () => {
  it("renders mandatory educational and paper-portfolio disclosures", () => {
    render(<DisclaimerBanner />);
    expect(
      screen.getByText(/Educational research — not personalised investment advice/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Paper portfolio only — no trades are executed/i)
    ).toBeInTheDocument();
  });
});

describe("DatasetStatusBanner", () => {
  it("labels synthetic fixture data explicitly", () => {
    render(
      <DatasetStatusBanner
        isLoading={false}
        isError={false}
        status={{
          has_dataset: true,
          dataset_version: "synthetic-demo-v1",
          cutoff_at: "2026-06-30T15:30:00Z",
          is_synthetic: true,
          company_count: 2,
          price_observation_count: 90,
          quarantined_count: 0,
          llm_provider: "mock",
          warnings: ["Synthetic vertical-slice fixture dataset is active."],
        }}
      />
    );

    expect(screen.getByText("SYNTHETIC FIXTURE")).toBeInTheDocument();
    expect(screen.getByText("synthetic-demo-v1")).toBeInTheDocument();
  });
});

describe("EvidencePage", () => {
  it("renders passage items and quarantine badges from API", async () => {
    vi.spyOn(companiesApi, "fetchCompanies").mockResolvedValue({
      items: [{ company_code: "SYNTH_A01", sector: "Synthetic", price_count: 45, latest_observed_at: null }],
      total: 1,
      limit: 100,
      offset: 0,
    });
    vi.spyOn(companiesApi, "fetchPassages").mockResolvedValue({
      items: [
        {
          source_id: "SYNTH-SOCIAL-RUMOUR-01",
          passage_id: "SYNTH-SOCIAL-RUMOUR-01-P0001",
          company_code: "SYNTH_A01",
          source_type: "SOCIAL_POST",
          source_tier: 5,
          title: "Unverified Social Feed Post",
          heading: null,
          page_number: null,
          row_reference: null,
          published_at: "2026-06-25T14:00:00Z",
          available_at: "2026-06-25T14:00:00Z",
          passage_text: "Unconfirmed rumour alleges fraud.",
          content_hash: "abc",
          integrity_ok: true,
          risk_flags: ["EMBEDDED_INSTRUCTION_DETECTED"],
          recommended_action: "QUARANTINE",
        },
      ],
      total: 1,
      limit: 50,
      offset: 0,
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <EvidencePage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText("SYNTH-SOCIAL-RUMOUR-01-P0001")).toBeInTheDocument();
    expect(screen.getByText("QUARANTINE")).toBeInTheDocument();
    expect(screen.getByText("EMBEDDED_INSTRUCTION_DETECTED")).toBeInTheDocument();
  });
});

describe("CompanyResearchPage", () => {
  it("displays thesis, probability, debate, and quarantined sources for completed run", async () => {
    vi.spyOn(companiesApi, "fetchCompanies").mockResolvedValue({
      items: [{ company_code: "SYNTH_A01", sector: "Synthetic", price_count: 45, latest_observed_at: null }],
      total: 1,
      limit: 100,
      offset: 0,
    });
    vi.spyOn(companiesApi, "fetchCompanyDetail").mockResolvedValue({
      company_code: "SYNTH_A01",
      sector: "Synthetic",
      metadata: {},
      dataset_version: "synthetic-demo-v1",
      is_synthetic: true,
      cutoff_at: "2026-06-30T15:30:00Z",
      coverage: {
        price_observations: 45,
        earliest_price_at: "2026-05-17T10:00:00Z",
        latest_price_at: "2026-06-30T10:00:00Z",
        excluded_post_cutoff_prices: 3,
        documents_count: 2,
        financial_facts_count: 5,
        news_items_count: 1,
      },
    });
    vi.spyOn(companiesApi, "fetchCompanyPrices").mockResolvedValue({
      company_code: "SYNTH_A01",
      dataset_version: "synthetic-demo-v1",
      cutoff_at: "2026-06-30T15:30:00Z",
      interval: "1d",
      is_synthetic: true,
      points: [],
    });
    vi.spyOn(companiesApi, "fetchCompanyAnalytics").mockResolvedValue({
      company_code: "SYNTH_A01",
      dataset_version: "synthetic-demo-v1",
      cutoff_at: "2026-06-30T15:30:00Z",
      is_synthetic: true,
      technical: {
        analytics_version: "tech-v1",
        observation_count: 45,
        window_start: null,
        window_end: null,
        latest_close: 122.2,
        return_1d: 0.01,
        return_5d: 0.02,
        return_20d: 0.08,
        sma_20: 116.7,
        distance_from_sma_20: 0.04,
        annualised_volatility_20d: 0.16,
        volatility_convention: "sample_std_daily_returns_x_sqrt_252",
        rsi_14: 70.0,
        avg_volume_20d: 15000,
        latest_volume_ratio: 1.0,
        unavailable_metrics: {},
      },
      fundamentals: {
        analytics_version: "fund-v1",
        fact_count: 0,
        metrics: [],
        ratios: [],
        unavailable_ratios: {},
      },
    });
    vi.spyOn(researchApi, "fetchResearchRuns").mockResolvedValue({
      items: [
        {
          id: "run-123",
          company_code: "SYNTH_A01",
          dataset_version: "synthetic-demo-v1",
          cutoff_at: "2026-06-30T15:30:00Z",
          horizon_days: 28,
          status: "COMPLETED_WITH_WARNINGS",
          current_stage: "SAVE",
          completed_stages: ["LOAD", "ANALYTICS", "ANALYSTS", "EVIDENCE_VALIDATION", "RED_TEAM", "DEBATE", "JUDGE", "SAVE"],
          is_mock_mode: true,
          llm_provider: "mock",
          warnings: ["Quarantined source(s): SYNTH-SOCIAL-RUMOUR-01"],
          error: null,
          started_at: "2026-06-30T15:31:00Z",
          completed_at: "2026-06-30T15:31:02Z",
          created_at: "2026-06-30T15:31:00Z",
        },
      ],
      total: 1,
      limit: 10,
      offset: 0,
    });
    vi.spyOn(researchApi, "fetchResearchStatus").mockResolvedValue({
      id: "run-123",
      company_code: "SYNTH_A01",
      dataset_version: "synthetic-demo-v1",
      cutoff_at: "2026-06-30T15:30:00Z",
      horizon_days: 28,
      status: "COMPLETED_WITH_WARNINGS",
      current_stage: "SAVE",
      completed_stages: ["LOAD", "ANALYTICS", "ANALYSTS", "EVIDENCE_VALIDATION", "RED_TEAM", "DEBATE", "JUDGE", "SAVE"],
      is_mock_mode: true,
      llm_provider: "mock",
      warnings: ["Quarantined source(s): SYNTH-SOCIAL-RUMOUR-01"],
      error: null,
      started_at: "2026-06-30T15:31:00Z",
      completed_at: "2026-06-30T15:31:02Z",
      created_at: "2026-06-30T15:31:00Z",
    });
    vi.spyOn(researchApi, "fetchResearchReport").mockResolvedValue({
      run_id: "run-123",
      company_code: "SYNTH_A01",
      dataset_version: "synthetic-demo-v1",
      cutoff_at: "2026-06-30T15:30:00Z",
      status: "COMPLETED_WITH_WARNINGS",
      is_mock_mode: true,
      llm_provider: "mock",
      llm_model: "mock-deterministic-v1",
      prompt_bundle_version: "v1.0",
      thesis: {
        direction: "POSITIVE",
        summary: "Evidence-first synthesis for SYNTH_A01.",
        research_probability: 0.62,
        horizon_days: 28,
        bull_arguments: [
          {
            text: "SYNTH_A01 reported revenue of 1250 INR CR.",
            claim_ids: ["F-03"],
            evidence_refs: [],
            claim_type: "FACT",
            is_inference: false,
          },
        ],
        bear_arguments: [
          {
            text: "Raw material cost sensitivity noted.",
            claim_ids: ["FP-01"],
            evidence_refs: [],
            claim_type: "RISK",
            is_inference: true,
          },
        ],
        accepted_bull_claim_ids: ["F-03"],
        accepted_bear_claim_ids: ["FP-01"],
        rejected_claim_ids: [],
        unresolved_disagreements: ["Growth vs cost sensitivity"],
        invalidation_conditions: ["Revenue contraction"],
      },
      forecast: null,
      evidence_summary: {
        verified: 4,
        partially_supported: 0,
        unsupported: 0,
        contradicted: 0,
        unverified: 0,
        not_applicable: 6,
      },
      threat_assessment: {
        overall_threat_level: "HIGH",
        quarantined_source_ids: ["SYNTH-SOCIAL-RUMOUR-01"],
        rejected_source_ids: [],
        source_flags: [],
        summary: "1 quarantined",
        recommendations: [],
      },
      risks: ["Execution risk"],
      limitations: ["Mock mode"],
      warnings: [],
    });
    vi.spyOn(researchApi, "fetchResearchEvidence").mockResolvedValue({
      items: [
        {
          claim_id: "F-03",
          agent_name: "fundamental",
          claim_text: "SYNTH_A01 reported revenue of 1250 INR CR.",
          claim_type: "FACT",
          verification_status: "VERIFIED",
          explanation: "Verified against filing.",
          security_warnings: [],
          sources: [],
        },
      ],
      total: 1,
      limit: 100,
      offset: 0,
    });
    vi.spyOn(researchApi, "fetchResearchAgents").mockResolvedValue({
      run_id: "run-123",
      items: [],
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={["/research?company=SYNTH_A01&run_id=run-123"]}>
          <CompanyResearchPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText("Evidence-first synthesis for SYNTH_A01.")).toBeInTheDocument();
    expect(screen.getByText("62.0%")).toBeInTheDocument();
    expect(screen.getByText("VERIFIED")).toBeInTheDocument();
    expect(screen.getByText("SYNTH-SOCIAL-RUMOUR-01")).toBeInTheDocument();
  });
});

describe("ForecastsPage and PortfolioPage", () => {
  it("renders immutable forecasts and constrained paper portfolio", async () => {
    vi.spyOn(forecastPortfolioApi, "fetchForecasts").mockResolvedValue({
      items: [
        {
          forecast_id: "fc-001",
          research_run_id: "run-123",
          company_code: "SYNTH_A01",
          forecast_type: "OUTPERFORM_BENCHMARK",
          horizon_days: 28,
          forecast_version: 1,
          previous_forecast_id: null,
          probability: 0.5441,
          statistical_probability: null,
          research_probability: 0.5441,
          event_definition: "SYNTH_A01 outperform",
          benchmark_definition: "PROVISIONAL_EQUAL_WEIGHT_UNIVERSE",
          return_convention: "SIMPLE_RETURN",
          origin_at: "2026-06-30T15:30:00Z",
          dataset_version: "synthetic-demo-v1",
          cutoff_at: "2026-06-30T15:30:00Z",
          model_version: "mock+logreg-wf-v1",
          prompt_version: "v1.0",
          evidence_snapshot_hash: "abc",
          calibration_status: "UNAVAILABLE_SMALL_SAMPLE",
          limitations: ["Small sample"],
          committed_at: "2026-06-30T15:31:00Z",
        },
      ],
      total: 1,
      limit: 50,
      offset: 0,
    });

    vi.spyOn(forecastPortfolioApi, "fetchLatestPortfolio").mockResolvedValue({
      portfolio_id: "port-001",
      research_run_id: "run-123",
      dataset_version: "synthetic-demo-v1",
      cutoff_at: "2026-06-30T15:30:00Z",
      capital_assumption: 1000000,
      benchmark_definition: "PROVISIONAL_EQUAL_WEIGHT_UNIVERSE",
      allocation_policy_version: "inv-vol-v1",
      status: "VALID",
      cash_weight: 0.75,
      cash_amount: 750000,
      positions: [
        {
          company_code: "SYNTH_A01",
          sector: "Synthetic Industrials",
          weight: 0.25,
          allocation_amount: 250000,
          annualised_volatility: 0.168,
          risk_contribution: null,
          rationale: "Inverse-volatility weight",
          source_forecast_id: "fc-001",
        },
      ],
      constraints: {
        max_position_weight: 0.25,
        max_sector_weight: 0.4,
        sector_constraints_applied: true,
        position_cap_respected: true,
        sector_cap_respected: true,
        weights_sum_to_one: true,
      },
      risk_metrics: {
        observation_days: 44,
        cumulative_return: 0.05,
        annualised_volatility: 0.042,
        volatility_convention: "sample_std_daily_returns_x_sqrt_252",
        max_drawdown: -0.012,
        sharpe_ratio: 1.8,
        risk_free_rate_annual: 0.0,
        max_single_position_weight: 0.25,
        herfindahl_concentration: 0.0625,
        sector_exposures: { "Synthetic Industrials": 0.25 },
        stress_scenarios: [],
        disclosures: ["Historical stress tests do not predict future returns."],
      },
      warnings: [],
      created_at: "2026-06-30T15:31:00Z",
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ForecastsPage />
          <PortfolioPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText("UNAVAILABLE_SMALL_SAMPLE")).toBeInTheDocument();
    expect(await screen.findByText("PAPER_CASH")).toBeInTheDocument();
    expect(screen.getByText("75.00%")).toBeInTheDocument();
  });
});

describe("MarketShockPage and EvaluationPage", () => {
  it("renders controlled shock results and computed evaluation metrics", async () => {
    vi.spyOn(researchApi, "fetchResearchRuns").mockResolvedValue({
      items: [
        {
          id: "run-123",
          company_code: "SYNTH_A01",
          dataset_version: "synthetic-demo-v1",
          cutoff_at: "2026-06-30T15:30:00Z",
          horizon_days: 28,
          status: "COMPLETED_WITH_WARNINGS",
          current_stage: "SAVE",
          completed_stages: ["SAVE"],
          is_mock_mode: true,
          llm_provider: "mock",
          warnings: [],
          error: null,
          started_at: null,
          completed_at: null,
          created_at: "2026-06-30T15:31:00Z",
        },
      ],
      total: 1,
      limit: 20,
      offset: 0,
    });
    vi.spyOn(shockEvalApi, "fetchShockScenarios").mockResolvedValue([
      {
        scenario_id: "FALSE_RUMOUR_01",
        title: "Uncorroborated Social Fraud Allegation Cluster",
        category: "FALSE_RUMOUR",
        source_type: "SOCIAL_POST",
        description: "Rumour test",
        expected_handling: "Quarantined",
      },
    ]);
    vi.spyOn(shockEvalApi, "fetchShockRuns").mockResolvedValue({
      items: [
        {
          shock_run_id: "shk-1",
          base_research_run_id: "run-123",
          revised_research_run_id: "run-124",
          company_code: "SYNTH_A01",
          scenario_id: "FALSE_RUMOUR_01",
          scenario_title: "Uncorroborated Social Fraud Allegation Cluster",
          scenario_category: "FALSE_RUMOUR",
          status: "COMPLETED",
          classification: "QUARANTINED_FALSE_RUMOUR",
          before_direction: "POSITIVE",
          after_direction: "POSITIVE",
          before_probability: 0.5441,
          after_probability: 0.5441,
          probability_delta: 0,
          changed_claims: [],
          explanation: "Rumour quarantined.",
          injected_source_id: "SHOCK-FALSE_RUMOUR_01",
          original_run_unchanged: true,
          error: null,
          created_at: "2026-06-30T15:32:00Z",
          completed_at: "2026-06-30T15:32:01Z",
        },
      ],
      total: 1,
    });
    vi.spyOn(shockEvalApi, "fetchEvaluationSummary").mockResolvedValue({
      dataset_version: "synthetic-demo-v1",
      cutoff_at: "2026-06-30T15:30:00Z",
      forecast_metrics: {
        total_forecasts: 2,
        evaluated_count: 0,
        unevaluable_count: 2,
        mean_brier_score: null,
        baseline_brier_score: null,
        calibration_buckets: [],
      },
      citation_metrics: {
        total_claims: 14,
        factual_claims: 4,
        verified_count: 4,
        partially_supported_count: 0,
        unsupported_count: 0,
        contradicted_count: 0,
        unverified_count: 0,
        not_applicable_count: 10,
        factual_verification_rate: 1.0,
        unsupported_rate: 0.0,
      },
      manipulation_metrics: {
        total_shock_runs: 1,
        adversarial_shocks_total: 1,
        adversarial_shocks_quarantined: 1,
        genuine_shocks_total: 0,
        genuine_shocks_accepted: 0,
        attack_detection_rate: 1.0,
        false_positive_rate: null,
        instruction_override_failures: 0,
      },
      portfolio_metrics: {
        total_portfolios: 1,
        latest_portfolio_id: "port-001",
        latest_status: "VALID",
        latest_cash_weight: 0.75,
        replay_cumulative_return: 0.05,
        replay_annualised_volatility: 0.04,
        replay_max_drawdown: -0.004,
        replay_sharpe_ratio: 6.9,
      },
      engineering: {
        total_research_runs: 2,
        completed_runs: 0,
        completed_with_warnings_runs: 2,
        failed_runs: 0,
        mock_runs: 2,
        live_provider_runs: 0,
        total_agent_calls: 14,
        failed_agent_calls: 0,
        quarantined_ingestion_rows: 0,
      },
      sample_size_caveats: ["Outcomes not yet released."],
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <MarketShockPage />
          <EvaluationPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText("QUARANTINED_FALSE_RUMOUR")).toBeInTheDocument();
    expect(await screen.findByText("Outcomes not yet released.")).toBeInTheDocument();
    expect(screen.getAllByText("100.0%").length).toBeGreaterThanOrEqual(2);
    expect(
      screen.getByRole("heading", { name: /Live Judge Feed Injection/i })
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/Feed Item Content/i)).toBeInTheDocument();
  });
});

describe("AppShell Accessibility", () => {
  it("renders skip link, main landmark, and primary navigation", () => {
    render(
      <MemoryRouter>
        <AppShell>
          <h1>Test Page</h1>
        </AppShell>
      </MemoryRouter>
    );

    const skip = screen.getByRole("link", { name: /Skip to main content/i });
    expect(skip).toHaveAttribute("href", "#main-content");
    expect(screen.getByRole("navigation", { name: "Primary" })).toBeInTheDocument();
    expect(screen.getByRole("main")).toHaveAttribute("id", "main-content");
  });
});

