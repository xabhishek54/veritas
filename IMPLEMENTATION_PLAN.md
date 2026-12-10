# IMPLEMENTATION_PLAN.md — VERITAS

Ordered implementation plan derived from [`AGENTS.md`](AGENTS.md) and [`docs/`](docs/).

## Phase 0 — Dataset Reconnaissance & Synthetic 50-Company Benchmark
- [x] Check local machine and public hackathon links for official PromptWaves organiser dataset (confirmed unavailable publicly; recorded in `docs/14-decisions-and-open-questions.md`).
- [x] Build deterministic 50-company anonymised clearly-labelled synthetic dataset (`app/ingestion/generate_synthetic_dataset.py` -> `backend/data/synthetic_nse_50/`, `synthetic-nse-50-v1`, `is_synthetic: true`, no external market data).
- [x] Run `python -m app.ingestion.inspect_dataset ./data/synthetic_nse_50` and extend canonical CSV/JSONL ingestion (`ingest_canonical_csv_dir`) for companies, prices, documents, facts, news, and sealed outcomes.
- [x] Document provisional cutoff (`2026-06-30T15:30:00Z`), 28-day horizon, and PromptWaves Handbook §3/§4.1 requirements in `docs/14-decisions-and-open-questions.md`.
- [ ] Re-run `inspect_dataset` and add official adapters if organiser dataset drop is supplied later.

## Phase 1 — Foundation & Vertical Slice (Day 1)
- [x] Create root continuity files (`IMPLEMENTATION_PLAN.md`, `PROGRESS.md`, `.env.example`, `docker-compose.yml`, `.gitignore`).
- [x] Initialise `backend/` modular monolith (FastAPI, Pydantic settings, SQLAlchemy 2.x, Alembic, PostgreSQL).
- [x] Implement initial database migration (`dataset_manifests`, `companies`, `price_observations`, `ingestion_quarantine`).
- [x] Implement `GET /health` endpoint with database connectivity check and standard error envelope.
- [x] Implement dataset reconnaissance tool (`app/ingestion/inspect_dataset.py`), canonical schemas, validation rules, and a deterministic synthetic fixture loader (explicitly labelled synthetic) for local vertical-slice testing.
- [x] Implement cutoff-aware `CompanyService` and `GET /api/v1/companies`, `GET /api/v1/companies/{company_code}`, `GET /api/v1/companies/{company_code}/prices`, `GET /api/v1/dataset/status`.
- [x] Initialise `frontend/` (React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query).
- [x] Build `AppShell`, `DisclaimerBanner`, `DatasetStatusBanner`, `DashboardPage`, and `CompanyResearchPage` (company list + coverage + price chart).
- [x] Add backend unit/API tests and frontend tests.

## Phase 2 — Evidence, Documents & Analytics (Day 2)
- [ ] Build final canonical ingestion adapters for actual organiser dataset files (after Phase 0).
- [x] Persist `source_documents`, `source_passages` (stable `<source_id>-P0001` IDs, content hashes), `financial_facts`, and `news_items` (migration `0002_evidence_analytics` + synthetic fixture expansion).
- [x] Enforce central `DataAccessPolicy` / cutoff-aware context service across all queries and keep sealed outcomes isolated.
- [x] Implement deterministic financial and technical analytics (`app/analytics/`) with source-window and version metadata.
- [x] Implement deterministic evidence verification and manipulation/prompt-injection checks (`app/evidence/`).
- [x] Implement `GET /api/v1/companies/{company_code}/analytics`, `GET /api/v1/sources/passages`, `GET /api/v1/sources/{source_id}/passages/{passage_id}`, and Evidence Explorer UI.

## Phase 3 — Multi-Agent Research Workflow & Security (Day 3)
- [x] Implement `LLMProvider` interface, `MockProvider` deterministic fixture adapter, and OpenAI-compatible provider adapter.
- [x] Create versioned prompt templates (`app/ai/prompts/`) with untrusted-source isolation delimiters.
- [x] Implement Fundamental, Technical, and News/Macro analysts (`AnalystOutput`).
- [x] Implement deterministic Evidence Verifier (`VERIFIED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `UNVERIFIED`, `NOT_APPLICABLE`).
- [x] Implement Red-Team assessment (duplicate/rumour quarantine, contradiction checks, prompt-injection resistance).
- [x] Implement Bull/Bear debate and Judge synthesis (`JudgeOutput`) in LangGraph (`QUEUED -> RUNNING -> VALIDATING -> COMPLETED | COMPLETED_WITH_WARNINGS | FAILED`).
- [x] Implement `POST /api/v1/research`, `GET /api/v1/research`, `GET /api/v1/research/{run_id}`, `GET /api/v1/research/{run_id}/report`, `GET /api/v1/research/{run_id}/evidence`, `GET /api/v1/research/{run_id}/agents` and frontend UI integration.

## Phase 4 — Forecasting & Paper Portfolio (Day 4)
- [ ] Confirm official forecast target, horizon, and benchmark convention (provisional configurable defaults active pending Phase 0).
- [x] Implement walk-forward feature builder and scikit-learn baseline model (strictly pre-cutoff) (`app/forecasting/baseline.py`).
- [x] Implement exact `brier_score` and calibration metrics (`app/forecasting/metrics.py`).
- [x] Implement immutable forecast commitments with idempotency key `(research_run_id, forecast_type, horizon_days, forecast_version)` and versioned revisions (`app/services/forecast_service.py`, `ForecastModel` update guard, `SealedOutcomeModel` evaluation boundary).
- [x] Implement paper portfolio engine (inverse-volatility baseline, position & sector caps, explicit cash, independent constraint validation, historical replay risk & stress metrics) (`app/portfolio/`, `app/services/portfolio_service.py`).
- [x] Implement Forecast and Paper Portfolio API endpoints and UI pages (`ForecastsPage.tsx`, `PortfolioPage.tsx`).

## Phase 5 — Market Shock Lab, Evaluation & Demo Readiness (Day 5)
- [x] Implement Market Shock Lab (`GET /api/v1/shocks/scenarios`, `POST /api/v1/shocks`, `GET /api/v1/shocks`, `GET /api/v1/shocks/{shock_run_id}`) with controlled scenarios: genuine macro shock, false rumour, poisoned document (linked revision, original unchanged) (`app/services/shock_service.py`).
- [x] Implement evaluation summary & decision replay services (`GET /api/v1/evaluations/summary`, `GET /api/v1/research/{run_id}/replay`) behind sealed-outcome boundary (`app/services/evaluation_service.py`).
- [x] Implement `MarketShockPage.tsx` and `EvaluationPage.tsx` (`frontend/src/pages/`).
- [x] Run full unit, integration, adversarial, and end-to-end test suite (33 backend pytest tests, ruff lint, 6 frontend Vitest tests, Vite build, live PostgreSQL API checks).
- [x] Implement **Live Judge Feed Injection** (`CUSTOM_FEED_ITEM`) in Market Shock Lab + batch runner & JSON/CSV export CLI (`app/ingestion/export_outputs.py` -> `outputs/`) + README AI coding assistant disclosure (Handbook §3/§4.1).
- [ ] Swap in official organiser dataset files & optional live LLM key if supplied during judging.
