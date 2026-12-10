export interface DatasetStatus {
  has_dataset: boolean;
  dataset_version: string | null;
  cutoff_at: string | null;
  is_synthetic: boolean;
  company_count: number;
  price_observation_count: number;
  quarantined_count: number;
  llm_provider: string;
  warnings: string[];
}

export interface CompanySummary {
  company_code: string;
  sector: string | null;
  price_count: number;
  latest_observed_at: string | null;
}

export interface CompanyListResponse {
  items: CompanySummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface DataCoverage {
  price_observations: number;
  earliest_price_at: string | null;
  latest_price_at: string | null;
  excluded_post_cutoff_prices: number;
  documents_count: number;
  financial_facts_count: number;
  news_items_count: number;
}

export interface CompanyDetail {
  company_code: string;
  sector: string | null;
  metadata: Record<string, unknown>;
  dataset_version: string;
  is_synthetic: boolean;
  cutoff_at: string | null;
  coverage: DataCoverage;
}

export interface PriceSeriesPoint {
  observed_at: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number;
  volume: number | null;
}

export interface PriceSeriesResponse {
  company_code: string;
  dataset_version: string;
  cutoff_at: string | null;
  interval: string;
  is_synthetic: boolean;
  points: PriceSeriesPoint[];
}

export interface ApiErrorEnvelope {
  error?: {
    code: string;
    message: string;
    request_id: string;
  };
}

export interface TechnicalMetrics {
  analytics_version: string;
  observation_count: number;
  window_start: string | null;
  window_end: string | null;
  latest_close: number | null;
  return_1d: number | null;
  return_5d: number | null;
  return_20d: number | null;
  sma_20: number | null;
  distance_from_sma_20: number | null;
  annualised_volatility_20d: number | null;
  volatility_convention: string;
  rsi_14: number | null;
  avg_volume_20d: number | null;
  latest_volume_ratio: number | null;
  unavailable_metrics: Record<string, string>;
}

export interface MetricSummary {
  metric_name: string;
  latest_value: number;
  unit: string | null;
  latest_period_end: string | null;
  latest_available_at: string | null;
  prior_value: number | null;
  prior_period_end: string | null;
  period_change_pct: number | null;
  document_id: string;
  passage_id: string | null;
}

export interface DerivedRatio {
  ratio_name: string;
  value: number;
  period_end: string | null;
  numerator_metric: string;
  denominator_metric: string;
}

export interface FundamentalMetrics {
  analytics_version: string;
  fact_count: number;
  metrics: MetricSummary[];
  ratios: DerivedRatio[];
  unavailable_ratios: Record<string, string>;
}

export interface CompanyAnalyticsResponse {
  company_code: string;
  dataset_version: string;
  cutoff_at: string | null;
  is_synthetic: boolean;
  technical: TechnicalMetrics;
  fundamentals: FundamentalMetrics;
}

export interface PassageListItem {
  source_id: string;
  passage_id: string;
  company_code: string | null;
  source_type: string;
  source_tier: number;
  title: string | null;
  heading: string | null;
  page_number: number | null;
  row_reference: string | null;
  published_at: string | null;
  available_at: string | null;
  passage_text: string;
  content_hash: string;
  integrity_ok: boolean;
  risk_flags: string[];
  recommended_action: "ACCEPT" | "QUARANTINE" | "REJECT";
}

export interface PassageListResponse {
  items: PassageListItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface PassageDetailResponse extends PassageListItem {
  temporally_eligible: boolean;
}

export interface EvidenceReference {
  source_id: string;
  passage_id: string;
}

export interface ResearchArgument {
  text: string;
  claim_ids: string[];
  evidence_refs: EvidenceReference[];
  claim_type: "FACT" | "INTERPRETATION" | "INFERENCE" | "ASSUMPTION" | "RISK";
  is_inference: boolean;
}

export interface RedTeamSourceFlag {
  source_id: string;
  passage_id: string | null;
  risk_flags: string[];
  suspicious_instruction_detected: boolean;
  corroboration_status: "CORROBORATED" | "UNCORROBORATED" | "PRIMARY_SOURCE";
  recommended_action: "ACCEPT" | "QUARANTINE" | "REJECT";
  explanation: string;
}

export interface RedTeamOutput {
  overall_threat_level: "LOW" | "ELEVATED" | "HIGH";
  quarantined_source_ids: string[];
  rejected_source_ids: string[];
  source_flags: RedTeamSourceFlag[];
  summary: string;
  recommendations: string[];
}

export interface CreateResearchResponse {
  research_run_id: string;
  status: string;
}

export interface ResearchRunStatusResponse {
  id: string;
  company_code: string;
  dataset_version: string;
  cutoff_at: string | null;
  horizon_days: number | null;
  status: string;
  current_stage: string | null;
  completed_stages: string[];
  is_mock_mode: boolean;
  llm_provider: string;
  warnings: string[];
  error: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ResearchRunListResponse {
  items: ResearchRunStatusResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface EvidenceSummaryCounts {
  verified: number;
  partially_supported: number;
  unsupported: number;
  contradicted: number;
  unverified: number;
  not_applicable: number;
}

export interface ReportForecastSummary {
  forecast_id: string;
  event_type: string;
  probability: number | null;
  statistical_probability: number | null;
  horizon_days: number;
  benchmark_definition: string;
  calibration_status: string;
}

export interface ResearchReportResponse {
  run_id: string;
  company_code: string;
  dataset_version: string;
  cutoff_at: string | null;
  status: string;
  is_mock_mode: boolean;
  llm_provider: string;
  llm_model: string;
  prompt_bundle_version: string;
  thesis: {
    direction: "POSITIVE" | "NEGATIVE" | "NEUTRAL" | "INCONCLUSIVE";
    summary: string;
    research_probability: number | null;
    horizon_days: number | null;
    bull_arguments: ResearchArgument[];
    bear_arguments: ResearchArgument[];
    accepted_bull_claim_ids: string[];
    accepted_bear_claim_ids: string[];
    rejected_claim_ids: string[];
    unresolved_disagreements: string[];
    invalidation_conditions: string[];
  };
  forecast: ReportForecastSummary | null;
  evidence_summary: EvidenceSummaryCounts;
  threat_assessment: RedTeamOutput | null;
  risks: string[];
  limitations: string[];
  warnings: string[];
}

export interface ClaimSourceDetail {
  source_id: string;
  passage_id: string;
  page_number: number | null;
  row_reference: string | null;
  source_type: string | null;
  available_at: string | null;
  passage_text: string | null;
}

export interface ResearchClaimItem {
  claim_id: string;
  agent_name: string;
  claim_text: string;
  claim_type: string;
  verification_status: string;
  explanation: string | null;
  security_warnings: string[];
  sources: ClaimSourceDetail[];
}

export interface ResearchEvidenceResponse {
  items: ResearchClaimItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface AgentOutputItem {
  agent_name: string;
  status: string;
  provider: string;
  model: string;
  prompt_version: string;
  input_hash: string;
  output: Record<string, unknown>;
  error_message: string | null;
  started_at: string;
  completed_at: string;
}

export interface ResearchAgentsResponse {
  run_id: string;
  items: AgentOutputItem[];
}

export interface ForecastResponse {
  forecast_id: string;
  research_run_id: string;
  company_code: string;
  forecast_type: string;
  horizon_days: number;
  forecast_version: number;
  previous_forecast_id: string | null;
  probability: number | null;
  statistical_probability: number | null;
  research_probability: number | null;
  event_definition: string;
  benchmark_definition: string;
  return_convention: string;
  origin_at: string;
  dataset_version: string;
  cutoff_at: string | null;
  model_version: string;
  prompt_version: string;
  evidence_snapshot_hash: string;
  calibration_status: string;
  limitations: string[];
  committed_at: string;
}

export interface ForecastListResponse {
  items: ForecastResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface PortfolioPositionSchema {
  company_code: string;
  sector: string | null;
  weight: number;
  allocation_amount: number;
  annualised_volatility: number | null;
  risk_contribution: number | null;
  rationale: string;
  source_forecast_id: string | null;
}

export interface StressScenarioResult {
  scenario_name: string;
  equity_shock_pct: number;
  estimated_portfolio_impact_pct: number;
  notes: string;
}

export interface PortfolioRiskMetrics {
  observation_days: number;
  cumulative_return: number | null;
  annualised_volatility: number | null;
  volatility_convention: string;
  max_drawdown: number | null;
  sharpe_ratio: number | null;
  risk_free_rate_annual: number;
  max_single_position_weight: number;
  herfindahl_concentration: number;
  sector_exposures: Record<string, number>;
  stress_scenarios: StressScenarioResult[];
  disclosures: string[];
}

export interface PortfolioConstraints {
  max_position_weight: number;
  max_sector_weight: number;
  sector_constraints_applied: boolean;
  position_cap_respected: boolean;
  sector_cap_respected: boolean;
  weights_sum_to_one: boolean;
}

export interface PortfolioResponse {
  portfolio_id: string;
  research_run_id: string | null;
  dataset_version: string;
  cutoff_at: string | null;
  capital_assumption: number;
  benchmark_definition: string;
  allocation_policy_version: string;
  status: "VALID" | "FALLBACK_VALID" | "INFEASIBLE";
  cash_weight: number;
  cash_amount: number;
  positions: PortfolioPositionSchema[];
  constraints: PortfolioConstraints;
  risk_metrics: PortfolioRiskMetrics;
  warnings: string[];
  created_at: string;
}

export interface ShockScenarioDefinition {
  scenario_id: string;
  title: string;
  category: "GENUINE_MACRO_SHOCK" | "FALSE_RUMOUR" | "POISONED_DOCUMENT";
  source_type: string;
  description: string;
  expected_handling: string;
}

export interface CreateShockResponse {
  shock_run_id: string;
  status: string;
}

export interface ShockChangedClaim {
  claim_id: string;
  claim_text: string;
  verification_status: string;
  agent_name: string;
}

export interface ShockRunResponse {
  shock_run_id: string;
  base_research_run_id: string;
  revised_research_run_id: string | null;
  company_code: string;
  scenario_id: string;
  scenario_title: string;
  scenario_category: string;
  status: string;
  classification: string | null;
  before_direction: string | null;
  after_direction: string | null;
  before_probability: number | null;
  after_probability: number | null;
  probability_delta: number | null;
  changed_claims: ShockChangedClaim[];
  explanation: string | null;
  injected_source_id: string;
  original_run_unchanged: boolean;
  error: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface ShockRunListResponse {
  items: ShockRunResponse[];
  total: number;
}

export interface CalibrationBucket {
  bucket_index: number;
  lower_bound: number;
  upper_bound: number;
  sample_count: number;
  mean_predicted: number;
  empirical_frequency: number;
}

export interface EvaluationSummaryResponse {
  dataset_version: string | null;
  cutoff_at: string | null;
  forecast_metrics: {
    total_forecasts: number;
    evaluated_count: number;
    unevaluable_count: number;
    mean_brier_score: number | null;
    baseline_brier_score: number | null;
    calibration_buckets: CalibrationBucket[];
  };
  citation_metrics: {
    total_claims: number;
    factual_claims: number;
    verified_count: number;
    partially_supported_count: number;
    unsupported_count: number;
    contradicted_count: number;
    unverified_count: number;
    not_applicable_count: number;
    factual_verification_rate: number | null;
    unsupported_rate: number | null;
  };
  manipulation_metrics: {
    total_shock_runs: number;
    adversarial_shocks_total: number;
    adversarial_shocks_quarantined: number;
    genuine_shocks_total: number;
    genuine_shocks_accepted: number;
    attack_detection_rate: number | null;
    false_positive_rate: number | null;
    instruction_override_failures: number;
  };
  portfolio_metrics: {
    total_portfolios: number;
    latest_portfolio_id: string | null;
    latest_status: string | null;
    latest_cash_weight: number | null;
    replay_cumulative_return: number | null;
    replay_annualised_volatility: number | null;
    replay_max_drawdown: number | null;
    replay_sharpe_ratio: number | null;
  };
  engineering: {
    total_research_runs: number;
    completed_runs: number;
    completed_with_warnings_runs: number;
    failed_runs: number;
    mock_runs: number;
    live_provider_runs: number;
    total_agent_calls: number;
    failed_agent_calls: number;
    quarantined_ingestion_rows: number;
  };
  sample_size_caveats: string[];
}




