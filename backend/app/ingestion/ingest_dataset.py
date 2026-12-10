"""Dataset ingestion orchestration and clearly-labelled synthetic vertical-slice loader."""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db.models import (
    CompanyModel,
    DatasetManifestModel,
    IngestionQuarantineModel,
    PriceObservationModel,
)
from app.db.session import get_session_factory
from app.ingestion.inspect_dataset import compute_sha256
from app.ingestion.validators import validate_company_row, validate_price_row
from app.schemas.dataset import IngestionSummary


def ingest_canonical_rows(
    db: Session,
    *,
    dataset_version: str,
    cutoff_at: datetime | None,
    company_rows: list[dict],
    price_rows: list[dict],
    is_synthetic: bool = False,
    files_manifest: list[dict] | None = None,
    source_label: str = "canonical_input",
) -> IngestionSummary:
    """Validate and persist canonical companies and prices, quarantining invalid rows."""
    # Replace prior records for the same dataset_version cleanly to stay idempotent per drop.
    db.execute(
        delete(PriceObservationModel).where(
            PriceObservationModel.dataset_version == dataset_version
        )
    )
    db.execute(delete(CompanyModel).where(CompanyModel.dataset_version == dataset_version))
    db.execute(
        delete(IngestionQuarantineModel).where(
            IngestionQuarantineModel.dataset_version == dataset_version
        )
    )
    db.execute(
        delete(DatasetManifestModel).where(
            DatasetManifestModel.dataset_version == dataset_version
        )
    )

    known_companies: set[str] = set()
    quarantined_count = 0
    errors: list[str] = []

    for idx, raw in enumerate(company_rows, start=1):
        try:
            company = validate_company_row(raw)
        except Exception as exc:
            quarantined_count += 1
            db.add(
                IngestionQuarantineModel(
                    dataset_version=dataset_version,
                    source_file=source_label,
                    row_reference=f"company_row_{idx}",
                    record_type="company",
                    reason=str(exc),
                    raw_payload=dict(raw),
                )
            )
            continue

        if company.company_code in known_companies:
            quarantined_count += 1
            db.add(
                IngestionQuarantineModel(
                    dataset_version=dataset_version,
                    source_file=source_label,
                    row_reference=f"company_row_{idx}",
                    record_type="company",
                    reason=f"Duplicate company_code: {company.company_code}",
                    raw_payload=dict(raw),
                )
            )
            continue

        known_companies.add(company.company_code)
        db.add(
            CompanyModel(
                company_code=company.company_code,
                sector=company.sector,
                metadata_json=company.metadata,
                dataset_version=dataset_version,
            )
        )

    db.flush()

    seen_price_keys: set[tuple[str, datetime]] = set()
    prices_imported = 0

    for idx, raw in enumerate(price_rows, start=1):
        try:
            price = validate_price_row(raw, known_companies)
        except Exception as exc:
            quarantined_count += 1
            db.add(
                IngestionQuarantineModel(
                    dataset_version=dataset_version,
                    source_file=source_label,
                    row_reference=f"price_row_{idx}",
                    record_type="price",
                    reason=str(exc),
                    raw_payload={k: str(v) for k, v in raw.items()},
                )
            )
            continue

        dedup_key = (price.company_code, price.observed_at)
        if dedup_key in seen_price_keys:
            quarantined_count += 1
            db.add(
                IngestionQuarantineModel(
                    dataset_version=dataset_version,
                    source_file=source_label,
                    row_reference=f"price_row_{idx}",
                    record_type="price",
                    reason="Duplicate (company_code, observed_at) observation; kept first row.",
                    raw_payload={k: str(v) for k, v in raw.items()},
                )
            )
            continue

        seen_price_keys.add(dedup_key)
        db.add(
            PriceObservationModel(
                company_code=price.company_code,
                observed_at=price.observed_at,
                available_at=price.available_at or price.observed_at,
                open=price.open,
                high=price.high,
                low=price.low,
                close=price.close,
                volume=price.volume,
                source_record_id=price.source_record_id,
                dataset_version=dataset_version,
            )
        )
        prices_imported += 1

    summary = IngestionSummary(
        dataset_version=dataset_version,
        cutoff_at=cutoff_at,
        is_synthetic=is_synthetic,
        companies_imported=len(known_companies),
        prices_imported=prices_imported,
        quarantined_rows=quarantined_count,
        files=files_manifest or [],
        errors=errors,
    )

    db.add(
        DatasetManifestModel(
            dataset_version=dataset_version,
            cutoff_at=cutoff_at,
            is_synthetic=is_synthetic,
            mappings_version="1",
            files_json=summary.files,
            ingestion_report_json=summary.model_dump(mode="json"),
        )
    )
    db.commit()
    return summary


def build_synthetic_demo_rows() -> tuple[datetime, list[dict], list[dict]]:
    """Generate clearly-labelled synthetic fixture rows for Day 1 vertical-slice verification."""
    cutoff_at = datetime(2026, 6, 30, 15, 30, tzinfo=UTC)
    companies = [
        {
            "company_code": "SYNTH_A01",
            "sector": "Synthetic Industrials",
            "metadata": {"source": "synthetic_vertical_slice_fixture"},
        },
        {
            "company_code": "SYNTH_A02",
            "sector": "Synthetic Financials",
            "metadata": {"source": "synthetic_vertical_slice_fixture"},
        },
    ]

    price_rows: list[dict] = []
    # May 17 .. June 30 = 45 days (pre-cutoff), July 1 .. July 3 = 3 days (post-cutoff).
    start_day = datetime(2026, 5, 17, 10, 0, tzinfo=UTC)
    for offset in range(48):
        obs_dt = start_day + timedelta(days=offset)
        for idx, base_px in enumerate((100.0, 240.0)):
            code = companies[idx]["company_code"]
            close = round(base_px + offset * (0.45 if idx == 0 else -0.25) + (offset % 5) * 0.6, 2)
            price_rows.append(
                {
                    "company_code": code,
                    "observed_at": obs_dt.isoformat(),
                    "available_at": obs_dt.isoformat(),
                    "open": round(close - 0.5, 2),
                    "high": round(close + 1.1, 2),
                    "low": round(close - 1.2, 2),
                    "close": close,
                    "volume": float(10000 + offset * 150 + idx * 500),
                    "source_record_id": f"SYNTH-PX-{code}-{offset:03d}",
                }
            )

    return cutoff_at, companies, price_rows


def ingest_canonical_csv_dir(
    db: Session,
    *,
    dataset_dir: Path,
    dataset_version: str,
    cutoff_at: datetime | None,
) -> IngestionSummary:
    """Ingest canonical companies.csv and prices.csv if supplied in dataset_dir."""
    companies_csv = dataset_dir / "companies.csv"
    prices_csv = dataset_dir / "prices.csv"
    if not companies_csv.exists() or not prices_csv.exists():
        raise FileNotFoundError(
            "Expected canonical companies.csv and prices.csv in dataset_dir. "
            "Run app.ingestion.inspect_dataset first to inspect organiser files."
        )

    with companies_csv.open("r", encoding="utf-8", newline="") as f:
        company_rows = list(csv.DictReader(f))
    with prices_csv.open("r", encoding="utf-8", newline="") as f:
        price_rows = list(csv.DictReader(f))

    files_manifest = [
        {
            "path": companies_csv.name,
            "sha256": compute_sha256(companies_csv),
            "adapter": "canonical_companies_csv",
            "record_count": len(company_rows),
        },
        {
            "path": prices_csv.name,
            "sha256": compute_sha256(prices_csv),
            "adapter": "canonical_prices_csv",
            "record_count": len(price_rows),
        },
    ]

    return ingest_canonical_rows(
        db,
        dataset_version=dataset_version,
        cutoff_at=cutoff_at,
        company_rows=company_rows,
        price_rows=price_rows,
        is_synthetic=False,
        files_manifest=files_manifest,
        source_label=str(dataset_dir),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VERITAS dataset ingestion CLI.")
    parser.add_argument(
        "--synthetic-demo",
        action="store_true",
        help="Load explicitly-labelled synthetic fixture data for Day 1 vertical slice.",
    )
    parser.add_argument("--dataset-dir", type=str, default=None, help="Canonical CSV directory.")
    parser.add_argument(
        "--dataset-version",
        type=str,
        default="synthetic-demo-v1",
        help="Dataset version label.",
    )
    args = parser.parse_args(argv)

    session_factory = get_session_factory()
    with session_factory() as db:
        if args.synthetic_demo:
            cutoff_at, company_rows, price_rows = build_synthetic_demo_rows()
            summary = ingest_canonical_rows(
                db,
                dataset_version=args.dataset_version,
                cutoff_at=cutoff_at,
                company_rows=company_rows,
                price_rows=price_rows,
                is_synthetic=True,
                files_manifest=[
                    {
                        "path": "synthetic_vertical_slice_fixture",
                        "sha256": "synthetic",
                        "adapter": "synthetic_demo_builder",
                        "record_count": len(price_rows),
                    }
                ],
                source_label="synthetic_vertical_slice_fixture",
            )
            print(summary.model_dump_json(indent=2))
            return 0

        if args.dataset_dir:
            summary = ingest_canonical_csv_dir(
                db,
                dataset_dir=Path(args.dataset_dir),
                dataset_version=args.dataset_version,
                cutoff_at=None,
            )
            print(summary.model_dump_json(indent=2))
            return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
