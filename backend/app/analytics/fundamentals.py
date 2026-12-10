"""Pure deterministic financial metrics and ratios from eligible FinancialFact records."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from datetime import date, datetime
from typing import Protocol

from pydantic import BaseModel, Field

from app.schemas.common import UtcDatetime


class FinancialFactLike(Protocol):
    metric_name: str
    value: float
    unit: str | None
    period_end: date | None
    published_at: datetime | None
    available_at: datetime | None
    document_id: str
    passage_id: str | None


class MetricSummary(BaseModel):
    metric_name: str
    latest_value: float
    unit: str | None = None
    latest_period_end: date | None = None
    latest_available_at: UtcDatetime | None = None
    prior_value: float | None = None
    prior_period_end: date | None = None
    period_change_pct: float | None = None
    document_id: str
    passage_id: str | None = None


class DerivedRatio(BaseModel):
    ratio_name: str
    value: float
    period_end: date | None = None
    numerator_metric: str
    denominator_metric: str


class FundamentalMetrics(BaseModel):
    analytics_version: str = "fund-v1"
    fact_count: int
    metrics: list[MetricSummary] = Field(default_factory=list)
    ratios: list[DerivedRatio] = Field(default_factory=list)
    unavailable_ratios: dict[str, str] = Field(default_factory=dict)


def _sort_key(fact: FinancialFactLike) -> tuple[date, datetime]:
    period = fact.period_end or date.min
    avail = fact.available_at or fact.published_at or datetime.min
    return (period, avail)


def compute_fundamental_metrics(facts: Sequence[FinancialFactLike]) -> FundamentalMetrics:
    """Compute deterministic metric summaries and ratios from eligible financial facts."""
    if not facts:
        return FundamentalMetrics(
            fact_count=0,
            unavailable_ratios={"all": "No cutoff-eligible financial facts available."},
        )

    grouped: dict[str, list[FinancialFactLike]] = defaultdict(list)
    for fact in facts:
        grouped[fact.metric_name].append(fact)

    summaries: list[MetricSummary] = []
    latest_by_name: dict[str, FinancialFactLike] = {}

    for metric_name in sorted(grouped.keys()):
        ordered = sorted(grouped[metric_name], key=_sort_key)
        latest = ordered[-1]
        latest_by_name[metric_name] = latest
        prior = ordered[-2] if len(ordered) >= 2 else None

        pct_change: float | None = None
        if (
            prior is not None
            and prior.unit == latest.unit
            and prior.value != 0
            and prior.period_end != latest.period_end
        ):
            pct_change = round((latest.value - prior.value) / abs(prior.value), 6)

        summaries.append(
            MetricSummary(
                metric_name=metric_name,
                latest_value=latest.value,
                unit=latest.unit,
                latest_period_end=latest.period_end,
                latest_available_at=latest.available_at or latest.published_at,
                prior_value=prior.value if prior else None,
                prior_period_end=prior.period_end if prior else None,
                period_change_pct=pct_change,
                document_id=latest.document_id,
                passage_id=latest.passage_id,
            )
        )

    ratios: list[DerivedRatio] = []
    unavailable_ratios: dict[str, str] = {}

    ratio_specs = [
        ("operating_margin", "operating_profit", "revenue"),
        ("net_margin", "net_profit", "revenue"),
        ("debt_to_equity", "total_debt", "equity"),
    ]
    for ratio_name, num_name, den_name in ratio_specs:
        num = latest_by_name.get(num_name)
        den = latest_by_name.get(den_name)
        if num is None or den is None:
            unavailable_ratios[ratio_name] = f"Missing {num_name} or {den_name}."
            continue
        if num.period_end != den.period_end or num.unit != den.unit:
            unavailable_ratios[ratio_name] = (
                f"Period or unit mismatch between {num_name} and {den_name}."
            )
            continue
        if den.value == 0:
            unavailable_ratios[ratio_name] = f"Denominator {den_name} is zero."
            continue
        ratios.append(
            DerivedRatio(
                ratio_name=ratio_name,
                value=round(num.value / den.value, 6),
                period_end=num.period_end,
                numerator_metric=num_name,
                denominator_metric=den_name,
            )
        )

    return FundamentalMetrics(
        fact_count=len(facts),
        metrics=summaries,
        ratios=ratios,
        unavailable_ratios=unavailable_ratios,
    )
