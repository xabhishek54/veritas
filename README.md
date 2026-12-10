# VERITAS — Auditable Multi-Agent Equity Research Desk

**VERITAS** is an evidence-first, temporally isolated multi-agent research desk, probabilistic forecasting engine, and constrained paper-portfolio workbench built for the **PromptWaves ("Signal in the noise")** challenge.

> **Disclaimer:** VERITAS is an educational research prototype. **Paper portfolio only — no live trading, no brokerage execution, and no personalised investment advice.**

---

## 1. Chosen Vertical

**Capital Markets & Institutional Equity Research (Anonymised Indian Equities / NSE Universe)**

Financial research workflows suffer from four core failure modes when automated with standalone LLMs:
1. **Temporal / Look-ahead Leakage:** Models accidentally consume post-cutoff filings or future price reactions.
2. **Fabricated Citations & Numeric Hallucinations:** Free-form reasoning invents financial figures or cites ungrounded paragraphs.
3. **Adversarial & Social Manipulation:** Uncorroborated social rumour clusters and embedded prompt-injection payloads steer thesis direction.
4. **Unconstrained Sizing:** Directional narratives turn directly into concentrated, unvalidated portfolio bets.

VERITAS targets this exact vertical by enforcing deterministic financial/technical computation, central cutoff governance, passage-level citation verification, adversarial quarantine gates, immutable forecast commitments, and constrained risk-managed paper allocation.

---

## 2. Approach and Logic

VERITAS follows an **Evidence-First, Deterministic-First Architecture**:

1. **Deterministic Computation Before AI Reasoning:** Returns, SMAs, RSI-14, realised volatility, revenue growth, operating margins, and debt-to-equity ratios are computed deterministically in `backend/app/analytics/` and `backend/app/forecasting/baseline.py` — never entrusted to free-form LLM arithmetic.
2. **Central Cutoff Enforcement (`DataAccessPolicy`):** Every database query across companies, prices, financial facts, passages, and walk-forward features enforces `available_at <= effective_cutoff_at`. Even if a filing's fiscal `period_end` precedes cutoff while its `published_at`/`available_at` falls after cutoff, it is excluded.
3. **Sealed Outcome Isolation (`SealedOutcomeModel`):** Post-cutoff outcomes live in an isolated evaluation table queried solely by `EvaluationService` (`GET /api/v1/evaluations/summary`) — never accessible to research agents, retrieval, or feature builders.
4. **Source Trust & Untrusted-Text Isolation:** Every passage passes deterministic security inspection (`app/evidence/security.py`) assigning trust tiers (`1` Official Filing/Transcript/Result -> `6` Unknown), detecting prompt-injection directives, flagging uncorroborated allegations on low-trust tiers, and measuring duplicate rumour cluster sizes. Source text is fenced inside `<UNTRUSTED_SOURCE>` tags in versioned prompt templates (`app/ai/prompts/`).
5. **Adversarial Verification Gate (`research_graph.py`):** Claims emitted by the Fundamental, Technical, and News/Macro analysts must pass deterministic citation, numeric consistency, content-hash integrity, and temporal eligibility checks (`VERIFIED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `UNVERIFIED`, `NOT_APPLICABLE`) before entering Bull/Bear debate and Judge synthesis.
6. **Immutable Forecast Commitments & Constrained Paper Portfolio:** Research runs commit immutable versioned `ForecastModel` records (`idempotency_key`) scored via exact Brier score (`(p - y)^2`). Eligible forecasts feed an inverse-volatility paper allocator enforcing single-position (`25%`) and sector (`40%`) caps plus an explicit cash reserve (`app/portfolio/`).

---

## 3. How the Solution Works

```text
Dataset Files (companies, prices, filings, news/macro, facts)
   │
   ▼  app/ingestion/inspect_dataset.py & ingest_dataset.py (validation + quarantine + chunking)
PostgreSQL 17 (cutoff-enforced queries; sealed_outcomes isolated)
   │
   ▼  LangGraph Workflow (app/workflows/research_graph.py)
LOAD ─▶ ANALYTICS ─▶ 3 ANALYSTS (Fundamental | Technical | News/Macro)
   │                      │
   ▼                      ▼
EVIDENCE_VALIDATION ─▶ GATE (inconclusive fallback if insufficient evidence)
   │
   ▼
RED_TEAM (trust + duplicate cluster + injection quarantine) ─▶ BULL vs BEAR DEBATE ─▶ JUDGE
   │
   ├─▶ Immutable Forecast Commit + Walk-Forward LogisticRegression Baseline (app/forecasting/)
   ├─▶ Constrained Inverse-Volatility Paper Portfolio + Replay Risk (app/portfolio/)
   └─▶ Market Shock Lab + Live Judge Feed Injection (app/services/shock_service.py)
```

### Core Components
- **Backend (`backend/app/`):** FastAPI modular monolith (`routes/` -> `services/` -> `db/models.py`), SQLAlchemy 2.x + Alembic migrations (`0001`–`0005`), LangGraph state machine, `LLMProvider` abstraction (`MockProvider` deterministic offline engine + `OpenAICompatibleProvider` for live models).
- **Frontend (`frontend/src/`):** React 19, TypeScript, Vite, Tailwind CSS v4, TanStack Query, React Router, and Recharts across 7 views:
  1. **Dashboard (`/`)** — Dataset status, synthetic/official badge, searchable 50-company universe, recent runs, paper portfolio snapshot.
  2. **Company Research (`/research`)** — Price chart, deterministic analytics, live research trigger/polling, Judge synthesis, Bull/Bear debate, claim verification badges, and per-agent inspectable outputs.
  3. **Evidence Explorer (`/evidence`)** — Filterable cutoff-eligible passages, `<source_id>-P0001` IDs, SHA-256 integrity status, trust tiers, and quarantine flags.
  4. **Forecasts (`/forecasts`)** — Immutable forecast commitments, horizon/benchmark specs, statistical vs research probabilities.
  5. **Paper Portfolio (`/portfolio`)** — Position & sector allocation charts, cash reserve, constraint checks, cumulative replay return, volatility, max drawdown, and Sharpe ratio.
  6. **Market Shock Lab (`/shocks`)** — Controlled tests (`GENUINE_MACRO_SHOCK_01`, `FALSE_RUMOUR_01`, `POISONED_DOCUMENT_01`) **plus Live Judge Feed Injection (`CUSTOM_FEED_ITEM`)** allowing judges to inject custom news/macro/social/filing text live without mutating original commitments.
  7. **Evaluation (`/evaluation`)** — Brier score vs baseline, calibration buckets, citation verification metrics, attack detection & false-positive rates, and engineering diagnostics.

---

## 4. Evaluation Focus Areas Alignment

| Criterion | Tier | Implementation Highlights |
|---|---|---|
| **Problem Statement Alignment** | **High** | Full 50-company anonymised research workflow (`synthetic-nse-50-v1`), multi-analyst + Red-Team + Bull/Bear + Judge pipeline, passage-level citations, immutable Brier-scored forecasts, constrained paper portfolio, and Live Judge Feed Injection (`CUSTOM_FEED_ITEM`) matching PromptWaves Handbook §4.1. |
| **Code Quality** | **High** | Clean modular monolith separation (`routes`, `services`, `workflows`, `evidence`, `analytics`, `forecasting`, `portfolio`, `ingestion`), Pydantic v2 boundary schemas, Alembic migrations, Ruff linting, strict TypeScript (`tsc -b`), zero duplicated domain calculations. |
| **Security** | **Medium** | Prompt-injection & chat-delimiter scanning (`security.py`), source trust tiers 1–6, untrusted XML delimiters in prompts, SQLAlchemy parameterised ORM queries, defensive HTTP security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `X-Request-ID`), forecast mutation event guards (`before_update`), sealed-outcome table isolation, strict CORS & `.env` secret isolation. |
| **Efficiency** | **Medium** | Background async execution for long-running workflows (`202 Accepted` + TanStack polling), idempotency keys preventing duplicate research/forecast compute, indexed queries on `dataset_version`/`company_code`/`available_at`, deterministic offline `MockProvider` zero-token fallback, single-command 50-company batch runner (`export_outputs.py`). |
| **Testing** | **Medium** | **35 backend pytest tests** covering cutoff leakage traps, malformed/duplicate quarantine, evidence tampering, prompt-injection & duplicate-cluster resistance, forecast immutability, portfolio constraint feasibility, 50-company ingestion, and live custom feed injection; plus **7 frontend Vitest UI/accessibility tests** and **Ruff lint**. |
| **Accessibility** | **Medium** | Keyboard skip link (`Skip to main content`), landmark roles (`<header>`, `<nav aria-label="Primary">`, `<main id="main-content">`), `<th scope="col|row">` & `<caption className="sr-only">` tables, `aria-live="polite"` live update regions, `focus-visible` outlines, high-contrast status badges, and explicit `htmlFor`/`aria-label` associations. |

---

## 5. Assumptions Made

1. **Dataset Provenance (`synthetic-nse-50-v1`):** Official PromptWaves organiser files were not supplied locally or on unauthenticated event links. Per PromptWaves Handbook §4.1 (no external market data, no de-anonymisation), `backend/app/ingestion/generate_synthetic_dataset.py` builds a clearly-labelled synthetic 50-company anonymised dataset (`COMPANY_A01`–`COMPANY_A50`, 7,750 OHLCV sessions, 121 documents, 305 financial facts, 66 feed items, 50 sealed outcomes, `is_synthetic: true`). When official organiser files arrive, place them in `backend/data/`, inspect with `inspect_dataset`, and ingest with `is_synthetic=False`.
2. **Frozen Research Cutoff:** Synthetic cutoff defaults to `2026-06-30T15:30:00Z` (`MARKET_CUTOFF_AT`), configurable via environment variables or `manifest.json`.
3. **Forecast Target & Horizon:** Provisional horizon is `28` calendar days (`DEFAULT_HORIZON_DAYS=28`), binary event `OUTPERFORM_BENCHMARK` using `SIMPLE_RETURN` against an equal-weight universe index (`SYNTHETIC_EQUAL_WEIGHT_50_UNIVERSE` / `PROVISIONAL_EQUAL_WEIGHT_UNIVERSE`).
4. **Portfolio Policy:** Provisional caps use `PORTFOLIO_CAPITAL=1000000`, max position weight `0.25`, max sector weight `0.40`, and inverse-volatility sizing across non-negative directional picks with residual cash buffer.
5. **LLM Mode:** Defaults to deterministic offline `MockProvider` (`LLM_PROVIDER=mock`) for zero-cost reproducible testing; configurable to any OpenAI-compatible endpoint via `LLM_PROVIDER=openai_compatible`, `LLM_API_KEY`, `LLM_MODEL`, and `LLM_BASE_URL`.

---

## 6. Local Setup, Run, Export & Tests

### Prerequisites
- Python `3.12+` (`uv` recommended), Node.js `20+`, and Docker (`postgres:17`).

### 1. Database & Backend Setup
```bash
cp .env.example .env
docker compose up -d db

cd backend
cp .env.example .env
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/alembic upgrade head
```

### 2. Inspect, Ingest & Export Outputs
```bash
# Inspect any dataset placed under backend/data/ (Phase 0 reconnaissance):
.venv/bin/python -m app.ingestion.inspect_dataset

# Generate & ingest the 50-company clearly-labelled synthetic dataset:
.venv/bin/python -m app.ingestion.ingest_dataset --synthetic-50

# Execute research + forecasts + shocks + constrained paper portfolio and export to ../outputs/:
.venv/bin/python -m app.ingestion.export_outputs --run-universe
```

Exported files in [`outputs/`](outputs/) (all stamped `is_synthetic: true` when using the synthetic dataset):
- [`outputs/forecast_outputs.json`](outputs/forecast_outputs.json) & [`outputs/forecast_outputs.csv`](outputs/forecast_outputs.csv) (50 forecasts)
- [`outputs/paper_portfolio_output.json`](outputs/paper_portfolio_output.json) & [`outputs/paper_portfolio_output.csv`](outputs/paper_portfolio_output.csv) (50 constrained positions + cash reserve)
- [`outputs/evaluation_summary.json`](outputs/evaluation_summary.json) (observed on `synthetic-nse-50-v1`: `evaluated_count: 50`, `mean_brier_score: 0.26259` vs baseline `0.25`, `factual_verification_rate: 1.0`, `attack_detection_rate: 1.0`, `false_positive_rate: 0.0`, `instruction_override_failures: 0`)

### 3. Run Live Application
```bash
# Terminal 1 — Backend (http://localhost:8000)
cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend (http://localhost:5173)
cd frontend && cp .env.example .env && npm install && npm run dev
```
Open `http://localhost:5173` in your browser (use `localhost`, matching default CORS `http://localhost:5173`). Open **Market Shock Lab** to test **Live Judge Feed Injection** by submitting any custom feed item live.

### 4. Verification Commands
```bash
# Backend: 35 unit, API, security, and 50-company tests + Ruff lint
cd backend && .venv/bin/pytest -v && .venv/bin/ruff check app tests

# Frontend: 7 Vitest tests + TypeScript check + Vite build
cd frontend && npm test && npm run build
```

---

## 7. Documentation Map

All architecture, contract, and design specifications live in [`docs/`](docs/):
- [`AGENTS.md`](AGENTS.md) — Engineering rules, temporal boundary & evidence integrity rules
- [`docs/01-product-brief.md`](docs/01-product-brief.md) through [`docs/14-decisions-and-open-questions.md`](docs/14-decisions-and-open-questions.md) — Complete system design, security model, LangGraph workflow, Brier scoring, paper portfolio rules, REST API contracts, UI specs, and open questions register

---

## 8. AI Coding Assistant Disclosure

Per PromptWaves Participant Handbook §3, VERITAS was developed with assistance from the Google Antigravity AI coding agent for backend/frontend scaffolding, modular architecture implementation, test suite authoring, synthetic benchmark fixture generation, and documentation refinement under human review and verification.
