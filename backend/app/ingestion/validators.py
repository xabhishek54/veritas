"""Deterministic ingestion validators enforcing docs/05-data-and-ingestion.md."""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime

from app.schemas.dataset import CompanyRecord, PriceRecord


def parse_utc_datetime(raw_value: object) -> datetime:
    """Parse an ISO-8601 date or datetime string into a timezone-aware UTC datetime."""
    if isinstance(raw_value, datetime):
        dt = raw_value
    elif isinstance(raw_value, str):
        text = raw_value.strip()
        if not text:
            raise ValueError("Timestamp is empty")
        if len(text) == 10 and text[4] == "-" and text[7] == "-":
            dt = datetime.fromisoformat(f"{text}T00:00:00+00:00")
        else:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    else:
        raise ValueError(f"Unsupported timestamp value: {raw_value!r}")

    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _parse_optional_finite_float(value: object, field_name: str) -> float | None:
    if value is None or value == "":
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be numeric, got {value!r}") from exc
    if not math.isfinite(parsed):
        raise ValueError(f"{field_name} must be finite, got {value!r}")
    return parsed


def validate_company_row(row: dict) -> CompanyRecord:
    """Validate and normalise a canonical company record."""
    code = str(row.get("company_code", "")).strip()
    if not code:
        raise ValueError("company_code is required")
    sector_raw = row.get("sector")
    sector = str(sector_raw).strip() if sector_raw not in (None, "") else None
    raw_meta = row.get("metadata")
    if isinstance(raw_meta, dict):
        metadata = raw_meta
    elif isinstance(raw_meta, str) and raw_meta.strip():
        try:
            parsed = json.loads(raw_meta)
            metadata = parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            metadata = {}
    else:
        metadata = {}
    return CompanyRecord(company_code=code, sector=sector, metadata=metadata)


def validate_price_row(row: dict, known_companies: set[str]) -> PriceRecord:
    """Validate and normalise a canonical price observation row."""
    code = str(row.get("company_code", "")).strip()
    if not code:
        raise ValueError("company_code is required")
    if code not in known_companies:
        raise ValueError(f"Unknown company_code: {code}")

    observed_at = parse_utc_datetime(row.get("observed_at"))
    raw_available = row.get("available_at")
    available_at = (
        parse_utc_datetime(raw_available) if raw_available not in (None, "") else observed_at
    )

    close = _parse_optional_finite_float(row.get("close"), "close")
    if close is None or close <= 0:
        raise ValueError(f"close must be positive and finite, got {close!r}")

    open_px = _parse_optional_finite_float(row.get("open"), "open")
    high_px = _parse_optional_finite_float(row.get("high"), "high")
    low_px = _parse_optional_finite_float(row.get("low"), "low")
    volume = _parse_optional_finite_float(row.get("volume"), "volume")

    for name, val in (("open", open_px), ("high", high_px), ("low", low_px)):
        if val is not None and val <= 0:
            raise ValueError(f"{name} must be positive when provided, got {val!r}")

    if volume is not None and volume < 0:
        raise ValueError(f"volume cannot be negative, got {volume!r}")

    present_prices = [v for v in (open_px, close) if v is not None]
    if low_px is not None and any(low_px > v for v in present_prices):
        raise ValueError("OHLC inconsistency: low exceeds open or close")
    if high_px is not None and any(high_px < v for v in present_prices):
        raise ValueError("OHLC inconsistency: high is below open or close")
    if low_px is not None and high_px is not None and low_px > high_px:
        raise ValueError("OHLC inconsistency: low exceeds high")

    source_record_id = row.get("source_record_id")
    return PriceRecord(
        company_code=code,
        observed_at=observed_at,
        available_at=available_at,
        open=open_px,
        high=high_px,
        low=low_px,
        close=close,
        volume=volume,
        source_record_id=str(source_record_id) if source_record_id not in (None, "") else None,
    )
