"""Unit tests for deterministic technical and fundamental analytics."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pytest

from app.analytics.fundamentals import compute_fundamental_metrics
from app.analytics.technical import compute_technical_metrics


@dataclass
class _PriceStub:
    observed_at: datetime
    close: float
    volume: float | None = 1000.0


@dataclass
class _FactStub:
    metric_name: str
    value: float
    unit: str | None
    period_end: date | None
    published_at: datetime | None
    available_at: datetime | None
    document_id: str
    passage_id: str | None = None


def test_technical_metrics_short_series_marks_unavailable() -> None:
    base = datetime(2026, 6, 1, 10, 0, tzinfo=UTC)
    prices = [_PriceStub(base + timedelta(days=i), 100.0 + i) for i in range(5)]
    result = compute_technical_metrics(prices)

    assert result.observation_count == 5
    assert result.latest_close == 104.0
    assert result.return_1d == pytest.approx((104.0 / 103.0) - 1.0, abs=1e-6)
    assert result.return_5d is None
    assert "return_5d" in result.unavailable_metrics
    assert result.sma_20 is None
    assert result.rsi_14 is None


def test_technical_metrics_full_window() -> None:
    base = datetime(2026, 5, 1, 10, 0, tzinfo=UTC)
    prices = [_PriceStub(base + timedelta(days=i), 100.0 + i * 0.5, 2000.0 + i) for i in range(25)]
    result = compute_technical_metrics(prices)

    assert result.observation_count == 25
    assert result.return_20d is not None
    assert result.sma_20 is not None
    assert result.annualised_volatility_20d is not None and result.annualised_volatility_20d > 0
    assert result.rsi_14 == 100.0  # monotonically increasing prices
    assert result.unavailable_metrics == {}


def test_fundamental_metrics_ratios_and_mismatch_guard() -> None:
    ts = datetime(2026, 5, 20, 12, 0, tzinfo=UTC)
    facts = [
        _FactStub("revenue", 1000.0, "INR_CR", date(2025, 12, 31), ts, ts, "DOC-1"),
        _FactStub("revenue", 1250.0, "INR_CR", date(2026, 3, 31), ts, ts, "DOC-2"),
        _FactStub("operating_profit", 250.0, "INR_CR", date(2026, 3, 31), ts, ts, "DOC-2"),
        # Unit mismatch for net_profit -> net_margin must be marked unavailable
        _FactStub("net_profit", 150.0, "USD_M", date(2026, 3, 31), ts, ts, "DOC-2"),
    ]

    result = compute_fundamental_metrics(facts)
    rev = next(m for m in result.metrics if m.metric_name == "revenue")
    assert rev.latest_value == 1250.0
    assert rev.period_change_pct == pytest.approx(0.25, rel=1e-6)

    op_margin = next(r for r in result.ratios if r.ratio_name == "operating_margin")
    assert op_margin.value == pytest.approx(0.2, rel=1e-6)
    assert "net_margin" in result.unavailable_ratios
