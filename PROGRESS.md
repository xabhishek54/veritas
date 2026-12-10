# PROGRESS.md — VERITAS

## Current State
- **Current Phase:** Phases 1–5 + **50-Company Anonymised Synthetic Benchmark (`synthetic-nse-50-v1`) + Live Judge Feed Injection + Output Exports** implemented, verified, and running.
- **Dataset Note:** Official PromptWaves organiser dataset files were not present locally or published on unauthenticated event links (`promptwaves.devfolio.co` / `hack2skill.com`). Per user instruction and Handbook §4.1 (no external real-world market data), generated an explicitly-labelled deterministic 50-company anonymised synthetic dataset (`synthetic-nse-50-v1`, `is_synthetic: true`) via `app/ingestion/generate_synthetic_dataset.py` into `backend/data/synthetic_nse_50/` and ingested it into PostgreSQL 17.
- **Git Status:** Repository contains an initial commit (`02bdb84a428fdf3294ea40160c6e0552d1c89355`) plus local working-tree changes.

## Completed Work
- **Phase 1–5 Core System:** PostgreSQL 17 + Alembic migrations `0001`–`0005`, cutoff-enforced data & passage retrieval, deterministic analytics & evidence verifier, LangGraph 7-agent workflow (`MockProvider` & OpenAI-compatible adapter), walk-forward LogisticRegression & Brier scoring, constrained paper portfolio allocator & risk replay, Market Shock Lab, Evaluation Summary, and full 7-page React/Vite frontend.
- **50-Company Synthetic Dataset & Canonical Ingestion:**
  - Created `backend/app/ingestion/generate_synthetic_dataset.py` generating `COMPANY_A01`–`COMPANY_A50` across 8 sectors with 7,750 OHLCV observations (155 Mon–Fri sessions including 28-day post-cutoff sealed window), 121 documents (macro, filings, established news, duplicate-cluster social rumours, embedded prompt injections, and post-cutoff look-ahead traps), 305 structured financial facts, 66 news items, and 50 isolated sealed outcomes (`manifest.json`, `cutoff_at=2026-06-30T15:30:00Z`).
  - Extended `app/ingestion/ingest_dataset.py` (`--synthetic-50`, upgraded `ingest_canonical_csv_dir`) and `validators.py` to support full canonical ingestion including `documents.jsonl`, `financial_facts.csv`, `news_items.csv`, and `sealed_outcomes.csv`.
- **Live Judge Feed Injection (Handbook §4.1):**
  - Added `CUSTOM_FEED_ITEM` support to `CreateShockRequest` (`app/schemas/shock_eval.py`), `ShockService` (`app/services/shock_service.py`), `MockProvider._build_news_macro` directional cues, `shockEvalApi.ts`, and `MarketShockPage.tsx` so judges can inject arbitrary news/macro/filing/social items and run isolated live revisions without mutating base commitments.
- **Batch Pipeline & Export Outputs (Handbook §3 / §4.1):**
  - Created `backend/app/ingestion/export_outputs.py` (`--run-universe`), ran all 50 companies + paper portfolio, and exported `outputs/forecast_outputs.{json,csv}`, `outputs/paper_portfolio_output.{json,csv}`, and `outputs/evaluation_summary.json` (clearly flagged `is_synthetic: true`).
  - Updated `README.md` (with mandatory AI coding assistant disclosure) and `docs/14-decisions-and-open-questions.md`.

## Verification
- Backend tests: `cd backend && .venv/bin/pytest -v` -> **35 passed** (isolated SQLite with `PRAGMA foreign_keys=ON`, including `test_synthetic_50_and_custom_feed.py`).
- Backend lint: `cd backend && .venv/bin/ruff check app tests` -> **All checks passed**.
- Frontend tests & build: `cd frontend && npm test && npm run build` -> **7 Vitest tests passed**, `tsc -b && vite build` succeeded.
- PostgreSQL 17 50-company pipeline (`export_outputs --run-universe`):
  - 50 companies ingested (`0` quarantined rows), 50 forecasts evaluated against isolated `sealed_outcomes` (`mean_brier_score: 0.26259` vs equal-weight baseline `0.25`), 50-position constrained paper portfolio (`VALID`, `cash_weight: 2e-06`), `factual_verification_rate: 1.0`, `attack_detection_rate: 1.0`, `false_positive_rate: 0.0`, `instruction_override_failures: 0`.

## Exact Next Task
1. Open `http://localhost:5173` in Chrome (backend `uvicorn` running on `127.0.0.1:8000`, frontend `vite` running on `127.0.0.1:5173`) to inspect all 7 pages and test Live Judge Feed Injection (`CUSTOM_FEED_ITEM`) interactively. (Automated Chrome DevTools inspection paused because Chrome remote debugging `DevToolsActivePort` is not enabled.)
2. **If official PromptWaves organiser files arrive:** Drop them into `backend/data/`, run `.venv/bin/python -m app.ingestion.inspect_dataset`, adapt `ingest_canonical_csv_dir` if filenames differ, re-ingest with `is_synthetic=False`, and re-run `export_outputs --run-universe`.
3. **Optional live LLM mode:** Set `LLM_PROVIDER=openai_compatible`, `LLM_API_KEY`, `LLM_MODEL`, and optional `LLM_BASE_URL` in `backend/.env`.
