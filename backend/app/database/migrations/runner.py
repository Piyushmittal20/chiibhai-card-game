"""Lightweight idempotent SQLite migrations for CHII BHAI."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.core.logging_config import get_logger
from app.database.database import Base

logger = get_logger(__name__)

CURRENT_SCHEMA_VERSION = 1


def run_migrations(target_engine: Engine) -> None:
    """
    Create all tables and record the applied schema version.

    Uses SQLAlchemy metadata creation paired with a `schema_migrations` version
    tracking table so upgrades are deterministic and idempotent. For future
    column-level migrations, Alembic configuration is also provided in
    `backend/alembic.ini` and `app/database/migrations/`.
    """
    # Ensure all models are imported before creating metadata
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=target_engine)

    with target_engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    description TEXT NOT NULL,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        )
        existing = conn.execute(
            text("SELECT version FROM schema_migrations WHERE version = :v"),
            {"v": CURRENT_SCHEMA_VERSION},
        ).fetchone()
        if not existing:
            conn.execute(
                text(
                    "INSERT INTO schema_migrations (version, description) "
                    "VALUES (:v, :d)"
                ),
                {
                    "v": CURRENT_SCHEMA_VERSION,
                    "d": "Initial CHII BHAI Court Piece schema",
                },
            )
            logger.info("Applied database migration v%d", CURRENT_SCHEMA_VERSION)
