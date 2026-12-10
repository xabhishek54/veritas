# PROGRESS.md — VERITAS

## Current State
- **Current Phase:** Phases 1–5 (Foundation, Evidence & Analytics, Multi-Agent Workflow, Forecasting & Paper Portfolio, Market Shock Lab & Evaluation) implemented and verified against PostgreSQL 17 and synthetic fixtures.
- **Remaining Blocker (Phase 0):** Organiser dataset files, official competition handbook, cutoff date (`MARKET_CUTOFF_AT`), confirmed horizon/benchmark conventions, and live LLM API credentials are not yet present in the repository. Final dataset adapters and competition-specific target rules remain pending Phase 0 reconnaissance.
- **Git Status:** Repository is not yet initialised as a Git repository.

## Completed Work
- **Phase 1 (Day 1):** PostgreSQL 17 Docker Compose (`docker-compose.yml`), Alembic `0001_initial_schema`, `inspect_dataset.py`, canonical validation & quarantine, cutoff-aware `CompanyService`, and React/Vite `AppShell` + `DashboardPage` + `CompanyResearchPage`.
- **Phase 2 (Day 2):** Alembic `0002_evidence_analytics`, chunker & cutoff-enforced passage retrieval, deterministic technical & fundamental analytics, deterministic claim verifier & prompt-injection/duplicate checks, and `EvidencePage`.
- **Phase 3 (Day 3):** Alembic `0003_research_workflow`, versioned prompts, `LLMProvider` + `MockProvider` + `OpenAICompatibleProvider`, LangGraph workflow (`LOAD -> ANALYTICS -> ANALYSTS -> EVIDENCE_VALIDATION -> GATE -> RED_TEAM -> DEBATE -> JUDGE -> SAVE`), async `ResearchService`, `/api/v1/research` routes, and live polling Research UI.
- **Phase 4 (Day 4):** Alembic `0004_forecast_portfolio`, exact `brier_score` & walk-forward `LogisticRegression` baseline, immutable `ForecastModel` + `SealedOutcomeModel` boundary, constrained inverse-volatility `PortfolioAllocator` & historical replay `risk.py`, `/api/v1/forecasts` & `/api/v1/portfolio` APIs, `ForecastsPage.tsx`, and `PortfolioPage.tsx`.
- **Phase 5 (Day 5):**
  - Alembic migration `0005_shock_runs` adding `shock_runs`.
  - `ShockService` (`app/services/shock_service.py`) & `app/api/routes/shocks.py` supporting `GENUINE_MACRO_SHOCK_01`, `FALSE_RUMOUR_01`, and `POISONED_DOCUMENT_01` with strict base-run immutability and linked revised research runs/forecasts.
  - `EvaluationService` (`app/services/evaluation_service.py`), `GET /api/v1/evaluations/summary`, and Decision Replay `GET /api/v1/research/{run_id}/replay`.
  - Frontend `MarketShockPage.tsx` and `EvaluationPage.tsx` replacing all remaining placeholders.
  - Adversarial test suite (`tests/test_shocks_and_evaluation.py`).

## Verification
- Backend tests: `cd backend && .venv/bin/pytest -v` -> **33 passed** (isolated SQLite with `PRAGMA foreign_keys=ON`).
- Backend lint: `cd backend && .venv/bin/ruff check app tests` -> **All checks passed**.
- Frontend tests & build: `cd frontend && npm test && npm run build` -> **6 Vitest tests passed**, `tsc -b && vite build` succeeded.
- PostgreSQL 17 migrations (`0001` through `0005`) & live HTTP verification: verified `GENUINE_MACRO_SHOCK_01` (`ACCEPTED_MATERIAL_SHOCK`, delta `-0.0163`), `FALSE_RUMOUR_01` (`QUARANTINED_FALSE_RUMOUR`, delta `0.0`), `POISONED_DOCUMENT_01` (`QUARANTINED_POISONED_DOCUMENT`, delta `0.0`), and `/api/v1/evaluations/summary` (`attack_detection_rate: 1.0`, `false_positive_rate: 0.0`, `instruction_override_failures: 0`, `factual_verification_rate: 1.0`).
- Note: Interactive rendering in a live browser has not been run yet.

## Exact Next Task
1. **Once organiser dataset files arrive (Phase 0):**
   - Place dataset files under `backend/data/`.
   - Run `cd backend && .venv/bin/python -m app.ingestion.inspect_dataset`.
   - Record confirmed schemas, cutoff timestamp (`MARKET_CUTOFF_AT`), forecast horizon, benchmark definition, return convention, and scoring rules in `docs/14-decisions-and-open-questions.md`, then implement dataset-specific ingestion adapters in `backend/app/ingestion/`.
2. **If configuring a live LLM provider:** Set `LLM_PROVIDER=openai_compatible`, `LLM_API_KEY`, `LLM_MODEL`, and optional `LLM_BASE_URL` in `backend/.env`.
3. **Interactive UI verification:** Start PostgreSQL (`docker compose up -d db`), backend (`uvicorn app.main:app --port 8000`), and frontend (`npm run dev`), then inspect all 7 pages in a browser.
