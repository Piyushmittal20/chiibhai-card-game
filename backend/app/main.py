"""Main FastAPI entry point for chii-bhai-backend."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse

STATIC_INDEX = Path(__file__).resolve().parent / "static" / "index.html"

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


@app.get("/", response_class=HTMLResponse, tags=["Web App"], include_in_schema=False)
@app.get("/play", response_class=HTMLResponse, tags=["Web App"], include_in_schema=False)
def web_app() -> FileResponse:
    return FileResponse(STATIC_INDEX, media_type="text/html")


@app.get("/api/status", tags=["Health"])
def api_status() -> dict:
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


@app.get("/privacy", response_class=HTMLResponse, tags=["Legal"], include_in_schema=False)
def privacy_policy() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CHII BHAI – Privacy Policy</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    body { font-family: "Inter", ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; -webkit-font-smoothing: antialiased; background: #062A22; color: #FFF9ED; margin: 0; padding: 32px 20px; line-height: 1.6; }
    .card { max-width: 720px; margin: 0 auto; background: #0B392D; border: 1px solid #E4BD70; border-radius: 16px; padding: 28px; }
    h1, h2 { color: #E4BD70; }
    a { color: #E4BD70; }
  </style>
</head>
<body>
  <div class="card">
    <h1>CHII BHAI – Privacy Policy</h1>
    <p><strong>Effective Date:</strong> December 25, 2026</p>
    <p>CHII BHAI is a multiplayer Court Piece card game. We respect your privacy and collect only the minimum information required to let you play with friends.</p>
    <h2>Information We Collect</h2>
    <ul>
      <li>Google account identifier and email address solely for secure authentication. We do <strong>not</strong> pull or store your Google name or profile photo URL.</li>
      <li>A custom player nickname that you choose yourself after signing in.</li>
      <li>Gameplay statistics (games played, rounds won, tricks won, win percentage) and match history.</li>
    </ul>
    <h2>How We Use It</h2>
    <p>Your information is used strictly for authentication, showing your player name and avatar at the game table, tracking scores/leaderboards, and maintaining your login session. We never sell or share your personal data with third parties or advertisers.</p>
    <h2>Data Deletion &amp; Contact</h2>
    <p>To request deletion of your account data, contact the developer email listed on the Google OAuth consent screen.</p>
  </div>
</body>
</html>"""
