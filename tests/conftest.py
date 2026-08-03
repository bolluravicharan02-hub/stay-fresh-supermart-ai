"""Pytest fixtures for backend tests."""

from fastapi.testclient import TestClient
import pytest

from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    """Provide a test client with application lifespan handling."""
    with TestClient(create_app()) as test_client:
        yield test_client
"""Isolated SQLite fixtures for database-layer tests."""
from collections.abc import Generator
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from app.db.base import Base
import app.models  # noqa: F401
@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Create a fresh SQLite database for each database test."""
    engine=create_engine("sqlite+pysqlite:///:memory:", future=True)
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine, expire_on_commit=False)
    session=factory()
    try: yield session
    finally: session.close(); Base.metadata.drop_all(engine); engine.dispose()
