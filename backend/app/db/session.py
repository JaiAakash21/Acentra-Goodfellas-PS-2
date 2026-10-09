"""MySQL engine/session management. There is no non-MySQL code path."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import ConfigurationError, get_settings

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        settings = get_settings()
        if not settings.database_url:
            raise ConfigurationError(
                "DATABASE_URL is not configured. CareBridge requires MySQL."
            )
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_recycle=settings.db_pool_recycle,
            future=True,
            connect_args={"charset": "utf8mb4"},
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(), autoflush=False, autocommit=False, expire_on_commit=False
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: one session per request, always closed."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Transactional scope for scripts and background work."""
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def verify_mysql_connection() -> dict[str, str]:
    """Used by /health/ready and by startup checks."""
    with get_engine().connect() as conn:
        version = conn.execute(text("SELECT VERSION()")).scalar_one()
        engine_default = conn.execute(
            text("SELECT @@default_storage_engine")
        ).scalar_one()
        database = conn.execute(text("SELECT DATABASE()")).scalar_one()
    if not str(version).lower().startswith(("8.", "9.")) and "mariadb" not in str(version).lower():
        # Informational only; we still refuse non-MySQL URLs at config time.
        pass
    return {
        "server_version": str(version),
        "default_storage_engine": str(engine_default),
        "database": str(database),
    }


def reset_engine_for_tests() -> None:
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None
