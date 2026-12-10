# 08 — Forecasting, Calibration and Evaluation

## 1. Define the forecast before modelling

The example challenge uses a statement like “62% to beat the index in 4 weeks”. The implementation must define exactly:
- What return is measured.
- Which benchmark/index is used.
- Whether returns are simple or log returns.
- Whether dates use trading sessions or calendar days.
- The forecast origin.
- The outcome window.
- How missing prices/corporate actions are handled, if applicable.

Use the competition's official convention if supplied. Do not invent or silently substitute a benchmark.

## 2. Binary target

For a company and horizon:

`Y = 1` if company return over the defined horizon is greater than benchmark return; otherwise `Y = 0`.

Formally:
\[
Y = \mathbb{1}(R_{company} > R_{benchmark})
\]

Use the organiser's return definition and horizon convention.

## 3. Feature engineering

Potential features, only when supported by available data:
- Recent company returns.
- Benchmark-relative returns.
- Rolling volatility.
- Moving-average distances.
- RSI/momentum.
- Volume changes.
- Revenue/profit growth.
- Margin changes.
- Debt/liquidity ratios.
- Eligible news/event features.
- Macro features.

Every feature must be computed as of forecast origin. Store feature generation version and lookback windows.

## 4. Baseline model

Start with logistic regression from scikit-learn. It is interpretable, CPU-friendly and provides probabilities. Standardise numeric features using a pipeline. Handle missing values explicitly; never impute using future observations.

Example outline:
```python
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

model = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
    ("classifier", LogisticRegression(
        max_iter=1000,
        class_weight="balanced"
    ))
])
```

Fit and tune only within permitted pre-cutoff historical data. The code outline does not define a valid split by itself.

## 5. Time-aware validation

Use walk-forward or expanding-window validation, not random train/test splitting.

For each historical forecast origin:
1. Build features using data available on that date.
2. Include training samples only if their full outcome windows ended before the training cutoff.
3. Fit on past samples.
4. Predict the next eligible window.
5. Record prediction and later outcome.
6. Advance the origin and repeat.

For an `H`-day horizon, labels whose outcome windows overlap the forecast origin/cutoff must not be treated as matured training labels.

The sealed judging period must not be used for training, feature selection, calibration fitting, threshold selection or prompt tuning.

## 6. Calibration

A model can rank outcomes well but produce poorly calibrated probabilities. Evaluate:
- Brier score.
- Reliability diagram.
- Calibration by probability bucket.
- Sample count per bucket.
- Baseline comparison.

Use sigmoid/Platt calibration or isotonic calibration only when enough temporally valid calibration samples exist. Avoid overfitting calibration on a tiny dataset.

If the historical sample is too small:
- Report the limitation.
- Use a simple baseline or transparent heuristic.
- Do not claim the probabilities are calibrated.
- Avoid tuning against the hidden judging period.

## 7. Brier score

For binary outcomes:
\[
BS = \frac{1}{N}\sum_{i=1}^{N}(p_i-o_i)^2
\]
where `p_i` is forecast probability and `o_i` is 0 or 1.

Lower is better. Compare against sensible baselines using the same observations. Do not interpret a small sample as conclusive.

## 8. Combining statistical and research judgement

A possible combination:
\[
p_{final}=w p_{model}+(1-w)p_{research}
\]

Use this only if `w` is selected through pre-cutoff walk-forward validation and the research probability is generated under a documented, repeatable procedure. Otherwise report the statistical probability and qualitative research judgement separately.

Do not treat an outperform probability as an expected return. They are different quantities.

## 9. Forecast commitment schema

A commitment should contain:
- Forecast ID.
- Research run ID.
- Company code.
- Event type.
- Probability.
- Horizon.
- Benchmark and return convention.
- Forecast origin/committed timestamp.
- Dataset version and cutoff.
- Model and prompt versions.
- Evidence snapshot hash.
- Calibration/model version.
- Limitations.

Once committed, do not mutate the probability. A later update creates a new forecast version linked to the previous one.

## 10. Outcome evaluation boundary

After the organiser releases outcomes or explicitly authorises evaluation:
- Load outcomes into evaluation-only storage.
- Join by anonymised company code and forecast target.
- Compute outcome using the official convention.
- Compute Brier score.
- Compute aggregate and per-horizon results.
- Produce reliability diagrams.
- Preserve original forecast records.

Never make outcomes visible to research agents.

## 11. Evaluation reporting

Show:
- Number of forecasts.
- Mean Brier score.
- Baseline Brier score.
- Reliability plot.
- Forecast distribution.
- Sample sizes.
- Missing/unevaluable forecasts.
- Model version and evaluation window.

Do not display invented performance numbers in the UI or demo.
