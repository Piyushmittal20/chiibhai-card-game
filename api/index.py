"""Vercel Python Serverless entrypoint for CHII BHAI FastAPI backend."""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("VERCEL", "1")
os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/chiibhai.db")

from app.database.database import engine  # noqa: E402
from app.database.migrations.runner import run_migrations  # noqa: E402
from app.main import app  # noqa: E402

run_migrations(engine)
