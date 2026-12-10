# 13 — Roadmap, Local Setup, Deployment and Demo

## 1. Implementation order

The exact deadline and team size are not specified. The five-day plan below is a suggested compressed schedule, not a confirmed competition calendar.

### Phase 0 — Dataset reconnaissance (first)
- Obtain organiser files and rules.
- Inventory files and formats.
- Confirm cutoff and time semantics.
- Confirm benchmark/return/horizon conventions.
- Confirm scoring details.
- Record findings in `docs/14-decisions-and-open-questions.md`.

Do not build final adapters before this phase.

### Day 1 — Foundation and vertical slice
- Create monorepo.
- Initialise FastAPI and React/Vite.
- Start PostgreSQL.
- Create initial migrations.
- Implement health endpoint.
- Import one company and price series.
- Display company list and basic data coverage.

Exit: frontend successfully reads imported company data from API.

### Day 2 — Evidence and analytics
- Complete canonical adapters for actual supplied files.
- Import relevant documents/news.
- Create stable source and passage IDs.
- Implement cutoff-aware context service.
- Implement price/fundamental calculations.
- Add evidence explorer endpoint and UI.

Exit: a company report can link to exact stored source passages.

### Day 3 — Agent workflow
- Implement provider interface and MockProvider.
- Implement fundamental, technical and news/macro agents.
- Implement evidence verifier.
- Implement red-team assessment.
- Implement bull/bear and judge.
- Persist workflow stages and outputs.

Exit: one company produces a structured evidence-linked research report.

### Day 4 — Forecast and portfolio
- Confirm target definition.
- Build walk-forward dataset and baseline.
- Implement Brier calculation.
- Commit immutable forecast.
- Implement equal-weight/inverse-volatility portfolio baseline.
- Enforce position/sector constraints.
- Add risk metrics.

Exit: research run creates forecast and validated paper portfolio.

### Day 5 — Adversarial testing and demo
- Add genuine-shock, false-rumour and poisoned-document fixtures.
- Run test suite.
- Fix workflow failure states.
- Finish key UI states.
- Add deterministic demo data/run.
- Record backup demo.
- Freeze dependency versions and setup instructions.

Exit: fresh startup and complete five-minute demo work reliably.

## 2. Suggested team split

For four people:
- Member A: backend, database, ingestion and API.
- Member B: AI workflow, prompts, evidence verification and red-team.
- Member C: frontend, UI/UX and charts.
- Member D: forecasting, portfolio, evaluation, integration and QA.

For three people:
- A: backend/data/database.
- B: AI/forecast/portfolio.
- C: frontend/integration/testing.

For two people:
- A: backend, data and AI workflow.
- B: frontend, testing and demo.
- Keep forecasting and portfolio baseline deliberately simple.

Agree API schemas early. Each owner should develop against shared fixtures and contracts.

## 3. Local prerequisites

- Python version compatible with pinned dependencies.
- Node.js LTS.
- npm.
- PostgreSQL (or Docker Compose for PostgreSQL).
- Git.
- Optional Docker.

## 4. Suggested repository structure

```text
veritas/
  AGENTS.md
  README.md
  backend/
    app/
    migrations/
    tests/
    scripts/
    data/                 # ignored from Git if organiser data is restricted
    pyproject.toml
    .env.example
  frontend/
    src/
    package.json
    .env.example
  docs/
  docker-compose.yml
  .gitignore
```

## 5. Environment variables

Backend `.env.example`:
```env
APP_ENV=development
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/veritas
LLM_PROVIDER=mock
LLM_API_KEY=
LLM_MODEL=
DATASET_PATH=./data
DATASET_VERSION=
MARKET_CUTOFF_AT=
FRONTEND_ORIGINS=http://localhost:5173
LOG_LEVEL=INFO
```

Frontend `.env.example`:
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

Never commit real API keys, passwords or organiser-restricted dataset files.

## 6. Local setup outline

Backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Database:
```bash
docker compose up -d db
```

Migrations:
```bash
alembic upgrade head
```

Ingestion:
```bash
python -m app.ingestion.inspect_dataset
python -m app.ingestion.ingest_dataset
```

Run API:
```bash
uvicorn app.main:app --reload --port 8000
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

The exact script entry points should be created to match the final package layout. Keep commands consistent in the root README.

## 7. Docker Compose database service

```yaml
services:
  db:
    image: postgres:17
    environment:
      POSTGRES_DB: veritas
      POSTGRES_USER: veritas
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    ports:
      - "5432:5432"
    volumes:
      - veritas_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U veritas -d veritas"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  veritas_data:
```

Use a root `.env` for `DB_PASSWORD`, excluded from Git. For local-only development, bind the database port to localhost if supported by the chosen environment.

## 8. Deployment

Simple deployment:
- React frontend as static assets.
- FastAPI backend as one application service.
- One PostgreSQL database.
- One worker process if asynchronous jobs require it.
- LLM provider called only from backend.

Do not expose database publicly. Configure CORS narrowly. Use HTTPS and secret environment variables. Verify the deployment provider's current pricing, limits and data policy before selecting it; no paid service is mandated by this architecture.

## 9. Demo reliability

Prepare:
1. A successful precomputed research run.
2. A live or deterministic false-rumour scenario.
3. A poisoned-document fixture.
4. A mock provider fallback.
5. A backup screen recording.
6. A local copy of the UI and dataset fixtures permitted for judging.

Clearly label cached/mock outputs. Do not present precomputed output as live inference.

## 10. Five-minute demo script

| Time | Show | Point proven |
|---|---|---|
| 0:00–0:40 | Problem and dashboard | Why evidence-first research matters |
| 0:40–1:25 | Select anonymised company and start/open research | Frozen data and research workflow |
| 1:25–2:10 | Agent perspectives, bull/bear and passage-level evidence | Multi-agent reasoning and citations |
| 2:10–3:10 | Inject false rumour | Quarantine and manipulation resistance |
| 3:10–4:00 | Forecast commitment and probability | Accountability and calibration design |
| 4:00–4:35 | Paper portfolio and constraints | Risk discipline |
| 4:35–5:00 | Evaluation dashboard and limitations | Measurable engineering |

The genuine rate-hike scenario can replace or supplement the false-rumour segment if judges specifically request it.

## 11. Demo checklist

- Database starts.
- Backend health is green.
- Frontend loads.
- Dataset version and cutoff are visible.
- Selected company exists.
- Research report is complete.
- Evidence passage opens.
- Forecast event and horizon are visible.
- Portfolio constraints are visible.
- False rumour is quarantined.
- Poisoned instruction is ignored.
- No real trades are possible.
- Backup recording is accessible.
