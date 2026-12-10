"""Company discovery and historical price API contracts."""

from pydantic import BaseModel, Field

from app.schemas.common import UtcDatetime


class CompanySummary(BaseModel):
    company_code: str
    sector: str | None = None
    price_count: int = 0
    latest_observed_at: UtcDatetime | None = None


class CompanyListResponse(BaseModel):
    items: list[CompanySummary]
    total: int
    limit: int
    offset: int


class DataCoverage(BaseModel):
    price_observations: int
    earliest_price_at: UtcDatetime | None = None
    latest_price_at: UtcDatetime | None = None
    excluded_post_cutoff_prices: int = 0
    documents_count: int = 0
    financial_facts_count: int = 0
    news_items_count: int = 0


class CompanyDetailResponse(BaseModel):
    company_code: str
    sector: str | None = None
    metadata: dict = Field(default_factory=dict)
    dataset_version: str
    is_synthetic: bool = False
    cutoff_at: UtcDatetime | None = None
    coverage: DataCoverage


class PriceSeriesPoint(BaseModel):
    observed_at: UtcDatetime
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float
    volume: float | None = None


class PriceSeriesResponse(BaseModel):
    company_code: str
    dataset_version: str
    cutoff_at: UtcDatetime | None = None
    interval: str = "1d"
    is_synthetic: bool = False
    points: list[PriceSeriesPoint] = Field(default_factory=list)
