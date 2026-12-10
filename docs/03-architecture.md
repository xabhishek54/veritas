# 03 — System Architecture

## 1. Architecture style

Use a **modular monolith**:
- One FastAPI backend process.
- One PostgreSQL database.
- One React frontend.
- LangGraph orchestrates research stages inside the backend.
- External LLM API is accessed through a provider adapter.
- Optional vector retrieval remains inside PostgreSQL through pgvector, only if needed.

Do not split this into microservices for the hackathon.

## 2. Logical architecture

```mermaid
flowchart TD
    DS[Frozen anonymised dataset] --> ING[Ingestion adapters]
    ING --> NORM[Canonical data models]
    NORM --> DB[(PostgreSQL)]
    DB --> CTX[Cutoff-aware context service]
    CTX --> ANA[Deterministic analytics]
    CTX --> DOC[Document retrieval]
    ANA --> WF[LangGraph research workflow]
    DOC --> WF
    WF --> FA[Fundamental analyst]
    WF --> TA[Technical analyst]
    WF --> NA[News and macro analyst]
    FA --> EV[Evidence verifier]
    TA --> EV
    NA --> EV
    EV --> RT[Red-team assessment]
    RT --> DEB[Bull and bear debate]
    DEB --> J[Judge / thesis]
    J --> FC[Forecast commitment]
    FC --> PE[Paper portfolio and risk]
    PE --> DB
    WF --> DB
    DB --> API[FastAPI REST API]
    API --> UI[React research desk]
    OUT[Sealed outcomes] -. evaluation boundary only .-> EVAL[Evaluation service]
    DB --> EVAL
```

## 3. Runtime components

### Frontend
React application for company discovery, research run initiation, status, reports, evidence, forecasts, paper portfolio, shocks and evaluation.

### API layer
FastAPI exposes typed REST endpoints. Route handlers validate input and delegate to services. They must not contain agent prompts, portfolio logic or raw SQL.

### Application services
- `ResearchService`: creates run, dispatches workflow, tracks status and persists outputs.
- `CompanyService`: company and price queries.
- `EvidenceService`: passage retrieval and claim validation.
- `ForecastService`: immutable forecast commitment and evaluation.
- `PortfolioService`: allocation and risk checks.
- `ShockService`: controlled shock scenarios and linked re-runs.

### Ingestion
Format-specific adapters convert organiser files to canonical internal models. The actual adapter mapping is dataset-dependent and must follow inspection.

### Analytics
Pure Python functions calculate financial ratios, technical indicators, returns, volatility, correlation and benchmark-relative features. Every function should be unit-testable without an LLM.

### AI workflow
LangGraph runs typed nodes. LLMs interpret evidence and generate structured analysis; Python validates data, sources, probabilities and constraints.

### Persistence
PostgreSQL stores source records, passages, research runs, agent outputs, claims, claim-evidence links, forecasts, portfolio positions and audit events.

## 4. End-to-end data flow

1. Ingestion scans source files and creates a dataset manifest.
2. Adapters parse files and map fields to canonical schemas.
3. Validators reject or quarantine malformed records.
4. Data and source provenance are persisted.
5. A user selects an anonymised company and requests research.
6. API creates a `QUEUED` research run and returns its ID.
7. A background execution mechanism starts the LangGraph workflow.
8. Context service retrieves only records eligible by cutoff.
9. Deterministic analytics compute metrics.
10. Analysts generate structured perspectives.
11. Evidence verifier checks claim references and support.
12. Red-team checks suspicious inputs and prompt-injection attempts.
13. Bull and bear agents challenge the thesis.
14. Judge produces a synthesis and forecast inputs.
15. Forecast service validates and commits an immutable probability.
16. Portfolio service creates and independently validates paper allocations.
17. Report and audit events are persisted.
18. Frontend polls run status and retrieves report details.

## 5. Asynchronous execution

For a hackathon MVP, use FastAPI background tasks only if the deployment is a single process and runs are short. A more reliable option is a lightweight database-backed job table and a separate worker process using the same application code. Do not add Redis/Celery unless concurrent workload or reliability requires it.

Minimum run lifecycle:
`QUEUED -> RUNNING -> VALIDATING -> COMPLETED | COMPLETED_WITH_WARNINGS | FAILED`

Persist each stage transition. On process restart, mark stale in-progress runs as interrupted and provide a retry path that does not duplicate forecast commitments.

## 6. Suggested backend package boundaries

```text
app/
  api/                 # HTTP routing and dependency wiring
  core/                # settings, logging, errors, security
  db/                  # SQLAlchemy models, session, repositories
  schemas/              # Pydantic request/response/domain contracts
  ingestion/            # raw file adapters and validators
  documents/            # extraction, chunking, retrieval
  analytics/            # deterministic calculations
  evidence/             # provenance and claim support verification
  ai/
    providers/          # LLM adapter implementations
    agents/             # specialised agent functions
    prompts/            # versioned prompt templates
  workflows/            # LangGraph state, nodes and graph
  forecasting/          # features, model, calibration, commitment
  portfolio/            # allocation, constraints, stress
  services/             # use-case orchestration
```

## 7. Dependency direction

- API -> services -> repositories/domain modules.
- Workflows -> services, agents, analytics and evidence.
- Agents receive structured context and return typed objects.
- Analytics and risk modules must not depend on the LLM.
- Repositories own database access.
- Frontend depends only on public API contracts.
- No module may bypass the central cutoff-aware context service for research data.

## 8. Architecture diagram: deployment

```mermaid
flowchart LR
    B[Browser] -->|HTTPS / JSON| FE[Static React frontend]
    FE -->|REST| API[FastAPI application]
    API --> WORKER[Research workflow runner]
    API --> DB[(PostgreSQL)]
    WORKER --> DB
    WORKER --> LLM[Configured LLM provider]
    INGEST[CLI ingestion job] --> DB
    EVAL[Evaluation CLI/service] --> DB
    EVAL --> OUT[Authorised outcome data]
```

The frontend must never connect directly to PostgreSQL or the LLM provider.
