# VERITAS — AI Research Desk

This repository contains the implementation specification for **VERITAS**, an auditable, multi-agent research desk for an anonymised Indian-equities dataset.

## Start here

1. Read [`AGENTS.md`](AGENTS.md) first. It is the master instruction file for AI coding agents.
2. Read [`docs/01-product-brief.md`](docs/01-product-brief.md) and [`docs/02-requirements.md`](docs/02-requirements.md).
3. Follow the architecture and data contracts before implementing agents:
   - [`docs/03-architecture.md`](docs/03-architecture.md)
   - [`docs/05-data-and-ingestion.md`](docs/05-data-and-ingestion.md)
   - [`docs/06-evidence-and-security.md`](docs/06-evidence-and-security.md)
4. Implement in the order specified in [`docs/13-roadmap-deployment-demo.md`](docs/13-roadmap-deployment-demo.md).

## Documentation map

| File | Purpose |
|---|---|
| `AGENTS.md` | Master coding-agent instructions and implementation rules |
| `docs/01-product-brief.md` | Vision, problem, users, differentiators and scope |
| `docs/02-requirements.md` | Functional and non-functional requirements and acceptance criteria |
| `docs/03-architecture.md` | System boundaries, components, data flow and architecture diagrams |
| `docs/04-technology-stack.md` | Recommended stack, dependencies and rationale |
| `docs/05-data-and-ingestion.md` | Dataset inspection, normalisation, cutoff enforcement and document ingestion |
| `docs/06-evidence-and-security.md` | Evidence ledger, claim verification, source trust and prompt-injection defence |
| `docs/07-agent-workflow.md` | Agent responsibilities, schemas, LangGraph workflow and prompts |
| `docs/08-forecasting-and-evaluation.md` | Forecast target, time-aware modelling, calibration and Brier score |
| `docs/09-portfolio-and-risk.md` | Paper portfolio construction, constraints, stress testing and metrics |
| `docs/10-api-contracts.md` | REST endpoints and request/response contracts |
| `docs/11-frontend-and-ux.md` | Pages, components, state management and interaction patterns |
| `docs/12-testing-and-quality.md` | Test strategy, adversarial tests and measurable quality gates |
| `docs/13-roadmap-deployment-demo.md` | Implementation sequence, team split, local setup, deployment and demo |
| `docs/14-decisions-and-open-questions.md` | Fixed decisions, assumptions, unresolved dataset-specific questions |

## Important source-of-truth rule

The competition handout describes an anonymised, frozen market dataset with roughly 50 NSE companies, historical prices/volumes, filings, results, earnings-call transcripts, macro events, news/social posts and sealed 4–8 week outcomes. Exact file names, columns, formats, cutoff date, benchmark definition and scoring implementation have **not** been supplied in the project brief available to create this package. The coding agent must inspect the actual dataset and competition rules before implementing dataset adapters or final scoring. Never invent those details.

## Package contents

The docs define an implementable architecture, but they are not a substitute for the actual competition dataset, credentials, or official judging instructions. All illustrative company codes, IDs, numbers and payload values are examples only.

## Local Setup & Run (Current Vertical Slice)

### 1. Start PostgreSQL
```bash
cp .env.example .env
docker compose up -d db
```

### 2. Backend setup, migrations & synthetic vertical slice
```bash
cd backend
cp .env.example .env
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/alembic upgrade head

# Phase 0 reconnaissance (once organiser dataset is placed in backend/data/):
.venv/bin/python -m app.ingestion.inspect_dataset

# Or load explicitly-labelled synthetic fixture data for Day 1 verification:
.venv/bin/python -m app.ingestion.ingest_dataset --synthetic-demo

# Start FastAPI
.venv/bin/uvicorn app.main:app --reload --port 8000
```

### 3. Frontend setup & run
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` to access Dashboard, Company Research, Evidence Explorer, Forecasts, Paper Portfolio, Market Shock Lab, and Evaluation.

### 4. Tests & quality checks
```bash
# Backend (33 unit, API, and adversarial tests + Ruff lint)
cd backend && .venv/bin/pytest -v && .venv/bin/ruff check app tests

# Frontend (Vitest + TypeScript + Vite production build)
cd frontend && npm test && npm run build
```
