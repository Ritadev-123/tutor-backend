from collections.abc import Generator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


class DatabaseManager:
    """Manages SQLAlchemy engine, session lifecycle, and health checks."""

    def __init__(self, database_url: str) -> None:
        self.engine: Engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
        )
        self.session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

    def get_session(self) -> Generator[Session, None, None]:
        """Yield a database session and close it after use."""
        db = self.session_factory()
        try:
            yield db
        finally:
            db.close()

    def check_connection(self) -> tuple[bool, str | None]:
        """Verify database connectivity with a lightweight SELECT 1 query."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True, None
        except Exception as exc:
            return False, str(exc)

    def dispose(self) -> None:
        """Dispose all pooled database connections."""
        self.engine.dispose()


db_manager = DatabaseManager(settings.DATABASE_URL)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency wrapper around DatabaseManager.get_session."""
    yield from db_manager.get_session()
