"""Time-aware walk-forward feature builder and logistic regression baseline (docs/08)."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.forecasting.metrics import brier_score


@dataclass(frozen=True)
class HistoricalSample:
    origin_idx: int
    matured_at_idx: int
    origin_at: datetime
    features: list[float]
    label: int


@dataclass(frozen=True)
class WalkForwardPrediction:
    statistical_probability: float | None
    calibration_status: str
    matured_sample_count: int
    walk_forward_brier: float | None
    baseline_brier: float | None
    model_version: str
    limitations: list[str]


def _build_features_at_index(closes: np.ndarray, idx: int) -> list[float]:
    """Compute strictly pre-origin features at index idx (using only [0..idx])."""
    ret_5d = (closes[idx] / closes[idx - 5]) - 1.0 if idx >= 5 and closes[idx - 5] > 0 else np.nan
    ret_20d = (
        (closes[idx] / closes[idx - 20]) - 1.0 if idx >= 20 and closes[idx - 20] > 0 else np.nan
    )
    if idx >= 19:
        sma_20 = float(np.mean(closes[idx - 19 : idx + 1]))
        dist_sma_20 = (closes[idx] / sma_20) - 1.0 if sma_20 > 0 else np.nan
    else:
        dist_sma_20 = np.nan

    if idx >= 20:
        w = closes[idx - 20 : idx + 1]
        rets = np.diff(w) / w[:-1]
        ann_vol = float(np.std(rets, ddof=1) * math.sqrt(252.0))
    else:
        ann_vol = np.nan

    if idx >= 14:
        deltas = np.diff(closes[idx - 14 : idx + 1])
        gains = float(np.mean(np.where(deltas > 0, deltas, 0.0)))
        losses = float(np.mean(np.where(deltas < 0, -deltas, 0.0)))
        if losses == 0.0:
            rsi_14 = 100.0 if gains > 0 else 50.0
        else:
            rsi_14 = 100.0 - (100.0 / (1.0 + gains / losses))
    else:
        rsi_14 = np.nan

    return [float(ret_5d), float(ret_20d), float(dist_sma_20), float(ann_vol), float(rsi_14)]


def build_walk_forward_samples(
    *,
    company_closes: Sequence[float],
    benchmark_closes: Sequence[float],
    timestamps: Sequence[datetime],
    horizon_steps: int,
) -> list[HistoricalSample]:
    """Construct historical samples with non-leaking matured labels (idx + horizon_steps)."""
    n = len(company_closes)
    if n != len(benchmark_closes) or n != len(timestamps):
        raise ValueError("company_closes, benchmark_closes, and timestamps must have equal length.")
    if horizon_steps < 1:
        raise ValueError("horizon_steps must be >= 1")

    c = np.asarray(company_closes, dtype=float)
    b = np.asarray(benchmark_closes, dtype=float)
    samples: list[HistoricalSample] = []

    # Start at idx >= 20 so core lookback features exist; stop so idx + horizon_steps < n (matured!)
    for idx in range(20, n - horizon_steps):
        target_idx = idx + horizon_steps
        if c[idx] <= 0 or b[idx] <= 0:
            continue
        r_comp = (c[target_idx] / c[idx]) - 1.0
        r_bench = (b[target_idx] / b[idx]) - 1.0
        label = 1 if r_comp > r_bench else 0
        samples.append(
            HistoricalSample(
                origin_idx=idx,
                matured_at_idx=target_idx,
                origin_at=timestamps[idx],
                features=_build_features_at_index(c, idx),
                label=label,
            )
        )
    return samples


def _make_logistic_pipeline() -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced")),
        ]
    )


def run_walk_forward_baseline(
    *,
    company_closes: Sequence[float],
    benchmark_closes: Sequence[float],
    timestamps: Sequence[datetime],
    horizon_steps: int,
    min_train_samples: int = 20,
) -> WalkForwardPrediction:
    """Fit logistic baseline strictly on matured pre-cutoff history and predict current origin."""
    model_version = "logreg-wf-v1"
    limitations: list[str] = []

    if len(company_closes) < 21:
        return WalkForwardPrediction(
            statistical_probability=None,
            calibration_status="UNAVAILABLE_SMALL_SAMPLE",
            matured_sample_count=0,
            walk_forward_brier=None,
            baseline_brier=None,
            model_version=model_version,
            limitations=["Insufficient pre-cutoff price history (<21 observations) for features."],
        )

    samples = build_walk_forward_samples(
        company_closes=company_closes,
        benchmark_closes=benchmark_closes,
        timestamps=timestamps,
        horizon_steps=horizon_steps,
    )
    matured_count = len(samples)

    if matured_count < min_train_samples:
        return WalkForwardPrediction(
            statistical_probability=None,
            calibration_status="UNAVAILABLE_SMALL_SAMPLE",
            matured_sample_count=matured_count,
            walk_forward_brier=None,
            baseline_brier=None,
            model_version=model_version,
            limitations=[
                f"Only {matured_count} matured historical samples exist "
                f"(< {min_train_samples} minimum); "
                "statistical probability omitted rather than claiming calibration."
            ],
        )

    # Expanding-window walk-forward validation where training samples mature before eval origin.
    wf_probs: list[float] = []
    wf_outcomes: list[int] = []
    wf_baseline_probs: list[float] = []

    for eval_sample in samples:
        train_subset = [s for s in samples if s.matured_at_idx <= eval_sample.origin_idx]
        if len(train_subset) < 10:
            continue
        y_train = np.array([s.label for s in train_subset], dtype=int)
        if len(set(y_train.tolist())) < 2:
            continue
        x_train = np.array([s.features for s in train_subset], dtype=float)
        pipe = _make_logistic_pipeline()
        pipe.fit(x_train, y_train)
        prob = float(pipe.predict_proba(np.array([eval_sample.features], dtype=float))[0][1])
        wf_probs.append(prob)
        wf_outcomes.append(eval_sample.label)
        wf_baseline_probs.append(float(np.mean(y_train)))

    y_all = np.array([s.label for s in samples], dtype=int)
    if len(set(y_all.tolist())) < 2:
        return WalkForwardPrediction(
            statistical_probability=None,
            calibration_status="UNAVAILABLE_SINGLE_CLASS",
            matured_sample_count=matured_count,
            walk_forward_brier=None,
            baseline_brier=None,
            model_version=model_version,
            limitations=[
                "Historical matured labels contain only one outcome class; "
                "logistic regression cannot be fitted."
            ],
        )

    x_all = np.array([s.features for s in samples], dtype=float)
    final_pipe = _make_logistic_pipeline()
    final_pipe.fit(x_all, y_all)

    latest_features = _build_features_at_index(
        np.asarray(company_closes, dtype=float), len(company_closes) - 1
    )
    current_prob = round(
        float(final_pipe.predict_proba(np.array([latest_features], dtype=float))[0][1]), 4
    )

    wf_brier = round(brier_score(wf_probs, wf_outcomes), 6) if wf_probs else None
    base_brier = (
        round(brier_score(wf_baseline_probs, wf_outcomes), 6) if wf_baseline_probs else None
    )

    if len(wf_probs) < 15:
        limitations.append(
            f"Small walk-forward validation sample (n={len(wf_probs)}); "
            "probabilities are uncalibrated."
        )
        cal_status = "UNCALIBRATED_SMALL_SAMPLE"
    else:
        cal_status = "WALK_FORWARD_LOGISTIC"

    return WalkForwardPrediction(
        statistical_probability=current_prob,
        calibration_status=cal_status,
        matured_sample_count=matured_count,
        walk_forward_brier=wf_brier,
        baseline_brier=base_brier,
        model_version=model_version,
        limitations=limitations,
    )
