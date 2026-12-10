"""Deterministic paper portfolio construction and independent constraint validation (docs/09)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.core.errors import AppError
from app.schemas.forecast_portfolio import PortfolioConstraints, PortfolioPositionSchema


@dataclass(frozen=True)
class PortfolioCandidate:
    company_code: str
    sector: str | None
    annualised_volatility: float | None
    research_direction: str
    probability: float | None
    source_forecast_id: str | None
    rationale: str


@dataclass(frozen=True)
class AllocationResult:
    status: str
    positions: list[PortfolioPositionSchema]
    cash_weight: float
    cash_amount: float
    constraints: PortfolioConstraints
    warnings: list[str]


ALLOCATION_POLICY_VERSION = "inv-vol-v1"
_MIN_VOL_FLOOR = 0.05
_TOLERANCE = 1e-6


def validate_portfolio_constraints(
    *,
    positions: list[PortfolioPositionSchema],
    cash_weight: float,
    capital_assumption: float,
    max_position_weight: float,
    max_sector_weight: float,
    ineligible_companies: set[str] | None = None,
) -> PortfolioConstraints:
    """Independently verify all portfolio constraints; raise PORTFOLIO_INFEASIBLE on violation."""
    if capital_assumption <= 0 or not math.isfinite(capital_assumption):
        raise AppError(
            code="PORTFOLIO_INFEASIBLE",
            message="capital_assumption must be finite and positive.",
            status_code=422,
        )
    if max_position_weight <= 0 or max_position_weight > 1.0:
        raise AppError(
            code="PORTFOLIO_INFEASIBLE",
            message="max_position_weight must be in (0, 1].",
            status_code=422,
        )
    if max_sector_weight <= 0 or max_sector_weight > 1.0:
        raise AppError(
            code="PORTFOLIO_INFEASIBLE",
            message="max_sector_weight must be in (0, 1].",
            status_code=422,
        )
    if not math.isfinite(cash_weight) or cash_weight < -_TOLERANCE:
        raise AppError(
            code="PORTFOLIO_INFEASIBLE",
            message=f"Invalid cash weight: {cash_weight}",
            status_code=422,
        )

    seen_codes: set[str] = set()
    sector_totals: dict[str, float] = {}
    weight_sum = 0.0
    position_cap_ok = True
    sector_cap_ok = True
    has_sector_labels = False

    for pos in positions:
        if pos.company_code in seen_codes:
            raise AppError(
                code="PORTFOLIO_INFEASIBLE",
                message=f"Duplicate company position: {pos.company_code}",
                status_code=422,
            )
        seen_codes.add(pos.company_code)

        if ineligible_companies and pos.company_code in ineligible_companies:
            raise AppError(
                code="PORTFOLIO_INFEASIBLE",
                message=f"Ineligible company included in portfolio: {pos.company_code}",
                status_code=422,
            )

        if not math.isfinite(pos.weight) or pos.weight < -_TOLERANCE:
            raise AppError(
                code="PORTFOLIO_INFEASIBLE",
                message=f"Negative or non-finite weight for {pos.company_code}.",
                status_code=422,
            )
        if pos.weight > max_position_weight + _TOLERANCE:
            position_cap_ok = False
        expected_amt = round(pos.weight * capital_assumption, 2)
        if abs(pos.allocation_amount - expected_amt) > 0.05:
            raise AppError(
                code="PORTFOLIO_INFEASIBLE",
                message=f"Allocation amount mismatch for {pos.company_code}.",
                status_code=422,
            )

        weight_sum += pos.weight
        if pos.sector:
            has_sector_labels = True
            sector_totals[pos.sector] = sector_totals.get(pos.sector, 0.0) + pos.weight

    for sec, total in sector_totals.items():
        if total > max_sector_weight + _TOLERANCE:
            sector_cap_ok = False
            raise AppError(
                code="PORTFOLIO_INFEASIBLE",
                message=f"Sector cap exceeded for '{sec}': {total:.4f} > {max_sector_weight:.4f}",
                status_code=422,
            )

    if not position_cap_ok:
        raise AppError(
            code="PORTFOLIO_INFEASIBLE",
            message="One or more positions exceed max_position_weight.",
            status_code=422,
        )

    total_with_cash = weight_sum + cash_weight
    weights_sum_ok = abs(total_with_cash - 1.0) <= _TOLERANCE
    if not weights_sum_ok:
        raise AppError(
            code="PORTFOLIO_INFEASIBLE",
            message=f"Weights + cash must equal 1.0, got {total_with_cash:.6f}.",
            status_code=422,
        )

    return PortfolioConstraints(
        max_position_weight=max_position_weight,
        max_sector_weight=max_sector_weight,
        sector_constraints_applied=has_sector_labels,
        position_cap_respected=position_cap_ok,
        sector_cap_respected=sector_cap_ok,
        weights_sum_to_one=weights_sum_ok,
    )


def build_inverse_volatility_portfolio(
    *,
    candidates: list[PortfolioCandidate],
    capital_assumption: float,
    max_position_weight: float,
    max_sector_weight: float,
) -> AllocationResult:
    """Construct constrained inverse-volatility paper portfolio with explicit residual cash."""
    if max_position_weight <= 0 or max_sector_weight <= 0 or capital_assumption <= 0:
        raise AppError(
            code="PORTFOLIO_INFEASIBLE",
            message="Portfolio constraints and capital must be positive.",
            status_code=422,
        )

    warnings: list[str] = []
    ineligible = {
        c.company_code
        for c in candidates
        if c.research_direction == "INCONCLUSIVE"
        or c.annualised_volatility is None
        or not math.isfinite(c.annualised_volatility)
    }
    eligible = [c for c in candidates if c.company_code not in ineligible]

    if not eligible:
        warnings.append(
            "No eligible non-inconclusive companies with valid volatility; holding 100% paper cash."
        )
        constraints = validate_portfolio_constraints(
            positions=[],
            cash_weight=1.0,
            capital_assumption=capital_assumption,
            max_position_weight=max_position_weight,
            max_sector_weight=max_sector_weight,
            ineligible_companies=ineligible,
        )
        return AllocationResult(
            status="FALLBACK_VALID",
            positions=[],
            cash_weight=1.0,
            cash_amount=round(capital_assumption, 2),
            constraints=constraints,
            warnings=warnings,
        )

    missing_sectors = [c.company_code for c in eligible if not c.sector]
    if missing_sectors:
        warnings.append(
            "Sector metadata unavailable for some or all positions; "
            "sector limits applied only where labelled."
        )

    # Preliminary inverse-volatility weights with floor.
    inv_vols = {
        c.company_code: 1.0 / max(float(c.annualised_volatility), _MIN_VOL_FLOOR)
        for c in eligible
    }
    total_inv = sum(inv_vols.values())
    weights = {code: val / total_inv for code, val in inv_vols.items()}

    # Iteratively enforce position caps and redistribute slack among uncapped names.
    for _ in range(len(eligible) + 2):
        excess = 0.0
        uncapped: list[str] = []
        for code, w in weights.items():
            if w > max_position_weight:
                excess += w - max_position_weight
                weights[code] = max_position_weight
            elif w < max_position_weight - _TOLERANCE:
                uncapped.append(code)
        if excess <= _TOLERANCE or not uncapped:
            break
        uncapped_sum = sum(weights[c] for c in uncapped)
        if uncapped_sum <= 0:
            break
        for code in uncapped:
            weights[code] += excess * (weights[code] / uncapped_sum)

    # Enforce sector caps where sector metadata exists (excess flows to paper cash).
    sector_map: dict[str, list[PortfolioCandidate]] = {}
    for c in eligible:
        if c.sector:
            sector_map.setdefault(c.sector, []).append(c)

    for _sector, members in sector_map.items():
        sec_total = sum(weights[m.company_code] for m in members)
        if sec_total > max_sector_weight + _TOLERANCE:
            scale = max_sector_weight / sec_total
            for m in members:
                weights[m.company_code] *= scale

    # Round weights cleanly while keeping exact sum + cash = 1.0.
    rounded_weights = {code: round(w, 6) for code, w in weights.items()}
    total_invested = sum(rounded_weights.values())
    if total_invested > 1.0:
        # Correct tiny rounding overshoot from the largest position.
        top_code = max(rounded_weights, key=lambda k: rounded_weights[k])
        rounded_weights[top_code] = round(rounded_weights[top_code] - (total_invested - 1.0), 6)
        total_invested = sum(rounded_weights.values())

    cash_weight = round(max(0.0, 1.0 - total_invested), 6)
    if cash_weight > 0.001:
        warnings.append(
            "Position/sector caps constrain full investment; "
            f"{cash_weight * 100:.2f}% held as explicit paper cash."
        )

    positions = [
        PortfolioPositionSchema(
            company_code=c.company_code,
            sector=c.sector,
            weight=rounded_weights[c.company_code],
            allocation_amount=round(rounded_weights[c.company_code] * capital_assumption, 2),
            annualised_volatility=(
                round(c.annualised_volatility, 6) if c.annualised_volatility is not None else None
            ),
            rationale=c.rationale,
            source_forecast_id=c.source_forecast_id,
        )
        for c in eligible
        if rounded_weights[c.company_code] > 0
    ]

    constraints = validate_portfolio_constraints(
        positions=positions,
        cash_weight=cash_weight,
        capital_assumption=capital_assumption,
        max_position_weight=max_position_weight,
        max_sector_weight=max_sector_weight,
        ineligible_companies=ineligible,
    )

    return AllocationResult(
        status="VALID",
        positions=positions,
        cash_weight=cash_weight,
        cash_amount=round(cash_weight * capital_assumption, 2),
        constraints=constraints,
        warnings=warnings,
    )
