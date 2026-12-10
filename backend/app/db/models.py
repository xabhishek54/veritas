"""SQLAlchemy ORM models for dataset manifests, companies, prices, and quarantine."""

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
