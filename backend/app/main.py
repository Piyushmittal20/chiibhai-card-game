"""Main FastAPI entry point for chii-bhai-backend."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, games, rooms, stats, teams, users, ws
from app.core.config import get_settings
from app.core.logging_config import get_logger, setup_logging
from app.database.database import engine
from app.database.migrations.runner import run_migrations

settings = get_settings()
setup_logging(debug=settings.debug)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Starting %s (%s)", settings.app_name, settings.app_env)
    run_migrations(engine)
    if settings.is_production and settings.jwt_secret_key.startswith("dev-only-"):
        raise RuntimeError(
            "JWT_SECRET_KEY must be set to a secure random value in production!"
        )
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title="CHII BHAI – Court Piece Multiplayer API",
    description=(
        "Server-authoritative backend for the CHII BHAI native Android "
        "multiplayer Court Piece card game. Includes Google Sign-In, "
        "flexible team lobbies, AI bots (Easy/Medium/Hard), real-time "
        "WebSockets, multi-round sessions, and SQLite persistence."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.api_v1_prefix
app.include_router(auth.router, prefix=prefix)
app.include_router(users.router, prefix=prefix)
app.include_router(rooms.router, prefix=prefix)
app.include_router(teams.router, prefix=prefix)
app.include_router(games.router, prefix=prefix)
app.include_router(stats.router, prefix=prefix)
app.include_router(ws.router)


@app.get("/", tags=["Health"])
def root() -> dict:
    return {
        "service": settings.app_name,
        "brand": "CHII BHAI",
        "game": "Court Piece",
        "status": "online",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check() -> dict:
    return {"status": "healthy", "service": settings.app_name}
