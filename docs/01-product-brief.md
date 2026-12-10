# 01 — Product Brief

## 1. Product identity

**Name:** VERITAS  
**Category:** AI-assisted financial research and paper-portfolio platform  
**Market context:** An anonymised Indian-equities dataset, described by the competition as approximately 50 NSE companies.

## 2. Problem

First-time retail investors encounter noisy, conflicting and often unverified information through tips, social media, headlines and online discussion. AI can summarise filings and market information, but ordinary generated research may:
- Hallucinate numbers, events or facts.
- Make claims without traceable sources.
- State confident but untestable opinions.
- Be manipulated by rumours, coordinated hype or hidden instructions.

Institutional research desks combine multiple perspectives, evidence review, risk controls and accountability. VERITAS aims to make a compact, auditable version of that workflow accessible to a first-time investor.

## 3. Challenge statement

Build an autonomous AI research desk that is accurate, sourced and resistant to manipulation. It must research companies, debate competing views, commit to forecasts with probabilities, cite claims to source passages, reject manipulation, construct a risk-managed paper portfolio and explain results in plain language.

## 4. Competition environment

The supplied problem statement describes:
- A shared, anonymised Indian-market dataset.
- Roughly 50 NSE companies, represented by codes such as `Company A17`.
- Historical prices and volumes.
- Filings, results and earnings-call transcripts.
- Macro events such as RBI decisions and inflation releases.
- News and social posts, including planted rumours and fake stories.
- A hidden cutoff date `T`.
- A sealed 4–8 week period after `T`, revealed only during judging.

The company identities, dates and prices are anonymised/shifted/scaled. Attempting to de-anonymise is disqualifying. The exact dataset schema and exact cutoff are not included in this brief and must be inspected from organiser-provided materials.

## 5. Product goals

1. Make every important factual claim traceable.
2. Separate evidence from inference and opinion.
3. Generate independent analytical perspectives and explicit disagreement.
4. Produce probability forecasts that can be evaluated after outcomes are revealed.
5. Detect and quarantine unverified or manipulated information.
6. Produce a paper portfolio with transparent constraints and risk metrics.
7. Explain findings in language understandable to a first-time investor.
8. Preserve a reproducible audit trail for research decisions.

## 6. Non-goals

- Real-money trading, order routing or brokerage integration.
- Personalised financial advice.
- De-anonymising companies or reversing date/price transformations.
- Guaranteeing returns or claiming certainty.
- Training a large language model from scratch.
- Building a general-purpose autonomous agent with unrestricted tools.
- Supporting every possible financial instrument or market.
- Using post-cutoff/sealed outcomes in research generation or model tuning.

## 7. Core differentiators

### Evidence-first research
Claims reference document passages, not merely URLs or document titles. A verifier distinguishes source existence from actual support.

### Independent perspectives and debate
Fundamental, technical and news/macro analysts produce separate structured assessments. Bull and bear perspectives challenge the evidence before a judge synthesises a thesis.

### Probabilistic accountability
The system commits a probability to a defined event and horizon. Forecasts are immutable and later scored using the Brier score and calibration analysis.

### Manipulation resistance
Untrusted content is isolated from instructions. Source checks, duplication/corroboration checks, suspicious-content classification and controlled adversarial tests protect the research process.

### Risk-managed paper portfolio
A deterministic portfolio engine enforces allocation constraints and stress-tests the result. Forecast probability is not mistaken for expected return.

### Plain-language explanation
The final report explains what is known, what is uncertain, what supports and challenges the thesis, and what could invalidate it.

## 8. Intended users

- First-time or retail investors seeking understandable educational research.
- Competition judges evaluating evidence faithfulness, calibration, manipulation resistance, portfolio risk, explainability and engineering quality.
- Development team members reviewing the audit trail and system behaviour.

## 9. Scoring context from the supplied challenge

| Dimension | Weight |
|---|---:|
| Forecast calibration (Brier) | 20% |
| Citation faithfulness | 20% |
| Manipulation resistance | 20% |
| Portfolio: Sharpe and drawdown | 15% |
| Explainability and UX | 15% |
| Engineering: design and cost | 10% |

Tie-breaker: manipulation resistance.

These weights come from the supplied problem statement. The precise scoring protocol and metric conventions must be confirmed from the official handbook.

## 10. Product promise

VERITAS does not promise that every forecast will be correct. It promises that research claims are traceable, uncertainty is explicit, forecasts are committed and testable, suspicious content is not silently trusted, and portfolio risk is visible.
