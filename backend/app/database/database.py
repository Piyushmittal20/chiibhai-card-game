"""Database configuration, SQLite WAL setup, and session management."""

from __future__ import annotations

import os
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class for all CHII BHAI ORM models."""


def _resolve_database_url(database_url: str | None = None) -> str:
    url = database_url or get_settings().database_url
    # Vercel serverless filesystem is read-only except /tmp
    if os.environ.get("VERCEL") and url == "sqlite:///./chiibhai.db":
        return "sqlite:////tmp/chiibhai.db"
    return url


def _configure_sqlite(dbapi_connection, _connection_record) -> None:
    """Enable WAL mode, foreign keys, and busy timeout for SQLite reliability."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
    except Exception:
        # In-memory SQLite does not support WAL mode
        pass
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def create_db_engine(database_url: str | None = None) -> Engine:
    url = _resolve_database_url(database_url)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=connect_args, future=True)
    if url.startswith("sqlite"):
        event.listen(engine, "connect", _configure_sqlite)
    return engine


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
