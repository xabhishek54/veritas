"""SQLAlchemy ORM models for VERITAS persistence."""

from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class DatasetManifestModel(Base):
    """Tracks each ingested dataset drop, cutoff, checksums, and ingestion summary."""

    __tablename__ = "dataset_manifests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_version: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    cutoff_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mappings_version: Mapped[str] = mapped_column(String(32), default="1", nullable=False)
    files_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    ingestion_report_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class CompanyModel(Base):
    """Anonymised company master record."""

    __tablename__ = "companies"

    company_code: Mapped[str] = mapped_column(String(64), primary_key=True)
    sector: Mapped[str | None] = mapped_column(String(128), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    prices: Mapped[list["PriceObservationModel"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )


class PriceObservationModel(Base):
    """Historical price/volume observation with explicit availability timestamp."""

    __tablename__ = "price_observations"
    __table_args__ = (
        UniqueConstraint(
            "company_code",
            "observed_at",
            "dataset_version",
            name="uq_price_company_observed_version",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("companies.company_code", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    open: Mapped[float | None] = mapped_column(Float, nullable=True)
    high: Mapped[float | None] = mapped_column(Float, nullable=True)
    low: Mapped[float | None] = mapped_column(Float, nullable=True)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_record_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)

    company: Mapped[CompanyModel] = relationship(back_populates="prices")


class IngestionQuarantineModel(Base):
    """Records invalid, malformed, or timestamp-ambiguous rows rather than silently dropping."""

    __tablename__ = "ingestion_quarantine"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    source_file: Mapped[str] = mapped_column(String(512), nullable=False)
    row_reference: Mapped[str] = mapped_column(String(128), nullable=False)
    record_type: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class SourceDocumentModel(Base):
    """Ingested filing, transcript, macro release, news article, or social post."""

    __tablename__ = "source_documents"

    source_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    company_code: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("companies.company_code", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    source_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    source_tier: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    available_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    source_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    passages: Mapped[list["SourcePassageModel"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class SourcePassageModel(Base):
    """Chunked passage with stable ID (<source_id>-P0001) and integrity hash."""

    __tablename__ = "source_passages"

    passage_id: Mapped[str] = mapped_column(String(160), primary_key=True)
    source_id: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("source_documents.source_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    passage_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    row_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    heading: Mapped[str | None] = mapped_column(String(256), nullable=True)
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)

    document: Mapped[SourceDocumentModel] = relationship(back_populates="passages")


class FinancialFactModel(Base):
    """Structured numeric financial fact tied to a source document and passage."""

    __tablename__ = "financial_facts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("companies.company_code", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    metric_name: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    available_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    document_id: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("source_documents.source_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    passage_id: Mapped[str | None] = mapped_column(
        String(160),
        ForeignKey("source_passages.passage_id", ondelete="SET NULL"),
        nullable=True,
    )
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)


class NewsItemModel(Base):
    """News or social feed item linked to a stored source document."""

    __tablename__ = "news_items"

    item_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    company_code: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("companies.company_code", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    available_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    headline: Mapped[str | None] = mapped_column(String(512), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    source_id: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("source_documents.source_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)


class ResearchRunModel(Base):
    """Persisted asynchronous multi-agent research run and synthesised thesis."""

    __tablename__ = "research_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    company_code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("companies.company_code", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    cutoff_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    horizon_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    current_stage: Mapped[str | None] = mapped_column(String(64), nullable=True)
    completed_stages_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    input_snapshot_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    llm_model: Mapped[str] = mapped_column(String(128), nullable=False)
    prompt_bundle_version: Mapped[str] = mapped_column(String(32), nullable=False)
    is_mock_mode: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    thesis_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    evidence_summary_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    threat_assessment_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    warnings_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    agent_outputs: Mapped[list["AgentOutputModel"]] = relationship(
        back_populates="research_run", cascade="all, delete-orphan"
    )
    claims: Mapped[list["ResearchClaimModel"]] = relationship(
        back_populates="research_run", cascade="all, delete-orphan"
    )


class AgentOutputModel(Base):
    """Structured output and provenance for an individual agent stage."""

    __tablename__ = "agent_outputs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    research_run_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("research_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    agent_name: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model: Mapped[str] = mapped_column(String(128), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)
    input_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    output_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    research_run: Mapped[ResearchRunModel] = relationship(back_populates="agent_outputs")


class ResearchClaimModel(Base):
    """Persisted claim with deterministic verification result and passage links."""

    __tablename__ = "research_claims"
    __table_args__ = (
        UniqueConstraint("research_run_id", "claim_id", name="uq_research_run_claim_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    research_run_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("research_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    claim_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False)
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[str] = mapped_column(String(32), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_refs_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    security_warnings_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    research_run: Mapped[ResearchRunModel] = relationship(back_populates="claims")


class AuditEventModel(Base):
    """Append-only audit trail for workflow stage transitions and policy actions."""

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    research_run_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("research_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    stage: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class ForecastModel(Base):
    """Immutable forecast commitment; updates create a linked new version."""

    __tablename__ = "forecasts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    research_run_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("research_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    company_code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("companies.company_code", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    forecast_type: Mapped[str] = mapped_column(String(64), nullable=False)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    forecast_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    previous_forecast_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("forecasts.id", ondelete="SET NULL"), nullable=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    statistical_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    research_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    event_definition: Mapped[str] = mapped_column(String(256), nullable=False)
    benchmark_definition: Mapped[str] = mapped_column(String(128), nullable=False)
    return_convention: Mapped[str] = mapped_column(String(64), nullable=False)
    origin_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    cutoff_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)
    evidence_snapshot_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    calibration_status: Mapped[str] = mapped_column(String(64), nullable=False)
    limitations_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    committed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


@event.listens_for(ForecastModel, "before_update")
def _prevent_forecast_mutation(_mapper, _connection, _target) -> None:
    """Enforce forecast immutability (ADR-009): updates must create a new version."""
    raise ValueError("Committed forecasts are immutable; create a new forecast version instead.")


class SealedOutcomeModel(Base):
    """Evaluation-only sealed outcomes table; strictly inaccessible to research/agents."""

    __tablename__ = "sealed_outcomes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_code: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    origin_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    company_return: Mapped[float] = mapped_column(Float, nullable=False)
    benchmark_return: Mapped[float] = mapped_column(Float, nullable=False)
    outcome: Mapped[int] = mapped_column(Integer, nullable=False)
    is_authorized: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_label: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class PortfolioModel(Base):
    """Validated paper-only portfolio snapshot with constraints and risk metrics."""

    __tablename__ = "portfolios"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    research_run_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("research_runs.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    dataset_version: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    cutoff_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    capital_assumption: Mapped[float] = mapped_column(Float, nullable=False)
    benchmark_definition: Mapped[str] = mapped_column(String(128), nullable=False)
    allocation_policy_version: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    cash_weight: Mapped[float] = mapped_column(Float, nullable=False)
    constraints_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    risk_metrics_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    warnings_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    positions: Mapped[list["PortfolioPositionModel"]] = relationship(
        back_populates="portfolio", cascade="all, delete-orphan"
    )


class PortfolioPositionModel(Base):
    """Single company position inside a paper portfolio."""

    __tablename__ = "portfolio_positions"
    __table_args__ = (
        UniqueConstraint("portfolio_id", "company_code", name="uq_portfolio_company"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("portfolios.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    company_code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("companies.company_code", ondelete="CASCADE"),
        nullable=False,
    )
    sector: Mapped[str | None] = mapped_column(String(128), nullable=True)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    allocation_amount: Mapped[float] = mapped_column(Float, nullable=False)
    annualised_volatility: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_contribution: Mapped[float | None] = mapped_column(Float, nullable=True)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    source_forecast_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("forecasts.id", ondelete="SET NULL"),
        nullable=True,
    )

    portfolio: Mapped[PortfolioModel] = relationship(back_populates="positions")


class ShockRunModel(Base):
    """Controlled Market Shock Lab execution linked to a base and revised research run."""

    __tablename__ = "shock_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    base_research_run_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("research_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    revised_research_run_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("research_runs.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    scenario_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    scenario_title: Mapped[str] = mapped_column(String(256), nullable=False)
    scenario_category: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    classification: Mapped[str | None] = mapped_column(String(64), nullable=True)
    before_direction: Mapped[str | None] = mapped_column(String(32), nullable=True)
    after_direction: Mapped[str | None] = mapped_column(String(32), nullable=True)
    before_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    after_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    probability_delta: Mapped[float | None] = mapped_column(Float, nullable=True)
    changed_claims_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    injected_source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
