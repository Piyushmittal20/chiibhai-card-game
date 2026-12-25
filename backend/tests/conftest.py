"""Shared pytest fixtures for CHII BHAI backend test suite."""

from __future__ import annotations

import os
import tempfile
from typing import Dict

import pytest
from fastapi.testclient import TestClient

# Point DATABASE_URL at an isolated temporary SQLite file before importing app modules
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["JWT_SECRET_KEY"] = "pytest-super-secret-signing-key-for-chii-bhai-tests-123456"
os.environ["GOOGLE_WEB_CLIENT_ID"] = "test-web-client-id.apps.googleusercontent.com"
os.environ["BOT_MOVE_DELAY_SECONDS"] = "0"
os.environ["VOTE_TIMEOUT_SECONDS"] = "0"
os.environ["RATE_LIMIT_ENABLED"] = "false"

from app.api.deps import get_google_verifier  # noqa: E402
from app.core.rate_limit import rate_limiter  # noqa: E402
from app.database.database import Base, SessionLocal, engine  # noqa: E402
from app.database.migrations.runner import run_migrations  # noqa: E402
from app.main import app  # noqa: E402

# Valid mock Google tokens strictly for automated pytest verification
FAKE_GOOGLE_USERS: Dict[str, Dict[str, object]] = {
    "valid-token-alice-12345": {
        "sub": "google-sub-alice",
        "email": "alice@example.com",
        "email_verified": True,
        "name": "Alice Sharma",
        "picture": "https://example.com/alice.png",
    },
    "valid-token-bob-123456": {
        "sub": "google-sub-bob",
        "email": "bob@example.com",
        "email_verified": True,
        "name": "Bob Verma",
        "picture": "https://example.com/bob.png",
    },
    "valid-token-carol-12345": {
        "sub": "google-sub-carol",
        "email": "carol@example.com",
        "email_verified": True,
        "name": "Carol Patel",
        "picture": "https://example.com/carol.png",
    },
    "valid-token-dave-123456": {
        "sub": "google-sub-dave",
        "email": "dave@example.com",
        "email_verified": True,
        "name": "Dave Singh",
        "picture": "https://example.com/dave.png",
    },
    "valid-token-eve-1234567": {
        "sub": "google-sub-eve",
        "email": "eve@example.com",
        "email_verified": True,
        "name": "Eve Nair",
        "picture": "https://example.com/eve.png",
    },
    "unverified-token-123456": {
        "sub": "google-sub-unverified",
        "email": "unverified@example.com",
        "email_verified": False,
        "name": "Unverified User",
    },
}


def fake_google_verifier(token: str, _client_id: str) -> Dict[str, object]:
    if token not in FAKE_GOOGLE_USERS:
        raise ValueError("Invalid mock Google token")
    return FAKE_GOOGLE_USERS[token]


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    run_migrations(engine)
    rate_limiter.reset()
    yield


@pytest.fixture
def client():
    app.dependency_overrides[get_google_verifier] = lambda: fake_google_verifier
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def login_user(client: TestClient, id_token: str) -> Dict:
    res = client.post("/api/v1/auth/google", json={"id_token": id_token})
    assert res.status_code == 200, res.text
    return res.json()


def auth_headers(access_token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}
