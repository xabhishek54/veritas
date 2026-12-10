"""API and domain schemas for forecasts, calibration, and paper portfolios."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import UtcDatetime


class ForecastResponse(BaseModel):
    forecast_id: str
    research_run_id: str
    company_code: str
    forecast_type: str
    horizon_days: int
    forecast_version: int
    previous_forecast_id: str | None = None
    probability: float | None = Field(default=None, ge=0.0, le=1.0)
    statistical_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    research_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    event_definition: str
    benchmark_definition: str
    return_convention: str
    origin_at: UtcDatetime
    dataset_version: str
    cutoff_at: UtcDatetime | None = None
    model_version: str
    prompt_version: str
    evidence_snapshot_hash: str
    calibration_status: str
    limitations: list[str] = Field(default_factory=list)
    committed_at: UtcDatetime


class ForecastListResponse(BaseModel):
    items: list[ForecastResponse]
    total: int
    limit: int
    offset: int


class ForecastRevisionRequest(BaseModel):
    probability: float = Field(ge=0.0, le=1.0)
    reason: str = Field(min_length=3, max_length=500)


class ForecastEvaluationResponse(BaseModel):
    forecast_id: str
    company_code: str
    horizon_days: int
    predicted_probability: float | None = None
    actual_outcome: int | None = None
    company_return: float | None = None
    benchmark_return: float | None = None
    brier_score: float | None = None
    evaluation_status: Literal["EVALUATED", "OUTCOMES_NOT_RELEASED", "INCONCLUSIVE_FORECAST"]


class PortfolioPositionSchema(BaseModel):
    company_code: str
    sector: str | None = None
    weight: float = Field(ge=0.0, le=1.0)
    allocation_amount: float = Field(ge=0.0)
    annualised_volatility: float | None = None
    risk_contribution: float | None = None
    rationale: str
    source_forecast_id: str | None = None


class StressScenarioResult(BaseModel):
    scenario_name: str
    equity_shock_pct: float
    estimated_portfolio_impact_pct: float
    notes: str


class PortfolioRiskMetrics(BaseModel):
    observation_days: int
    cumulative_return: float | None = None
    annualised_volatility: float | None = None
    volatility_convention: str = "sample_std_daily_returns_x_sqrt_252"
    max_drawdown: float | None = None
    sharpe_ratio: float | None = None
    risk_free_rate_annual: float = 0.0
    max_single_position_weight: float = 0.0
    herfindahl_concentration: float = 0.0
    sector_exposures: dict[str, float] = Field(default_factory=dict)
    stress_scenarios: list[StressScenarioResult] = Field(default_factory=list)
    disclosures: list[str] = Field(default_factory=list)


class PortfolioConstraints(BaseModel):
    max_position_weight: float
    max_sector_weight: float
    sector_constraints_applied: bool
    position_cap_respected: bool
    sector_cap_respected: bool
    weights_sum_to_one: bool


class PortfolioResponse(BaseModel):
    portfolio_id: str
    research_run_id: str | None = None
    dataset_version: str
    cutoff_at: UtcDatetime | None = None
    capital_assumption: float
    benchmark_definition: str
    allocation_policy_version: str
    status: Literal["VALID", "FALLBACK_VALID", "INFEASIBLE"]
    cash_weight: float
    cash_amount: float
    positions: list[PortfolioPositionSchema] = Field(default_factory=list)
    constraints: PortfolioConstraints
    risk_metrics: PortfolioRiskMetrics
    warnings: list[str] = Field(default_factory=list)
    created_at: UtcDatetime
