# PROGRESS.md — VERITAS

## Current State
- **Current Phase:** Phase 1 (Day 1 Foundation & Vertical Slice) complete; ready for Phase 0 Dataset Reconnaissance or Phase 2 Evidence/Analytics scaffolding.
- **Active Blocker (Phase 0):** Organiser dataset files, official competition handbook, cutoff date (`MARKET_CUTOFF_AT`), forecast horizon/benchmark conventions, and LLM API credentials are not yet present in the repository. Final dataset adapters and competition-specific target rules cannot be hardcoded until Phase 0 reconnaissance is complete.
- **Git Status:** Repository is not yet initialised as a Git repository.

## Completed Work
- Inspected repository layout and read all specification documents (`AGENTS.md`, `README.md`, `docs/01` through `docs/14`).
- Created root continuity and config files: `IMPLEMENTATION_PLAN.md`, `PROGRESS.md`, `.env.example`, `docker-compose.yml`, updated `.gitignore` (preserving `.md` files), and documented local setup in `README.md`.
- Started PostgreSQL 17 (`veritas-db-1` via `docker compose up -d db`) and ran Alembic migration `0001_initial_schema` (`dataset_manifests`, `companies`, `price_observations`, `ingestion_quarantine`).
- Implemented FastAPI backend (`backend/app/`):
  - `app/core/config.py`, `app/core/errors.py` (standard `{error: {code, message, request_id}}` envelope), `app/core/logging.py`.
  - `app/ingestion/inspect_dataset.py` (Phase 0 recursive dataset inventory & SHA-256 inspector).
  - `app/ingestion/validators.py` & `app/ingestion/ingest_dataset.py` (canonical company/price validation, quarantine logging, and clearly-labelled `--synthetic-demo` fixture loader).
  - `app/services/context_policy.py` & `app/services/company_service.py` (central cutoff-aware data access policy).
  - `app/api/routes/health.py`, `dataset.py`, `companies.py`.
- Implemented React + TypeScript + Vite + Tailwind CSS v4 frontend (`frontend/src/`):
  - `AppShell`, `DisclaimerBanner`, `DatasetStatusBanner`, `DashboardPage`, `CompanyResearchPage` (search/selector, coverage metrics, Recharts cutoff-enforced price chart), and honest upcoming-phase views (`PlaceholderStagePage`).

## Verification
- Backend tests: `cd backend && .venv/bin/pytest -v` -> **10 passed** (isolated SQLite test DB + validator/inspector unit tests).
- Backend lint: `cd backend && .venv/bin/ruff check app tests` -> **All checks passed**.
- Database migration & seed: `.venv/bin/alembic upgrade head` and `.venv/bin/python -m app.ingestion.ingest_dataset --synthetic-demo` -> **2 synthetic companies, 96 rows persisted (45 pre-cutoff + 3 post-cutoff per company)**.
- Live FastAPI + PostgreSQL HTTP check: verified `GET /health`, `GET /api/v1/dataset/status`, `GET /api/v1/companies`, and `GET /api/v1/companies/SYNTH_A01` (confirmed 45 eligible prices returned and 3 post-cutoff prices excluded).
- Frontend tests & build: `cd frontend && npm test && npm run build` -> **2 Vitest tests passed**, `tsc -b && vite build` succeeded.
- Note: Interactive browser rendering of the Vite frontend was not run in a live browser session yet.

## Exact Next Task
1. **If organiser dataset is available:** Place dataset files in `backend/data/`, run `.venv/bin/python -m app.ingestion.inspect_dataset`, and record confirmed schemas, cutoff, benchmark, and horizon rules in `docs/14-decisions-and-open-questions.md` (Phase 0).
2. **If continuing implementation prior to dataset drop:** Begin Phase 2 (Day 2) — add `source_documents`, `source_passages` (stable `<source_id>-P0001` IDs and content hashes), `financial_facts`, `news_items`, deterministic analytics (`app/analytics/`), and passage-level Evidence Explorer API/UI.
