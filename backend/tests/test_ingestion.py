"""Tests for dataset reconnaissance, validation, and quarantine rules."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import IngestionQuarantineModel
from app.ingestion.ingest_dataset import ingest_canonical_rows
from app.ingestion.inspect_dataset import inspect_directory
from app.ingestion.validators import validate_price_row


def test_validate_price_row_rejects_invalid_inputs() -> None:
    known = {"A01"}
    valid = {
        "company_code": "A01",
        "observed_at": "2026-06-01T10:00:00Z",
        "open": "100.0",
        "high": "102.0",
        "low": "99.0",
        "close": "101.0",
        "volume": "5000",
    }
    parsed = validate_price_row(valid, known)
    assert parsed.close == 101.0

    with pytest.raises(ValueError, match="Unknown company_code"):
        validate_price_row({**valid, "company_code": "A99"}, known)

    with pytest.raises(ValueError, match="Unsupported timestamp|Invalid isoformat|empty"):
        validate_price_row({**valid, "observed_at": "not-a-date"}, known)

    with pytest.raises(ValueError, match="finite"):
        validate_price_row({**valid, "close": "nan"}, known)

    with pytest.raises(ValueError, match="positive"):
        validate_price_row({**valid, "close": "-10"}, known)

    with pytest.raises(ValueError, match="negative"):
        validate_price_row({**valid, "volume": "-1"}, known)

    with pytest.raises(ValueError, match="OHLC inconsistency"):
        validate_price_row({**valid, "low": "105.0"}, known)


def test_ingest_quarantines_invalid_and_duplicate_rows(test_db_session: Session) -> None:
    cutoff = datetime(2026, 6, 30, 15, 30, tzinfo=UTC)
    companies = [{"company_code": "A01", "sector": "Test"}]
    prices = [
        {
            "company_code": "A01",
            "observed_at": "2026-06-01T10:00:00Z",
            "close": 100.0,
            "volume": 1000,
        },
        # Duplicate timestamp -> quarantined
        {
            "company_code": "A01",
            "observed_at": "2026-06-01T10:00:00Z",
            "close": 101.0,
            "volume": 1100,
        },
        # Negative volume -> quarantined
        {
            "company_code": "A01",
            "observed_at": "2026-06-02T10:00:00Z",
            "close": 102.0,
            "volume": -5,
        },
        # Unknown company -> quarantined
        {
            "company_code": "UNKNOWN",
            "observed_at": "2026-06-02T10:00:00Z",
            "close": 102.0,
            "volume": 500,
        },
    ]

    summary = ingest_canonical_rows(
        test_db_session,
        dataset_version="quarantine-test-v1",
        cutoff_at=cutoff,
        company_rows=companies,
        price_rows=prices,
        is_synthetic=True,
    )

    assert summary.companies_imported == 1
    assert summary.prices_imported == 1
    assert summary.quarantined_rows == 3

    quarantined = (
        test_db_session.execute(select(IngestionQuarantineModel)).scalars().all()
    )
    assert len(quarantined) == 3


def test_inspect_directory_inventories_files(tmp_path: Path) -> None:
    sample_csv = tmp_path / "prices.csv"
    sample_csv.write_text("company_code,date,close\nA01,2026-06-01,100.5\n", encoding="utf-8")

    report = inspect_directory(tmp_path)
    assert report["exists"] is True
    assert report["file_count"] == 1
    file_entry = report["files"][0]
    assert file_entry["relative_path"] == "prices.csv"
    assert len(file_entry["sha256"]) == 64
    assert file_entry["inspection"]["columns"] == ["company_code", "date", "close"]
    assert file_entry["inspection"]["row_count"] == 1


def test_inspect_directory_missing_path(tmp_path: Path) -> None:
    report = inspect_directory(tmp_path / "missing")
    assert report["exists"] is False
    assert report["file_count"] == 0
