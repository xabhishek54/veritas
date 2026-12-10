"""Canonical internal data contracts from docs/05-data-and-ingestion.md."""

from datetime import date, datetime

from pydantic import BaseModel, Field


class CompanyRecord(BaseModel):
    company_code: str
    sector: str | None = None
    metadata: dict = Field(default_factory=dict)


class PriceRecord(BaseModel):
    company_code: str
    observed_at: datetime
    available_at: datetime | None = None
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float
    volume: float | None = None
    source_record_id: str | None = None


class FinancialFact(BaseModel):
    company_code: str
    metric_name: str
    value: float
    unit: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    published_at: datetime | None = None
    document_id: str
    passage_id: str | None = None


class SourceDocument(BaseModel):
    source_id: str
    company_code: str | None = None
    source_type: str
    title: str | None = None
    published_at: datetime | None = None
    source_date: datetime | None = None
    content_hash: str
    raw_text: str
    metadata: dict = Field(default_factory=dict)


class SourcePassage(BaseModel):
    passage_id: str
    source_id: str
    passage_index: int
    text: str
    page_number: int | None = None
    row_reference: str | None = None
    heading: str | None = None


class NewsRecord(BaseModel):
    item_id: str
    company_code: str | None = None
    published_at: datetime | None = None
    headline: str | None = None
    content: str
    source_type: str
    source_id: str
    metadata: dict = Field(default_factory=dict)


class QuarantineRecord(BaseModel):
    source_file: str
    row_reference: str
    record_type: str
    reason: str
    raw_payload: dict = Field(default_factory=dict)


class IngestionSummary(BaseModel):
    dataset_version: str
    cutoff_at: datetime | None = None
    is_synthetic: bool = False
    companies_imported: int = 0
    prices_imported: int = 0
    quarantined_rows: int = 0
    files: list[dict] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
