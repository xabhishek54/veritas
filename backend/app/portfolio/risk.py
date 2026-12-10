"""Deterministic historical replay risk and stress metrics (docs/09)."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from app.schemas.forecast_portfolio import (
    PortfolioPositionSchema,
    PortfolioRiskMetrics,
    StressScenarioResult,
)


def compute_portfolio_risk_metrics(
    *,
    positions: Sequence[PortfolioPositionSchema],
    cash_weight: float,
    price_series_by_company: dict[str, list[tuple[str, float]]],
    risk_free_rate_annual: float = 0.0,
) -> PortfolioRiskMetrics:
    """Compute historical replay return, volatility, drawdown, Sharpe, and stress tests."""
    disclosures = [
        "Historical volatility and stress scenarios do not predict or guarantee "
        "future risk or returns.",
        f"Sharpe ratio uses disclosed annual risk-free rate = {risk_free_rate_annual:.2%}.",
    ]

    max_pos = max((p.weight for p in positions), default=0.0)
    hhi = round(sum(p.weight ** 2 for p in positions), 6)
    sector_exposures: dict[str, float] = {}
    for p in positions:
        sec_key = p.sector or "Unlabelled"
        sector_exposures[sec_key] = round(sector_exposures.get(sec_key, 0.0) + p.weight, 6)

    invested_weight = sum(p.weight for p in positions)
    stress_scenarios = [
        StressScenarioResult(
            scenario_name="Instantaneous -10% Equity Drawdown",
            equity_shock_pct=-10.0,
            estimated_portfolio_impact_pct=round(-10.0 * invested_weight, 4),
            notes=(
                f"Assumes -10% uniform drop across {invested_weight * 100:.1f}% invested equities "
                f"and 0% change on {cash_weight * 100:.1f}% paper cash."
            ),
        ),
        StressScenarioResult(
            scenario_name="Instantaneous -20% Severe Market Stress",
            equity_shock_pct=-20.0,
            estimated_portfolio_impact_pct=round(-20.0 * invested_weight, 4),
            notes="Scenario sensitivity analysis only — not a forecast or drawdown guarantee.",
        ),
    ]

    if not positions:
        return PortfolioRiskMetrics(
            observation_days=0,
            risk_free_rate_annual=risk_free_rate_annual,
            max_single_position_weight=0.0,
            herfindahl_concentration=0.0,
            sector_exposures={},
            stress_scenarios=stress_scenarios,
            disclosures=disclosures,
        )

    # Align daily returns on common dates across held positions.
    returns_by_code: dict[str, dict[str, float]] = {}
    common_dates: set[str] | None = None
    for pos in positions:
        pts = price_series_by_company.get(pos.company_code, [])
        if len(pts) < 2:
            continue
        code_rets: dict[str, float] = {}
        for idx in range(1, len(pts)):
            dt_str, close_curr = pts[idx]
            _, close_prev = pts[idx - 1]
            if close_prev > 0:
                code_rets[dt_str] = (close_curr / close_prev) - 1.0
        returns_by_code[pos.company_code] = code_rets
        common_dates = set(code_rets) if common_dates is None else (common_dates & set(code_rets))

    ordered_dates = sorted(common_dates) if common_dates else []
    if len(ordered_dates) < 2:
        disclosures.append("Insufficient overlapping daily returns for historical replay metrics.")
        return PortfolioRiskMetrics(
            observation_days=len(ordered_dates),
            risk_free_rate_annual=risk_free_rate_annual,
            max_single_position_weight=round(max_pos, 6),
            herfindahl_concentration=hhi,
            sector_exposures=sector_exposures,
            stress_scenarios=stress_scenarios,
            disclosures=disclosures,
        )

    daily_port_rets = np.array(
        [
            sum(pos.weight * returns_by_code[pos.company_code][dt] for pos in positions)
            for dt in ordered_dates
        ],
        dtype=float,
    )
    equity_curve = np.cumprod(1.0 + daily_port_rets)
    cum_return = round(float(equity_curve[-1] - 1.0), 6)

    peaks = np.maximum.accumulate(np.insert(equity_curve, 0, 1.0))[1:]
    drawdowns = (equity_curve / peaks) - 1.0
    max_drawdown = round(float(np.min(drawdowns)), 6)

    daily_std = float(np.std(daily_port_rets, ddof=1))
    ann_vol = round(daily_std * math.sqrt(252.0), 6)
    sharpe: float | None = None
    if ann_vol > 0:
        ann_ret = float(np.mean(daily_port_rets)) * 252.0
        sharpe = round((ann_ret - risk_free_rate_annual) / ann_vol, 4)
    else:
        disclosures.append("Sharpe ratio omitted because historical volatility is zero.")

    return PortfolioRiskMetrics(
        observation_days=len(ordered_dates),
        cumulative_return=cum_return,
        annualised_volatility=ann_vol,
        max_drawdown=max_drawdown,
        sharpe_ratio=sharpe,
        risk_free_rate_annual=risk_free_rate_annual,
        max_single_position_weight=round(max_pos, 6),
        herfindahl_concentration=hhi,
        sector_exposures=sector_exposures,
        stress_scenarios=stress_scenarios,
        disclosures=disclosures,
    )
