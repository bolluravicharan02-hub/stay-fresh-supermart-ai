"""Database engine, session factory, transactions, and FastAPI dependency."""
from __future__ import annotations
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from app.core.config import get_settings
def _engine_options(database_url: str) -> dict[str, object]:
    """Return safe engine options compatible with SQLite and PostgreSQL."""
    if database_url.startswith("sqlite"): return {"connect_args": {"check_same_thread": False}}
    return {"pool_pre_ping": True, "pool_recycle": 1800}
settings=get_settings()
engine: Engine = create_engine(settings.database_url, echo=settings.database_echo, future=True, **_engine_options(settings.database_url))
SessionLocal=sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)
def get_db_session() -> Generator[Session, None, None]:
    """Yield a request-scoped session and roll back any uncommitted failure."""
    session=SessionLocal()
    try: yield session
    except Exception: session.rollback(); raise
    finally: session.close()
@contextmanager
def transaction_scope(session: Session | None = None) -> Iterator[Session]:
    """Yield a transaction-owned session; commit on success and roll back on error."""
    owns_session=session is None; active_session=session or SessionLocal()
    try:
        with (active_session.begin_nested() if active_session.in_transaction() else active_session.begin()): yield active_session
    except Exception:
        active_session.rollback(); raise
    finally:
        if owns_session: active_session.close()
def rollback_safely(session: Session) -> None:
    """Roll back an active transaction without masking the caller's original error."""
    if session.in_transaction(): session.rollback()
def dispose_engine() -> None:
    """Release database connection-pool resources during application shutdown."""
    engine.dispose()
