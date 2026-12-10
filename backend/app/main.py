"""FastAPI application entry point."""

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    companies,
    dataset,
    evaluations,
    forecasts,
    health,
    portfolio,
    research,
    shocks,
    sources,
)
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.db.session import get_session_factory
from app.services.research_service import mark_stale_runs_interrupted


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    if settings.app_env != "test":
        try:
            with get_session_factory(settings.database_url)() as db:
                mark_stale_runs_interrupted(db)
        except Exception:
            # Database may not be migrated yet during CLI/tooling imports.
            pass
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="VERITAS Research Desk API",
        version="0.1.0",
        description=(
            "Auditable, evidence-first multi-agent equity research desk (paper portfolio only)."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def attach_request_id(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(dataset.router)
    app.include_router(companies.router)
    app.include_router(sources.router)
    app.include_router(research.router)
    app.include_router(forecasts.router)
    app.include_router(portfolio.router)
    app.include_router(shocks.router)
    app.include_router(evaluations.router)

    return app


app = create_app()
