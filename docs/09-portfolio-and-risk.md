# 09 — Paper Portfolio and Risk Engine

## 1. Purpose

Convert research outputs into a simulated portfolio while enforcing transparent constraints. This is a paper portfolio only; no brokerage or order execution is allowed.

## 2. Inputs

- Eligible anonymised companies.
- Forecasts and research quality flags.
- Historical price returns.
- Volatility and covariance estimates.
- Sector metadata if supplied.
- Configured position and sector limits.
- Risk-aversion and cash policy.

If sector labels are absent or unreliable, do not invent sectors. The portfolio can operate with position limits and disclose that sector constraints are unavailable.

## 3. Important distinction

An outperform probability is not an expected return. Do not use a probability such as 0.65 as if it were a 65% expected return.

Preferred MVP:
1. Use forecasts to determine eligibility or ranking.
2. Use historical volatility to inform risk sizing.
3. Construct equal-weight or inverse-volatility weights among eligible names.
4. Apply position and sector caps.
5. Explicitly represent residual cash if caps prevent full investment.
6. Validate constraints.

Only use mean-variance optimisation when defensible expected-return estimates and covariance estimates exist.

## 4. Optional mean-variance formulation

\[
\min_w \lambda w^T\Sigma w - \mu^T w
\]

Subject to:
\[
\sum_i w_i + w_{cash}=1
\]
\[
0 \leq w_i \leq w_{max}
\]
\[
\sum_{i\in sector_k} w_i \leq s_{max,k}
\]
\[
w_{cash}\geq 0
\]

`mu` must represent a defensible expected-return estimate, not an outperform probability. If no defensible `mu` exists, do not pretend this optimisation is meaningful.

SciPy SLSQP can solve a small constrained optimisation problem, but all constraints must be checked after the solver returns.

## 5. MVP allocation algorithm

A practical baseline:
1. Exclude companies with failed critical evidence or insufficient data.
2. Select candidates according to a documented rule using research output.
3. Compute volatility over a consistent historical window.
4. Assign preliminary inverse-volatility scores, with a volatility floor.
5. Normalise weights.
6. Apply max-position cap and redistribute only among eligible names.
7. Apply sector caps where reliable sector metadata exists.
8. Represent unallocated weight as cash.
9. Independently validate all constraints.
10. If constraints cannot be satisfied, return a clear failure or a disclosed equal-weight fallback that also passes the constraints.

Avoid silently relaxing limits to force a portfolio.

## 6. Risk metrics

Calculate deterministically:
- Portfolio daily returns.
- Cumulative return.
- Annualised volatility, with convention disclosed.
- Maximum drawdown.
- Sharpe ratio, with risk-free-rate assumption disclosed or omitted if unavailable.
- Concentration by company.
- Sector exposure where sectors exist.
- Historical stress scenario results.

Do not imply that historical volatility predicts or guarantees future risk.

## 7. Drawdown and stress testing

A maximum drawdown limit cannot be guaranteed solely by constraining weights. Use:
- Historical replay.
- Shock scenarios.
- Concentration checks.
- Explicit risk warnings.

A stress test is a scenario analysis, not a forecast.

## 8. Portfolio data model

Portfolio:
- ID.
- Research run / generation timestamp.
- Dataset version and cutoff.
- Capital assumption.
- Benchmark.
- Allocation policy version.
- Constraints JSON.
- Risk metrics JSON.
- Status.

Position:
- Portfolio ID.
- Company ID.
- Weight.
- Allocation amount.
- Risk contribution if computed.
- Rationale.
- Source forecast ID.

Cash should be stored explicitly as a cash position or a dedicated cash weight.

## 9. Validation

For all positions:
- Weight >= 0.
- Weight <= configured max position.
- Sum of positions plus cash = 1 within tolerance.
- Sector exposure <= sector cap where available.
- No duplicate company positions.
- No ineligible or quarantined company included.
- Allocation amount reconciles to capital and weight.

If solver status is failure, non-finite or infeasible, do not persist as a valid portfolio.
