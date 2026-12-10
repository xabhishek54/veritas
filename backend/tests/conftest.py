"""Pytest fixtures for isolated backend tests."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db
from app.ingestion.ingest_dataset import build_synthetic_demo_rows, ingest_canonical_rows
from app.main import create_app


@pytest.fixture()
def test_db_session(tmp_path: Path) -> Generator[Session, None, None]:
    """Create a fresh SQLite database per test function."""
    db_file = tmp_path / "test_veritas.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def seeded_client(test_db_session: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient backed by an isolated synthetic-fixture DB."""
    cutoff_at, companies, prices = build_synthetic_demo_rows()
    ingest_canonical_rows(
        test_db_session,
        dataset_version="test-synthetic-v1",
        cutoff_at=cutoff_at,
        company_rows=companies,
        price_rows=prices,
        is_synthetic=True,
        source_label="pytest_fixture",
    )

    test_settings = Settings(
        app_env="test",
        database_url="sqlite:///unused",
        llm_provider="mock",
        dataset_version="test-synthetic-v1",
        market_cutoff_at=cutoff_at,
    )

    app = create_app()
    app.dependency_overrides[get_db] = lambda: test_db_session
    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(app) as client:
        yield client
