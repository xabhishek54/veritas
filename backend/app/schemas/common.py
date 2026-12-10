"""Shared API schemas."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator


def _ensure_utc(value: object) -> object:
    if isinstance(value, datetime):
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
    return value


UtcDatetime = Annotated[datetime, BeforeValidator(_ensure_utc)]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unavailable"]


class DatasetFileManifest(BaseModel):
    path: str
    sha256: str
    adapter: str
    record_count: int


class DatasetStatusResponse(BaseModel):
    has_dataset: bool
    dataset_version: str | None = None
    cutoff_at: UtcDatetime | None = None
    is_synthetic: bool = False
    company_count: int = 0
    price_observation_count: int = 0
    quarantined_count: int = 0
    llm_provider: str
    warnings: list[str] = []
