"""
MySQL database connection and session management using SQLAlchemy + PyMySQL.
"""

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# Create the SQLAlchemy engine connected to local MySQL.
# pool_pre_ping=True ensures stale MySQL connections are automatically refreshed.
engine = create_engine(
    settings.mysql_url,
    pool_pre_ping=True,
    echo=False,
)

# Session factory used to open a fresh DB session per request or background task.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a database session and closes it
    automatically once the request finishes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
