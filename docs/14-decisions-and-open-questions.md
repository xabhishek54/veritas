# 14 — Architecture Decisions and Open Questions

## 1. Confirmed project facts from supplied challenge brief & Participant Handbook

- Product challenge: autonomous AI research desk ("Signal in the noise").
- Market: anonymised Indian market / NSE companies (`~50` companies, shifted dates, scaled prices).
- Data categories: prices, volumes, filings, results, earnings-call transcripts, macro events, news and social feed.
- Hidden cutoff `T`.
- Sealed evaluation period: 4–8 weeks after `T`.
- De-anonymisation attempt or use of external real-world market data is prohibited (Handbook §4.1).
- Live judging requirement (Handbook §4.1): system must let judges add an item to the feed and re-run an analysis live (`CUSTOM_FEED_ITEM` in Market Shock Lab).
- Submission requirements (Handbook §3 & §4.1): disclose AI coding assistants in `README.md` and include forecast + paper portfolio outputs in the repository (`outputs/`).
- Required capabilities: research, 3+ agents with different views, debate/judge, probability forecast, claim-level citations, manipulation rejection, risk-managed paper portfolio, plain-language explanation and educational guardrails.
- Market Shock categories: real rate hike, fake fraud claim, poisoned document, plus live custom judge feed items.
- Scoring weights: Brier 20%, citation faithfulness 20%, manipulation resistance 20%, portfolio Sharpe/drawdown 15%, explainability/UX 15%, engineering/design/cost 10%.
- Tie-breaker: manipulation resistance.

> **Current Dataset Status:** No official organiser dataset files were supplied locally or on public event links. To verify the full 50-company workflow cleanly without external market data, an explicitly-labelled synthetic 50-company dataset (`synthetic-nse-50-v1`, `is_synthetic: true`, generated deterministically by `app/ingestion/generate_synthetic_dataset.py` into `backend/data/synthetic_nse_50/`) is active. Replace via `python -m app.ingestion.inspect_dataset` + `ingest_dataset` if organiser files arrive later.

## 2. Architecture decisions

| ID | Decision | Reason |
|---|---|---|
| ADR-001 | Modular monolith | Hackathon speed and fewer operational parts |
| ADR-002 | FastAPI backend | Python-native data/ML/agent ecosystem |
| ADR-003 | PostgreSQL primary database | Relational audit trail, JSONB and full-text search |
| ADR-004 | LangGraph workflow | Explicit stateful orchestration and conditional routing |
| ADR-005 | Deterministic Python for calculations | Reproducibility and testability |
| ADR-006 | LLM provider abstraction | Avoid provider lock-in and enable mock mode |
| ADR-007 | React + TypeScript frontend | Fast UI iteration and typed contracts |
| ADR-008 | Async research runs | Avoid long-held HTTP requests |
| ADR-009 | Immutable forecast commitments | Preserve forecast accountability |
| ADR-010 | Paper-only portfolio | No real-money execution or brokerage integration |
| ADR-011 | SQL/full-text retrieval first | Avoid premature vector infrastructure |
| ADR-012 | Central cutoff-aware context service | Prevent temporal leakage across agents |

## 3. Open questions requiring organiser materials

| Question | Why it matters | Required action |
|---|---|---|
| Exact dataset files and formats? | Determines adapters and parsers | Inventory actual files |
| Exact cutoff timestamp and timezone? | Defines eligible information | Read organiser metadata/rules |
| What timestamp determines availability per source? | Prevents look-ahead | Confirm source semantics |
| Exact forecast horizon(s)? | Target and labels | Confirm challenge specification |
| Exact benchmark/index? | Defines outperformance | Confirm official rules |
| Return convention and trading calendar? | Outcome correctness | Confirm official rules |
| How are missing/adjusted prices treated? | Brier labels and portfolio results | Confirm data docs |
| Are sector labels provided? | Sector limits | Inspect dataset |
| Are social author/timestamp metadata provided? | Coordination detection | Inspect dataset |
| Are source trust labels provided? | Source policy | Inspect dataset |
| How are citations scored? | Passage-level citation format | Confirm judge protocol |
| How are shocks delivered at judging? | Live integration needs | Confirm handbook |
| What is the exact deadline and team size? | Roadmap and ownership | Ask team |
| Which LLM APIs/keys are available? | Provider implementation and cost | Verify access |
| Is network access allowed during judging? | Live provider fallback | Confirm event rules |

## 4. Assumptions that must not become facts

- The challenge says “~50” companies; exact count is unknown.
- The dataset may contain CSV, JSON, PDF, XLSX or other formats; actual formats are unknown.
- Company code `A17` is illustrative.
- Example source IDs, passage IDs, probabilities and metric values are illustrative.
- `28` days is an example horizon, not confirmed competition policy.
- The example cutoff in API snippets is a placeholder.
- Sector labels may or may not exist.
- Source trust hierarchy is a proposed policy, not organiser-provided truth.
- A specific LLM provider/model is not confirmed.
- Five days is a suggested planning schedule, not the actual deadline.

## 5. Decision update procedure

When an open question is resolved:
1. Record the source of truth (organiser handbook, dataset README, schema or official communication).
2. Update this document.
3. Update affected contracts and tests.
4. Do not silently change existing forecast target definitions or dataset versions.
5. If the change affects committed forecasts, create a new version rather than rewriting history.

## 6. Change control

Any change to these core behaviours requires an explicit rationale:
- Cutoff and temporal eligibility.
- Forecast target and benchmark.
- Claim verification statuses.
- Agent permissions.
- Portfolio constraints.
- Forecast immutability.
- Sealed outcome boundary.

The implementation agent should surface a conflict rather than resolving it by guesswork.
