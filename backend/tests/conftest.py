"""Pytest fixtures for isolated backend tests."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db
from app.ingestion.ingest_dataset import build_synthetic_demo_rows, ingest_canonical_rows
from app.main import create_app


@pytest.fixture()
def test_db_url(tmp_path: Path) -> str:
    """Return isolated SQLite database URL per test."""
    db_file = tmp_path / "test_veritas.db"
    return f"sqlite:///{db_file}"


@pytest.fixture()
def test_session_factory(test_db_url: str) -> sessionmaker[Session]:
    """Create schema and return sessionmaker for isolated SQLite test DB."""
    engine = create_engine(test_db_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _conn_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    try:
        yield factory
    finally:
        engine.dispose()


@pytest.fixture()
def test_db_session(
    test_session_factory: sessionmaker[Session],
) -> Generator[Session, None, None]:
    """Yield an isolated SQLAlchemy session per test function."""
    session = test_session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def seeded_client(
    test_db_session: Session, test_db_url: str
) -> Generator[TestClient, None, None]:
    """FastAPI TestClient backed by an isolated synthetic-fixture DB."""
    cutoff_at, companies, prices, docs, facts, news = build_synthetic_demo_rows()
    ingest_canonical_rows(
        test_db_session,
        dataset_version="test-synthetic-v1",
        cutoff_at=cutoff_at,
        company_rows=companies,
        price_rows=prices,
        document_rows=docs,
        financial_fact_rows=facts,
        news_rows=news,
        is_synthetic=True,
        source_label="pytest_fixture",
    )

    test_settings = Settings(
        app_env="test",
        database_url=test_db_url,
        llm_provider="mock",
        dataset_version="test-synthetic-v1",
        market_cutoff_at=cutoff_at,
    )

    app = create_app()
    app.dependency_overrides[get_db] = lambda: test_db_session
    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(app) as client:
        yield client
