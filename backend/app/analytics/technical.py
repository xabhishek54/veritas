"""Pure deterministic technical metrics from cutoff-eligible price observations."""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

import numpy as np
from pydantic import BaseModel, Field

from app.schemas.common import UtcDatetime


class PricePointLike(Protocol):
    observed_at: datetime
    close: float
    volume: float | None


class TechnicalMetrics(BaseModel):
    analytics_version: str = "tech-v1"
    observation_count: int
    window_start: UtcDatetime | None = None
    window_end: UtcDatetime | None = None
    latest_close: float | None = None
    return_1d: float | None = None
    return_5d: float | None = None
    return_20d: float | None = None
    sma_20: float | None = None
    distance_from_sma_20: float | None = None
    annualised_volatility_20d: float | None = None
    volatility_convention: str = "sample_std_daily_returns_x_sqrt_252"
    rsi_14: float | None = None
    avg_volume_20d: float | None = None
    latest_volume_ratio: float | None = None
    unavailable_metrics: dict[str, str] = Field(default_factory=dict)


def _simple_return(closes: np.ndarray, lookback: int) -> float | None:
    if len(closes) <= lookback:
        return None
    base = float(closes[-1 - lookback])
    if base <= 0 or not math.isfinite(base):
        return None
    return round((float(closes[-1]) / base) - 1.0, 6)


def _compute_rsi_14(closes: np.ndarray) -> float | None:
    if len(closes) < 15:
        return None
    deltas = np.diff(closes[-15:])
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = float(np.mean(gains))
    avg_loss = float(np.mean(losses))
    if avg_loss == 0.0:
        return 100.0 if avg_gain > 0.0 else 50.0
    rs = avg_gain / avg_loss
    return round(100.0 - (100.0 / (1.0 + rs)), 4)


def compute_technical_metrics(prices: Sequence[PricePointLike]) -> TechnicalMetrics:
    """Compute deterministic technical indicators strictly from provided price rows."""
    ordered = sorted(prices, key=lambda p: p.observed_at)
    n = len(ordered)
    unavailable: dict[str, str] = {}

    if n == 0:
        return TechnicalMetrics(
            observation_count=0,
            unavailable_metrics={"all": "No cutoff-eligible price observations available."},
        )

    closes = np.array([float(p.close) for p in ordered], dtype=float)
    latest_close = round(float(closes[-1]), 6)

    ret_1d = _simple_return(closes, 1)
    if ret_1d is None:
        unavailable["return_1d"] = "Requires at least 2 observations."

    ret_5d = _simple_return(closes, 5)
    if ret_5d is None:
        unavailable["return_5d"] = "Requires at least 6 observations."

    ret_20d = _simple_return(closes, 20)
    if ret_20d is None:
        unavailable["return_20d"] = "Requires at least 21 observations."

    sma_20: float | None = None
    dist_sma_20: float | None = None
    if n >= 20:
        sma_val = float(np.mean(closes[-20:]))
        sma_20 = round(sma_val, 6)
        if sma_val > 0:
            dist_sma_20 = round((latest_close / sma_val) - 1.0, 6)
    else:
        unavailable["sma_20"] = "Requires at least 20 observations."
        unavailable["distance_from_sma_20"] = "Requires at least 20 observations."

    ann_vol_20d: float | None = None
    if n >= 21:
        window_closes = closes[-21:]
        daily_rets = np.diff(window_closes) / window_closes[:-1]
        ann_vol_20d = round(float(np.std(daily_rets, ddof=1) * math.sqrt(252.0)), 6)
    else:
        unavailable["annualised_volatility_20d"] = "Requires at least 21 observations."

    rsi_14 = _compute_rsi_14(closes)
    if rsi_14 is None:
        unavailable["rsi_14"] = "Requires at least 15 observations."

    volumes = [p.volume for p in ordered[-20:] if p.volume is not None]
    avg_vol_20d: float | None = None
    vol_ratio: float | None = None
    if len(volumes) >= 20 and ordered[-1].volume is not None:
        mean_vol = float(np.mean(volumes))
        avg_vol_20d = round(mean_vol, 2)
        if mean_vol > 0:
            vol_ratio = round(float(ordered[-1].volume) / mean_vol, 4)
        else:
            unavailable["latest_volume_ratio"] = "20-day average volume is zero."
    else:
        unavailable["avg_volume_20d"] = "Requires 20 observations with volume."
        unavailable["latest_volume_ratio"] = "Requires 20 observations with volume."

    return TechnicalMetrics(
        observation_count=n,
        window_start=ordered[0].observed_at,
        window_end=ordered[-1].observed_at,
        latest_close=latest_close,
        return_1d=ret_1d,
        return_5d=ret_5d,
        return_20d=ret_20d,
        sma_20=sma_20,
        distance_from_sma_20=dist_sma_20,
        annualised_volatility_20d=ann_vol_20d,
        rsi_14=rsi_14,
        avg_volume_20d=avg_vol_20d,
        latest_volume_ratio=vol_ratio,
        unavailable_metrics=unavailable,
    )
