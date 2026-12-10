# IMPLEMENTATION_PLAN.md — VERITAS

Ordered implementation plan derived from [`AGENTS.md`](AGENTS.md) and [`docs/`](docs/).

## Phase 0 — Dataset Reconnaissance (Blocked on Organiser Files)
- [ ] Obtain organiser dataset files and official competition handbook/rules.
- [ ] Run `python -m app.ingestion.inspect_dataset` to inventory files, checksums, formats, columns, and sample rows.
- [ ] Confirm cutoff timestamp (`MARKET_CUTOFF_AT`) and source-level availability timestamp semantics.
- [ ] Confirm forecast horizon(s), benchmark/index definition, return convention, and trading calendar.
- [ ] Confirm scoring rules (citation format, shocks delivery, evaluation protocol).
- [ ] Record all resolved findings in `docs/14-decisions-and-open-questions.md`.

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
- [ ] Persist `source_documents`, `source_passages` (stable `<source_id>-P0001` IDs, content hashes), `financial_facts`, and `news_items`.
- [ ] Enforce central `DataAccessPolicy` / cutoff-aware context service across all queries and keep sealed outcomes isolated.
- [ ] Implement deterministic financial and technical analytics (`app/analytics/`) with source-window and version metadata.
- [ ] Implement `GET /api/v1/sources/{source_id}/passages/{passage_id}` and evidence explorer UI.

## Phase 3 — Multi-Agent Research Workflow & Security (Day 3)
- [ ] Implement `LLMProvider` interface, `MockProvider` deterministic fixture adapter, and real provider adapter.
- [ ] Create versioned prompt templates (`app/ai/prompts/`) with untrusted-source isolation delimiters.
- [ ] Implement Fundamental, Technical, and News/Macro analysts (`AnalystOutput`).
- [ ] Implement deterministic + LLM-assisted Evidence Verifier (`VERIFIED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `UNVERIFIED`, `NOT_APPLICABLE`).
- [ ] Implement Red-Team assessment (duplicate/rumour quarantine, contradiction checks, prompt-injection resistance).
- [ ] Implement Bull/Bear debate and Judge synthesis (`JudgeOutput`) in LangGraph (`QUEUED -> RUNNING -> VALIDATING -> COMPLETED | COMPLETED_WITH_WARNINGS | FAILED`).
- [ ] Implement `POST /api/v1/research`, `GET /api/v1/research/{run_id}`, `GET /api/v1/research/{run_id}/report`, `GET /api/v1/research/{run_id}/evidence`, `GET /api/v1/research/{run_id}/agents`.

## Phase 4 — Forecasting & Paper Portfolio (Day 4)
- [ ] Confirm official forecast target, horizon, and benchmark convention.
- [ ] Implement walk-forward feature builder and scikit-learn baseline model (strictly pre-cutoff).
- [ ] Implement exact `brier_score` and calibration metrics.
- [ ] Implement immutable forecast commitments with idempotency key `(research_run_id, forecast_type, horizon_days, forecast_version)`.
- [ ] Implement paper portfolio engine (inverse-volatility / equal-weight baseline, position & sector caps, explicit cash, independent constraint validation, risk & stress metrics).
- [ ] Implement Forecast and Paper Portfolio API endpoints and UI pages.

## Phase 5 — Market Shock Lab, Evaluation & Demo Readiness (Day 5)
- [ ] Implement Market Shock Lab (`POST /api/v1/shocks`, `GET /api/v1/shocks/{shock_run_id}`) with controlled scenarios: genuine macro shock, false rumour, poisoned document (linked revision, original unchanged).
- [ ] Implement evaluation service (`GET /api/v1/evaluations/summary`) behind sealed-outcome boundary.
- [ ] Run full unit, integration, adversarial, and end-to-end test suite.
- [ ] Finalise README setup/demo instructions and verify clean-start 5-minute demo flow.
