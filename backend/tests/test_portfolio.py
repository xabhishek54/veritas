"""Tests for paper portfolio allocation, constraint validation, and risk metrics."""

import pytest

from app.core.errors import AppError
from app.portfolio.allocator import (
    PortfolioCandidate,
    build_inverse_volatility_portfolio,
    validate_portfolio_constraints,
)
from app.portfolio.risk import compute_portfolio_risk_metrics
from app.schemas.forecast_portfolio import PortfolioPositionSchema


def test_inverse_volatility_enforces_position_and_sector_caps_with_cash() -> None:
    candidates = [
        PortfolioCandidate("A01", "Industrials", 0.20, "POSITIVE", 0.62, "fc-1", "test"),
        PortfolioCandidate("A02", "Industrials", 0.30, "POSITIVE", 0.58, "fc-2", "test"),
        PortfolioCandidate("A03", "Financials", 0.25, "NEUTRAL", 0.51, "fc-3", "test"),
        # Inconclusive must be excluded
        PortfolioCandidate("A04", "Energy", 0.15, "INCONCLUSIVE", None, "fc-4", "excluded"),
    ]

    result = build_inverse_volatility_portfolio(
        candidates=candidates,
        capital_assumption=1_000_000.0,
        max_position_weight=0.30,
        max_sector_weight=0.40,
    )

    codes = {p.company_code for p in result.positions}
    assert "A04" not in codes
    assert result.constraints.position_cap_respected is True
    assert result.constraints.sector_cap_respected is True
    assert result.constraints.weights_sum_to_one is True

    industrials_weight = sum(p.weight for p in result.positions if p.sector == "Industrials")
    assert industrials_weight <= 0.40 + 1e-6
    total_wt = sum(p.weight for p in result.positions) + result.cash_weight
    assert total_wt == pytest.approx(1.0, abs=1e-6)


def test_constraint_validator_rejects_violations() -> None:
    with pytest.raises(AppError, match="Duplicate"):
        validate_portfolio_constraints(
            positions=[
                PortfolioPositionSchema(
                    company_code="A01", weight=0.2, allocation_amount=200.0, rationale="x"
                ),
                PortfolioPositionSchema(
                    company_code="A01", weight=0.2, allocation_amount=200.0, rationale="x"
                ),
            ],
            cash_weight=0.6,
            capital_assumption=1000.0,
            max_position_weight=0.25,
            max_sector_weight=0.40,
        )

    with pytest.raises(AppError, match="Ineligible"):
        validate_portfolio_constraints(
            positions=[
                PortfolioPositionSchema(
                    company_code="BAD", weight=0.2, allocation_amount=200.0, rationale="x"
                ),
            ],
            cash_weight=0.8,
            capital_assumption=1000.0,
            max_position_weight=0.25,
            max_sector_weight=0.40,
            ineligible_companies={"BAD"},
        )


def test_portfolio_risk_metrics_and_stress_scenarios() -> None:
    positions = [
        PortfolioPositionSchema(
            company_code="A01",
            sector="Industrials",
            weight=0.25,
            allocation_amount=250_000.0,
            annualised_volatility=0.20,
            rationale="test",
        )
    ]
    prices = {
        "A01": [
            ("2026-06-01", 100.0),
            ("2026-06-02", 102.0),
            ("2026-06-03", 99.0),
            ("2026-06-04", 103.0),
        ]
    }
    risk = compute_portfolio_risk_metrics(
        positions=positions,
        cash_weight=0.75,
        price_series_by_company=prices,
        risk_free_rate_annual=0.04,
    )
    assert risk.observation_days == 3
    assert risk.max_drawdown is not None and risk.max_drawdown < 0
    assert risk.annualised_volatility is not None and risk.annualised_volatility > 0
    assert risk.stress_scenarios[0].estimated_portfolio_impact_pct == pytest.approx(-2.5, abs=1e-6)
