"""Batch universe runner and export CLI for forecasts and paper portfolio outputs.

Produces clearly labelled `forecast_outputs.{json,csv}`,
`paper_portfolio_output.{json,csv}`, and `evaluation_summary.json` matching
PromptWaves submission requirements without modifying sealed outcomes.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import sys
from pathlib import Path

from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import (
    CompanyModel,
    ForecastModel,
    PortfolioModel,
    ResearchRunModel,
    ShockRunModel,
)
from app.db.session import get_session_factory
from app.schemas.research import CreateResearchRequest
from app.schemas.shock_eval import CreateShockRequest
from app.services import (
    evaluation_service,
    forecast_service,
    portfolio_service,
    research_service,
    shock_service,
)
from app.services.context_policy import get_active_manifest

DEFAULT_EXPORT_DIR = Path(__file__).resolve().parents[3] / "outputs"


async def run_universe_pipeline() -> dict:
    """Ensure every company in the active dataset has a completed run, forecast, and portfolio."""
    settings = get_settings()
    session_factory = get_session_factory()

    with session_factory() as db:
        manifest = get_active_manifest(db, settings)
        if manifest is None:
            raise RuntimeError("No dataset ingested yet. Run app.ingestion.ingest_dataset first.")
        dataset_version = manifest.dataset_version
        company_codes = list(
            db.execute(
                select(CompanyModel.company_code)
                .where(CompanyModel.dataset_version == dataset_version)
                .order_by(CompanyModel.company_code.asc())
            )
            .scalars()
            .all()
        )
        existing_done = set(
            db.execute(
                select(ResearchRunModel.company_code).where(
                    ResearchRunModel.dataset_version == dataset_version,
                    ResearchRunModel.status.in_(["COMPLETED", "COMPLETED_WITH_WARNINGS"]),
                )
            )
            .scalars()
            .all()
        )

    newly_executed = 0
    for code in company_codes:
        if code in existing_done:
            continue
        with session_factory() as db:
            resp, is_new = research_service.create_research_run(
                db,
                settings,
                CreateResearchRequest(
                    company_code=code,
                    horizon_days=settings.default_horizon_days,
                    idempotency_key=f"batch:{dataset_version}:{code}:{settings.default_horizon_days}",
                ),
            )
        if is_new or resp.status in {"QUEUED", "FAILED"}:
            await research_service.execute_research_run(
                run_id=resp.research_run_id,
                session_factory=session_factory,
                settings=settings,
            )
            newly_executed += 1

    # Ensure Market Shock Lab scenarios have been run against the lead company for diagnostics.
    shocks_executed = 0
    with session_factory() as db:
        lead_run = (
            db.execute(
                select(ResearchRunModel)
                .where(
                    ResearchRunModel.dataset_version == dataset_version,
                    ResearchRunModel.status.in_(["COMPLETED", "COMPLETED_WITH_WARNINGS"]),
                )
                .order_by(ResearchRunModel.company_code.asc(), ResearchRunModel.created_at.desc())
            )
            .scalars()
            .first()
        )
        existing_scenarios = set(
            db.execute(
                select(ShockRunModel.scenario_id).where(
                    ShockRunModel.status == "COMPLETED",
                )
            )
            .scalars()
            .all()
        )

    if lead_run is not None:
        for scenario_id in ("GENUINE_MACRO_SHOCK_01", "FALSE_RUMOUR_01", "POISONED_DOCUMENT_01"):
            if scenario_id in existing_scenarios:
                continue
            with session_factory() as db:
                shock_resp = shock_service.create_shock_run(
                    db,
                    settings,
                    CreateShockRequest(
                        research_run_id=lead_run.id,
                        scenario_id=scenario_id,
                    ),
                )
            await shock_service.execute_shock_run(
                shock_run_id=shock_resp.shock_run_id,
                session_factory=session_factory,
                settings=settings,
            )
            shocks_executed += 1

    with session_factory() as db:
        portfolio = portfolio_service.construct_paper_portfolio(db, settings)

    return {
        "dataset_version": dataset_version,
        "companies_total": len(company_codes),
        "newly_executed_runs": newly_executed,
        "shocks_executed": shocks_executed,
        "portfolio_id": portfolio.portfolio_id,
        "portfolio_positions": len(portfolio.positions),
    }


def export_outputs(output_dir: Path = DEFAULT_EXPORT_DIR) -> dict:
    """Write forecast and paper-portfolio JSON/CSV artifacts and evaluation summary."""
    settings = get_settings()
    session_factory = get_session_factory()
    output_dir.mkdir(parents=True, exist_ok=True)

    with session_factory() as db:
        manifest = get_active_manifest(db, settings)
        if manifest is None:
            raise RuntimeError("No active dataset manifest found.")

        dataset_version = manifest.dataset_version
        is_synthetic = manifest.is_synthetic
        cutoff_at = manifest.cutoff_at.isoformat() if manifest.cutoff_at else None

        forecasts = (
            db.execute(
                select(ForecastModel)
                .where(ForecastModel.dataset_version == dataset_version)
                .order_by(ForecastModel.company_code.asc(), ForecastModel.forecast_version.desc())
            )
            .scalars()
            .all()
        )
        # Keep latest forecast version per (company_code, research_run_id) -> primary baseline run.
        latest_fc_by_company: dict[str, ForecastModel] = {}
        for fc in forecasts:
            if fc.company_code not in latest_fc_by_company:
                latest_fc_by_company[fc.company_code] = fc
        forecast_items = [
            forecast_service._to_forecast_response(fc).model_dump(mode="json")
            for fc in latest_fc_by_company.values()
        ]

        latest_port = (
            db.execute(
                select(PortfolioModel)
                .where(PortfolioModel.dataset_version == dataset_version)
                .order_by(PortfolioModel.created_at.desc())
            )
            .scalars()
            .first()
        )
        if latest_port is None:
            port_resp = portfolio_service.construct_paper_portfolio(db, settings)
        else:
            port_resp = portfolio_service._to_portfolio_response(latest_port)
        portfolio_data = port_resp.model_dump(mode="json")

        eval_summary = evaluation_service.get_evaluation_summary(db, settings).model_dump(
            mode="json"
        )

    forecast_payload = {
        "disclaimer": (
            "Educational research paper outputs only; no live trading or investment advice."
        ),
        "dataset_version": dataset_version,
        "is_synthetic": is_synthetic,
        "cutoff_at": cutoff_at,
        "count": len(forecast_items),
        "forecasts": forecast_items,
    }
    (output_dir / "forecast_outputs.json").write_text(
        json.dumps(forecast_payload, indent=2) + "\n", encoding="utf-8"
    )

    fc_csv_path = output_dir / "forecast_outputs.csv"
    fc_fields = [
        "forecast_id",
        "company_code",
        "forecast_type",
        "horizon_days",
        "forecast_version",
        "probability",
        "statistical_probability",
        "research_probability",
        "benchmark_definition",
        "return_convention",
        "calibration_status",
        "dataset_version",
        "is_synthetic",
        "cutoff_at",
    ]
    with fc_csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fc_fields)
        writer.writeheader()
        for item in forecast_items:
            writer.writerow(
                {
                    "forecast_id": item["forecast_id"],
                    "company_code": item["company_code"],
                    "forecast_type": item["forecast_type"],
                    "horizon_days": item["horizon_days"],
                    "forecast_version": item["forecast_version"],
                    "probability": item["probability"],
                    "statistical_probability": item["statistical_probability"],
                    "research_probability": item["research_probability"],
                    "benchmark_definition": item["benchmark_definition"],
                    "return_convention": item["return_convention"],
                    "calibration_status": item["calibration_status"],
                    "dataset_version": dataset_version,
                    "is_synthetic": is_synthetic,
                    "cutoff_at": item["cutoff_at"],
                }
            )

    portfolio_payload = {
        "disclaimer": "Paper-only portfolio output; educational research prototype.",
        "paper_only": True,
        "is_synthetic": is_synthetic,
        **portfolio_data,
    }
    (output_dir / "paper_portfolio_output.json").write_text(
        json.dumps(portfolio_payload, indent=2) + "\n", encoding="utf-8"
    )

    port_csv_path = output_dir / "paper_portfolio_output.csv"
    with port_csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "company_code",
                "sector",
                "weight",
                "allocation_amount",
                "annualised_volatility",
                "risk_contribution",
                "source_forecast_id",
                "rationale",
            ],
        )
        writer.writeheader()
        for pos in portfolio_data["positions"]:
            writer.writerow(pos)
        writer.writerow(
            {
                "company_code": "CASH_RESERVE",
                "sector": "Cash",
                "weight": portfolio_data["cash_weight"],
                "allocation_amount": portfolio_data["cash_amount"],
                "annualised_volatility": 0.0,
                "risk_contribution": 0.0,
                "source_forecast_id": "",
                "rationale": "Explicit cash reserve enforcing caps and feasibility.",
            }
        )

    (output_dir / "evaluation_summary.json").write_text(
        json.dumps({"is_synthetic": is_synthetic, **eval_summary}, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "output_dir": str(output_dir),
        "forecasts_exported": len(forecast_items),
        "portfolio_positions": len(portfolio_data["positions"]),
        "cash_weight": portfolio_data["cash_weight"],
        "mean_brier_score": eval_summary["forecast_metrics"]["mean_brier_score"],
        "baseline_brier_score": eval_summary["forecast_metrics"]["baseline_brier_score"],
        "evaluated_count": eval_summary["forecast_metrics"]["evaluated_count"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run VERITAS universe and export outputs.")
    parser.add_argument(
        "--run-universe",
        action="store_true",
        help="Execute research, forecasts, shocks, and paper portfolio for all active companies.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_EXPORT_DIR,
        help="Directory for exported JSON/CSV output artifacts.",
    )
    args = parser.parse_args(argv)

    result: dict = {}
    if args.run_universe:
        result["universe_run"] = asyncio.run(run_universe_pipeline())
    result["export"] = export_outputs(args.output_dir.resolve())
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
