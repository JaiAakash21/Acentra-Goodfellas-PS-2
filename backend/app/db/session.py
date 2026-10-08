import logging
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from backend.app.config import settings

logger = logging.getLogger(__name__)

# Configure database engine
db_url = settings.DATABASE_URL
if db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

connect_args = {}
if db_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

try:
    engine = create_engine(
        db_url,
        connect_args=connect_args,
        pool_pre_ping=True
    )
    # Verify connectivity
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    logger.info("[CareBridge DB] Connected to primary database successfully.")
except Exception as e:
    logger.warning(
        f"[CareBridge DB] Unable to connect to primary database ({e}). "
        "Falling back to local SQLite 'carebridge.db' for local development."
    )
    db_url = "sqlite:///./carebridge.db"
    engine = create_engine(
        db_url,
        connect_args={"check_same_thread": False}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency for obtaining database sessions per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
