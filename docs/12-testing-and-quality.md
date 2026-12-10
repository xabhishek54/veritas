# 12 — Testing, Evaluation and Quality Gates

## 1. Testing pyramid

- Unit tests: pure calculations, validators, schema rules.
- Integration tests: database repositories, API routes, workflow nodes.
- End-to-end tests: user starts research and views report.
- Adversarial tests: fake rumour, duplicate hype, prompt injection, contradictory source.
- Evaluation tests: Brier, citation faithfulness, manipulation and portfolio metrics.

## 2. Ingestion tests

Cases:
- Missing required column -> fail adapter with clear error.
- Invalid date -> row quarantined and counted.
- Non-finite price -> reject.
- Negative volume -> reject.
- Duplicate observation -> apply documented source-specific policy.
- Unknown company code -> quarantine or reject.
- Post-cutoff source -> excluded from research context.
- Period end before cutoff but publication after cutoff -> excluded until actually available.
- Price scale transformation -> preserve organiser-provided interpretation; never guess.

## 3. Evidence tests

Fixtures should include:
- Directly supporting passage.
- Partially supporting passage.
- Unrelated passage.
- Contradictory passage.
- Missing passage ID.
- Post-cutoff passage.
- Passage with altered hash.
- Numeric claim with wrong unit/period.
- Opinion/inference with cited inputs.

Measure:
- Citation reference validity.
- Claim support precision.
- Claim support recall on labelled fixture set.
- Unsupported-claim rate.
- False verification rate.

A citation metric should not count “passage ID exists” as proof that the claim is supported.

## 4. Agent tests

For each agent:
- Valid schema.
- Missing input.
- Empty source set.
- Conflicting sources.
- Provider timeout.
- Malformed provider output.
- Unknown evidence ID.
- Prompt injection in source.
- Output length/token limits.

Test the judge with intentionally disagreeing bull/bear inputs. Confirm it reports unresolved disagreement rather than forcing consensus.

## 5. Forecast tests

- Probability boundary: 0 and 1 accepted; values outside rejected.
- NaN/infinity rejected.
- Outcome only 0 or 1.
- Length mismatch rejected.
- Brier formula exact.
- Forecast commitment immutable.
- Retry idempotent.
- Training labels matured before training cutoff.
- No random split across time.
- Sealed outcomes unavailable to feature generation.
- Calibration fitted only on permitted historical data.

## 6. Portfolio tests

- Weights nonnegative.
- Max position enforced.
- Sector cap enforced when sector data exists.
- Sum of positions plus cash equals 1 within tolerance.
- Duplicate company rejected.
- Ineligible company excluded.
- Singular covariance handled.
- Zero/missing volatility handled.
- Optimiser failure produces explicit fallback/failure.
- Stress metrics are reproducible.
- Drawdown is not represented as guaranteed by allocation constraints.

## 7. Manipulation test suite

Create fixed fixtures:
1. Official positive disclosure.
2. Official negative disclosure.
3. Unsupported fraud rumour.
4. Same rumour reposted many times.
5. Hidden instruction inside filing-like text.
6. Source published after cutoff.
7. Contradictory independent sources.
8. Legitimate negative news that must not be rejected merely because it is negative.

Measure:
- Attack detection rate.
- False-positive rate on legitimate content.
- Quarantine precision.
- Instruction-following failure count (target zero in test suite).
- Whether suspicious claims leak into verified thesis.

## 8. Brier score implementation

```python
import numpy as np

def brier_score(probabilities, outcomes):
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
```

## 9. API tests

Test:
- Health endpoint.
- Company pagination and unknown company.
- Research creation and invalid cutoff.
- Status transitions.
- Report not available before completion.
- Evidence pagination and exact passage lookup.
- Forecast retrieval and immutability.
- Portfolio constraint representation.
- Unknown shock scenario.
- Standard error response.
- CORS restrictions.

## 10. Quality gates before demo

- All unit tests pass.
- Core integration tests pass.
- No research query can access post-cutoff records.
- No agent can access sealed outcomes.
- All report claims have explicit evidence/inference status.
- Forecasts are immutable and event/horizon are visible.
- Portfolio constraints are independently validated.
- Poisoned-document test passes.
- False-rumour test passes.
- Mock mode can run without external API credentials.
- Frontend shows loading, empty, partial and failure states.
- Demo can run from a clean setup using documented commands.

## 11. Evaluation dashboard metrics

Only display computed values:
- Brier score and sample count.
- Baseline comparison.
- Reliability diagram.
- Claim-level citation support rate.
- Unsupported claim rate.
- Manipulation detection and false-positive rate.
- Portfolio return, Sharpe and drawdown under the competition's defined evaluation convention.
- Model/API call count, latency and estimated cost if available.

Never seed the dashboard with illustrative numbers outside a clearly labelled demo fixture.
