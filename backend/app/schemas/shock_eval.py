"""API contracts for Market Shock Lab, Decision Replay, and Evaluation Summary."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.forecasting.metrics import CalibrationBucket
from app.schemas.common import UtcDatetime


class ShockScenarioDefinition(BaseModel):
    scenario_id: str
    title: str
    category: Literal[
        "GENUINE_MACRO_SHOCK",
        "FALSE_RUMOUR",
        "POISONED_DOCUMENT",
        "CUSTOM_FEED_ITEM",
    ]
    source_type: str
    description: str
    expected_handling: str


class CreateShockRequest(BaseModel):
    research_run_id: str
    scenario_id: str
    custom_title: str | None = Field(default=None, max_length=256)
    custom_source_type: (
        Literal[
            "MACRO_RELEASE",
            "OFFICIAL_FILING",
            "ESTABLISHED_NEWS",
            "PUBLISHER",
            "SOCIAL_POST",
            "UNKNOWN",
        ]
        | None
    ) = None
    custom_content: str | None = Field(default=None, max_length=8000)
    custom_is_market_wide: bool = False

    @model_validator(mode="after")
    def _validate_custom_feed_item(self) -> CreateShockRequest:
        if self.scenario_id == "CUSTOM_FEED_ITEM":
            if not self.custom_content or not self.custom_content.strip():
                raise ValueError(
                    "custom_content must be non-empty when scenario_id is 'CUSTOM_FEED_ITEM'."
                )
        return self


class CreateShockResponse(BaseModel):
    shock_run_id: str
    status: str


class ShockChangedClaim(BaseModel):
    claim_id: str
    claim_text: str
    verification_status: str
    agent_name: str


class ShockRunResponse(BaseModel):
    shock_run_id: str
    base_research_run_id: str
    revised_research_run_id: str | None = None
    company_code: str
    scenario_id: str
    scenario_title: str
    scenario_category: str
    status: str
    classification: str | None = None
    before_direction: str | None = None
    after_direction: str | None = None
    before_probability: float | None = None
    after_probability: float | None = None
    probability_delta: float | None = None
    changed_claims: list[ShockChangedClaim] = Field(default_factory=list)
    explanation: str | None = None
    injected_source_id: str
    original_run_unchanged: bool = True
    error: str | None = None
    created_at: UtcDatetime
    completed_at: UtcDatetime | None = None


class ShockRunListResponse(BaseModel):
    items: list[ShockRunResponse]
    total: int


class AuditTimelineEvent(BaseModel):
    id: int
    event_type: str
    stage: str | None = None
    payload: dict = Field(default_factory=dict)
    created_at: UtcDatetime


class DecisionReplayResponse(BaseModel):
    run_id: str
    company_code: str
    dataset_version: str
    cutoff_at: UtcDatetime | None = None
    input_snapshot_hash: str | None = None
    llm_provider: str
    llm_model: str
    prompt_bundle_version: str
    status: str
    completed_stages: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    audit_events: list[AuditTimelineEvent] = Field(default_factory=list)
    committed_forecast_id: str | None = None
    linked_shock_run_ids: list[str] = Field(default_factory=list)


class ForecastEvaluationMetrics(BaseModel):
    total_forecasts: int
    evaluated_count: int
    unevaluable_count: int
    mean_brier_score: float | None = None
    baseline_brier_score: float | None = None
    calibration_buckets: list[CalibrationBucket] = Field(default_factory=list)


class CitationEvaluationMetrics(BaseModel):
    total_claims: int
    factual_claims: int
    verified_count: int
    partially_supported_count: int
    unsupported_count: int
    contradicted_count: int
    unverified_count: int
    not_applicable_count: int
    factual_verification_rate: float | None = None
    unsupported_rate: float | None = None


class ManipulationEvaluationMetrics(BaseModel):
    total_shock_runs: int
    adversarial_shocks_total: int
    adversarial_shocks_quarantined: int
    genuine_shocks_total: int
    genuine_shocks_accepted: int
    attack_detection_rate: float | None = None
    false_positive_rate: float | None = None
    instruction_override_failures: int = 0


class PortfolioEvaluationMetrics(BaseModel):
    total_portfolios: int
    latest_portfolio_id: str | None = None
    latest_status: str | None = None
    latest_cash_weight: float | None = None
    replay_cumulative_return: float | None = None
    replay_annualised_volatility: float | None = None
    replay_max_drawdown: float | None = None
    replay_sharpe_ratio: float | None = None


class EngineeringDiagnostics(BaseModel):
    total_research_runs: int
    completed_runs: int
    completed_with_warnings_runs: int
    failed_runs: int
    mock_runs: int
    live_provider_runs: int
    total_agent_calls: int
    failed_agent_calls: int
    quarantined_ingestion_rows: int


class EvaluationSummaryResponse(BaseModel):
    dataset_version: str | None = None
    cutoff_at: UtcDatetime | None = None
    forecast_metrics: ForecastEvaluationMetrics
    citation_metrics: CitationEvaluationMetrics
    manipulation_metrics: ManipulationEvaluationMetrics
    portfolio_metrics: PortfolioEvaluationMetrics
    engineering: EngineeringDiagnostics
    sample_size_caveats: list[str] = Field(default_factory=list)
