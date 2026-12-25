"""Vercel Python Serverless entrypoint for CHII BHAI FastAPI backend."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Add backend/ to sys.path so `from app...` imports resolve cleanly on Vercel
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("VERCEL", "1")

from app.database.database import engine  # noqa: E402
from app.database.migrations.runner import run_migrations  # noqa: E402
from app.main import app  # noqa: E402

# Ensure SQLite schema exists in /tmp on serverless cold start
run_migrations(engine)
