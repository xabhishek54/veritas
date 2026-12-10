# 04 — Technology Stack and Dependencies

## 1. Recommended stack

| Layer | Technology | Reason |
|---|---|---|
| Frontend | React + TypeScript + Vite | Fast iteration, typed UI |
| Styling | Tailwind CSS | Rapid consistent styling |
| UI primitives | shadcn/ui + Radix primitives | Accessible reusable components |
| Routing | React Router | Page navigation |
| Server state | TanStack Query | Caching, polling, retries |
| Charts | Recharts | Price, calibration and allocation charts |
| Forms | React Hook Form + Zod | Typed validation |
| Backend | Python + FastAPI | Strong data/ML ecosystem and typed APIs |
| Validation | Pydantic | Runtime contracts |
| ORM | SQLAlchemy 2.x | Relational persistence |
| Migrations | Alembic | Versioned schema changes |
| Database | PostgreSQL | Relational data, JSONB, full-text search |
| Optional vector | pgvector | Embedding search in same database |
| Orchestration | LangGraph | Explicit stateful agent graph |
| LLM abstraction | Small provider adapter around official SDK | Provider flexibility |
| Data | pandas + NumPy | Tabular processing |
| ML | scikit-learn | Logistic regression and calibration |
| Optimisation | SciPy | Constrained allocation |
| PDF | pypdf, if PDFs exist | PDF text extraction |
| Tests | pytest, HTTPX, Vitest, Testing Library | Backend and frontend tests |
| Quality | Ruff, mypy/pyright optional, ESLint | Static quality |
| Local DB | Docker Compose | Reproducible PostgreSQL |

## 2. Backend dependency groups

Core:
- `fastapi`
- `uvicorn[standard]`
- `pydantic`
- `pydantic-settings`
- `sqlalchemy`
- `psycopg[binary]`
- `alembic`
- `httpx`
- `pandas`
- `numpy`
- `scipy`
- `scikit-learn`
- `langgraph`
- `langchain-core`
- `pytest`
- `ruff`

Conditional:
- `pypdf` for PDF inputs.
- `python-docx` for DOCX inputs.
- `python-multipart` for upload endpoints.
- `pgvector` and provider-specific embedding client only if semantic search is justified.

Pin tested versions in `uv.lock`, `poetry.lock` or a generated requirements lock file. Avoid floating production dependencies.

## 3. Frontend dependencies

Core:
- `react`
- `react-dom`
- `typescript`
- `vite`
- `react-router-dom`
- `@tanstack/react-query`
- `recharts`
- `lucide-react`
- `zod`
- `react-hook-form`
- `sonner`
- `tailwindcss`
- `@tailwindcss/vite`

Use shadcn/ui components as copied project source where appropriate. Do not add a large component library if the needed primitives are already present.

## 4. LLM provider adapter

Define an internal interface; do not let individual agents instantiate provider SDK clients.

```python
from typing import Protocol, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

class LLMProvider(Protocol):
    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[T],
        model: str | None = None,
        temperature: float = 0.0,
    ) -> T:
        ...
```

Implement:
- `MockProvider`: deterministic fixture outputs for tests and demos.
- One real provider adapter using the provider's official SDK and supported structured-output mechanism.
- Additional providers only if the team has verified credentials and SDK support.

Provider selection must be configuration-driven. Record provider/model/prompt version with every output. Do not claim a provider or model is available until the team verifies access and current documentation.

## 5. Model-call budget

Avoid one call per paragraph or claim. A reasonable initial run:
- One fundamental analyst call.
- One technical analyst call.
- One news/macro analyst call.
- One red-team call.
- One bull call and one bear call, or one structured debate call.
- One judge call.

This is a planning budget, not a fixed requirement. Merge or reduce calls if cost/latency is too high, but preserve independent perspectives and explicit adversarial review.

Cache outputs by research run and input snapshot. Never reuse cached results across different cutoff dates or dataset versions.

## 6. Local development

Python:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

Database:
```bash
docker compose up -d db
```

Use the project-specific commands in the root README once scripts are implemented.

## 7. Hardware and cost guidance

The development laptop is a Dell Latitude-class machine with an Intel i5-1335U, integrated graphics and 8 GB RAM (from previously supplied environment context). Do not make local LLM inference or large-model training a prerequisite. Use:
- A remote LLM API only if available and budgeted.
- Mock mode for development and deterministic demo.
- Small CPU-friendly scikit-learn models.
- PostgreSQL only, with optional pgvector later.
- One backend process and a lightweight worker.

Do not add Kubernetes, Kafka, Redis, vector-database infrastructure, or microservices without a demonstrated need.
