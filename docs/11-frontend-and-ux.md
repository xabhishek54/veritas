# 11 — Frontend and UX Specification

## 1. UX direction

Build a calm, professional research terminal. Avoid a generic chatbot look, excessive gradients, flashy trading visuals or investment-guru language.

Prioritise:
- Evidence visibility.
- Clear uncertainty.
- Distinction between fact and interpretation.
- Explainability for first-time investors.
- Fast navigation from thesis to source passage.
- Clear paper-only and educational disclaimers.

## 2. Navigation

Primary navigation:
1. Dashboard
2. Company Research
3. Evidence Explorer
4. Forecasts
5. Paper Portfolio
6. Market Shock Lab
7. Evaluation

## 3. Pages

### Dashboard
- Dataset cutoff and version.
- Number of available anonymised companies.
- Recent research runs and status.
- Latest portfolio summary.
- Evaluation metrics only when computed.
- Warnings for incomplete dataset or provider configuration.

### Company Research
- Company code selector/search.
- Data coverage summary.
- Start research button.
- Research status/progress.
- Thesis and direction.
- Forecast probability with event/horizon.
- Bull/bear perspectives.
- Evidence summary.
- Risks, unknowns and invalidation conditions.

### Evidence Explorer
- Filter by claim status, agent and source type.
- Claim text and type.
- Verification status.
- Exact source/passage.
- Source date and cutoff eligibility.
- Highlight matched passage text.
- Explain why support is partial, absent or contradictory.

### Forecasts
- Immutable forecast history.
- Probability and event/horizon.
- Forecast origin and model version.
- Calibration/reliability plot when enough observations exist.
- Brier score and baseline.
- Clear note when sample size is insufficient.

### Paper Portfolio
- Allocation table and chart.
- Cash weight.
- Company and sector exposure.
- Position cap and sector cap status.
- Historical replay and stress metrics.
- Rationale and source forecast links.
- Educational/paper-only disclosure.

### Market Shock Lab
- Predefined scenario cards: genuine macro shock, false rumour, poisoned document.
- Run scenario action.
- Before/after thesis and probability.
- Source verification and red-team explanation.
- Show original run is unchanged and revised run is linked.

### Evaluation
- Brier score and reliability.
- Citation support/faithfulness.
- Manipulation detection and false-positive rates.
- Portfolio metrics where outcomes are authorised.
- Engineering/cost diagnostics.
- Sample sizes and caveats.

## 4. Key components

- `AppShell`: sidebar/header and environment badge.
- `DatasetStatus`: cutoff, dataset version and ingestion status.
- `CompanySelector`.
- `ResearchRunButton`.
- `ResearchProgress`.
- `ThesisSummary`.
- `AgentPerspectiveCard`.
- `DebatePanel`.
- `EvidenceStatusBadge`.
- `EvidenceDrawer` or passage detail route.
- `ForecastProbabilityCard`.
- `CalibrationChart`.
- `PortfolioAllocationTable`.
- `RiskMetricsPanel`.
- `ShockScenarioCard`.
- `EvaluationMetricCard`.
- `DisclaimerBanner`.

## 5. Research page hierarchy

1. Company code and data coverage.
2. Run status.
3. Thesis and forecast.
4. Evidence summary.
5. Bull/bear comparison.
6. Agent perspectives.
7. Risk and invalidation conditions.
8. Source passage detail.

The user should be able to click a claim and see the exact passage that supports or challenges it.

## 6. Visual treatment

- Neutral background and restrained accent colours.
- Use green/red only with labels and never as the sole status signal.
- Use explicit text labels: Verified, Partial, Unsupported, Contradicted, Unverified.
- Show probability as probability, not as a guaranteed return.
- Display horizon and event beside every probability.
- Keep charts labelled with date range, units and source.
- Show empty, loading, partial and error states.
- Make responsive layouts usable on a laptop screen.

## 7. Frontend architecture

Suggested structure:
```text
src/
  app/
    App.tsx
    router.tsx
    providers.tsx
  pages/
    DashboardPage.tsx
    CompanyResearchPage.tsx
    EvidencePage.tsx
    ForecastsPage.tsx
    PortfolioPage.tsx
    MarketShockPage.tsx
    EvaluationPage.tsx
  components/
    layout/
    research/
    evidence/
    forecasts/
    portfolio/
    shocks/
    common/
  services/
    apiClient.ts
    companiesApi.ts
    researchApi.ts
    forecastsApi.ts
    portfolioApi.ts
  hooks/
  types/
  lib/
  styles/
```

## 8. State management

Use TanStack Query for server state:
- Company list.
- Research status.
- Reports.
- Evidence.
- Forecasts.
- Portfolio.
- Evaluation.

Use local React state for tabs, filters, dialogs and temporary form state. Put selected company/run IDs in URL parameters where useful.

Poll research status every 1.5–3 seconds only while status is `QUEUED`, `RUNNING` or `VALIDATING`; stop polling after terminal state.

## 9. API client

Centralise base URL, JSON parsing and error handling. Type all response objects. Do not call APIs from deeply nested components directly.

## 10. UX safety language

Use concise, persistent copy:
- “Educational research — not personalised investment advice.”
- “Paper portfolio only — no trades are executed.”
- “Forecasts are uncertain probabilities, not promised outcomes.”
- “Past performance and historical stress tests do not guarantee future results.”

Avoid imperatives such as “Buy now”, “Sell immediately” or “Guaranteed winner”.
