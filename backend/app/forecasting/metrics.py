"""Exact probabilistic forecast scoring and calibration metrics (docs/08 & docs/12)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from pydantic import BaseModel


class CalibrationBucket(BaseModel):
    bucket_index: int
    lower_bound: float
    upper_bound: float
    sample_count: int
    mean_predicted: float
    empirical_frequency: float


def brier_score(probabilities: Sequence[float], outcomes: Sequence[int | float]) -> float:
    """Compute exact mean Brier score matching docs/12-testing-and-quality.md."""
    p = np.asarray(probabilities, dtype=float)
    y = np.asarray(outcomes, dtype=float)

    if p.ndim != 1 or y.ndim != 1 or len(p) != len(y):
        raise ValueError("Expected equal-length 1D arrays")
    if len(p) == 0:
        raise ValueError("No observations")
    if not np.isfinite(p).all():
        raise ValueError("Probabilities must be finite")
    if not np.isin(y, [0, 1]).all():
        raise ValueError("Outcomes must be binary")
    if ((p < 0) | (p > 1)).any():
        raise ValueError("Probabilities must be in [0, 1]")

    return float(np.mean((p - y) ** 2))


def compute_calibration_buckets(
    probabilities: Sequence[float],
    outcomes: Sequence[int | float],
    *,
    n_bins: int = 5,
) -> list[CalibrationBucket]:
    """Compute calibration buckets for reliability diagrams without fabricating empty bins."""
    if n_bins < 1:
        raise ValueError("n_bins must be >= 1")
    p = np.asarray(probabilities, dtype=float)
    y = np.asarray(outcomes, dtype=float)
    if len(p) != len(y) or len(p) == 0:
        return []
    # Validate inputs via brier_score rules.
    brier_score(probabilities, outcomes)

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    buckets: list[CalibrationBucket] = []
    for idx in range(n_bins):
        low = float(edges[idx])
        high = float(edges[idx + 1])
        if idx == n_bins - 1:
            mask = (p >= low) & (p <= high)
        else:
            mask = (p >= low) & (p < high)
        count = int(np.sum(mask))
        if count == 0:
            continue
        buckets.append(
            CalibrationBucket(
                bucket_index=idx,
                lower_bound=round(low, 4),
                upper_bound=round(high, 4),
                sample_count=count,
                mean_predicted=round(float(np.mean(p[mask])), 6),
                empirical_frequency=round(float(np.mean(y[mask])), 6),
            )
        )
    return buckets
