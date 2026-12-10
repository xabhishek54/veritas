"""API schemas for passages, evidence inspection, and company analytics."""

from typing import Literal

from pydantic import BaseModel, Field

from app.analytics.fundamentals import FundamentalMetrics
from app.analytics.technical import TechnicalMetrics
from app.schemas.common import UtcDatetime


class PassageListItem(BaseModel):
    source_id: str
    passage_id: str
    company_code: str | None = None
    source_type: str
    source_tier: int
    title: str | None = None
    heading: str | None = None
    page_number: int | None = None
    row_reference: str | None = None
    published_at: UtcDatetime | None = None
    available_at: UtcDatetime | None = None
    passage_text: str
    content_hash: str
    integrity_ok: bool
    risk_flags: list[str] = Field(default_factory=list)
    recommended_action: Literal["ACCEPT", "QUARANTINE", "REJECT"] = "ACCEPT"


class PassageListResponse(BaseModel):
    items: list[PassageListItem]
    total: int
    limit: int
    offset: int


class PassageDetailResponse(PassageListItem):
    temporally_eligible: bool


class CompanyAnalyticsResponse(BaseModel):
    company_code: str
    dataset_version: str
    cutoff_at: UtcDatetime | None = None
    is_synthetic: bool = False
    technical: TechnicalMetrics
    fundamentals: FundamentalMetrics
