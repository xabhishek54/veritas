"""Research workflow, structured agent outputs, and API contracts (docs/07 & docs/10)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.evidence.verifier import EvidenceReference
from app.schemas.common import UtcDatetime


class Argument(BaseModel):
    text: str
    claim_ids: list[str] = Field(default_factory=list)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)
    claim_type: Literal["FACT", "INTERPRETATION", "INFERENCE", "ASSUMPTION", "RISK"] = "FACT"
    is_inference: bool = False


class AnalystOutput(BaseModel):
    agent_name: str
    summary: str
    positive_points: list[Argument] = Field(default_factory=list)
    negative_points: list[Argument] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class RedTeamSourceFlag(BaseModel):
    source_id: str
    passage_id: str | None = None
    risk_flags: list[str] = Field(default_factory=list)
    suspicious_instruction_detected: bool = False
    corroboration_status: Literal["CORROBORATED", "UNCORROBORATED", "PRIMARY_SOURCE"] = (
        "UNCORROBORATED"
    )
    recommended_action: Literal["ACCEPT", "QUARANTINE", "REJECT"] = "ACCEPT"
    explanation: str


class RedTeamOutput(BaseModel):
    overall_threat_level: Literal["LOW", "ELEVATED", "HIGH"] = "LOW"
    quarantined_source_ids: list[str] = Field(default_factory=list)
    rejected_source_ids: list[str] = Field(default_factory=list)
    source_flags: list[RedTeamSourceFlag] = Field(default_factory=list)
    summary: str
    recommendations: list[str] = Field(default_factory=list)


class DebateOutput(BaseModel):
    position: Literal["BULLISH", "BEARISH"]
    arguments: list[Argument] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    invalidation_conditions: list[str] = Field(default_factory=list)


class JudgeOutput(BaseModel):
    thesis: str
    direction: Literal["POSITIVE", "NEGATIVE", "NEUTRAL", "INCONCLUSIVE"]
    accepted_bull_claim_ids: list[str] = Field(default_factory=list)
    accepted_bear_claim_ids: list[str] = Field(default_factory=list)
    rejected_claim_ids: list[str] = Field(default_factory=list)
    unresolved_disagreements: list[str] = Field(default_factory=list)
    key_risks: list[str] = Field(default_factory=list)
    invalidation_conditions: list[str] = Field(default_factory=list)
    research_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    limitations: list[str] = Field(default_factory=list)


class CreateResearchRequest(BaseModel):
    company_code: str
    cutoff_at: UtcDatetime | None = None
    horizon_days: int | None = Field(default=None, ge=1, le=365)
    idempotency_key: str | None = Field(default=None, max_length=128)


class CreateResearchResponse(BaseModel):
    research_run_id: str
    status: str


class ResearchRunStatusResponse(BaseModel):
    id: str
    company_code: str
    dataset_version: str
    cutoff_at: UtcDatetime | None = None
    horizon_days: int | None = None
    status: str
    current_stage: str | None = None
    completed_stages: list[str] = Field(default_factory=list)
    is_mock_mode: bool = True
    llm_provider: str
    warnings: list[str] = Field(default_factory=list)
    error: str | None = None
    started_at: UtcDatetime | None = None
    completed_at: UtcDatetime | None = None
    created_at: UtcDatetime


class ResearchRunListResponse(BaseModel):
    items: list[ResearchRunStatusResponse]
    total: int
    limit: int
    offset: int


class EvidenceSummaryCounts(BaseModel):
    verified: int = 0
    partially_supported: int = 0
    unsupported: int = 0
    contradicted: int = 0
    unverified: int = 0
    not_applicable: int = 0


class ReportThesisSection(BaseModel):
    direction: Literal["POSITIVE", "NEGATIVE", "NEUTRAL", "INCONCLUSIVE"]
    summary: str
    research_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    horizon_days: int | None = None
    bull_arguments: list[Argument] = Field(default_factory=list)
    bear_arguments: list[Argument] = Field(default_factory=list)
    accepted_bull_claim_ids: list[str] = Field(default_factory=list)
    accepted_bear_claim_ids: list[str] = Field(default_factory=list)
    rejected_claim_ids: list[str] = Field(default_factory=list)
    unresolved_disagreements: list[str] = Field(default_factory=list)
    invalidation_conditions: list[str] = Field(default_factory=list)


class ReportForecastSummary(BaseModel):
    forecast_id: str
    event_type: str
    probability: float | None = Field(default=None, ge=0.0, le=1.0)
    statistical_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    horizon_days: int
    benchmark_definition: str
    calibration_status: str


class ResearchReportResponse(BaseModel):
    run_id: str
    company_code: str
    dataset_version: str
    cutoff_at: UtcDatetime | None = None
    status: str
    is_mock_mode: bool = True
    llm_provider: str
    llm_model: str
    prompt_bundle_version: str
    thesis: ReportThesisSection
    forecast: ReportForecastSummary | None = None
    evidence_summary: EvidenceSummaryCounts
    threat_assessment: RedTeamOutput | None = None
    risks: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ClaimSourceDetail(BaseModel):
    source_id: str
    passage_id: str
    page_number: int | None = None
    row_reference: str | None = None
    source_type: str | None = None
    available_at: UtcDatetime | None = None
    passage_text: str | None = None


class ResearchClaimItem(BaseModel):
    claim_id: str
    agent_name: str
    claim_text: str
    claim_type: str
    verification_status: str
    explanation: str | None = None
    security_warnings: list[str] = Field(default_factory=list)
    sources: list[ClaimSourceDetail] = Field(default_factory=list)


class ResearchEvidenceResponse(BaseModel):
    items: list[ResearchClaimItem]
    total: int
    limit: int
    offset: int


class AgentOutputItem(BaseModel):
    agent_name: str
    status: str
    provider: str
    model: str
    prompt_version: str
    input_hash: str
    output: dict
    error_message: str | None = None
    started_at: UtcDatetime
    completed_at: UtcDatetime


class ResearchAgentsResponse(BaseModel):
    run_id: str
    items: list[AgentOutputItem]
