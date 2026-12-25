"""Authentication, JWT token management, and Google ID token verification."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, Optional

import jwt
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from app.core.config import get_settings
from app.core.logging_config import get_logger

logger = get_logger(__name__)


class AuthenticationError(Exception):
    """Raised when token verification or authentication fails."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def hash_token(raw_token: str) -> str:
    """Hash a refresh token using SHA-256 before storing in SQLite."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(user_id: int, email: str, display_name: str) -> str:
    settings = get_settings()
    now = utc_now()
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "name": display_name,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(16),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int) -> tuple[str, str, datetime]:
    """Create a cryptographically strong refresh token returning (raw, hash, expires_at)."""
    settings = get_settings()
    now = utc_now()
    expire = now + timedelta(days=settings.refresh_token_expire_days)
    jti = secrets.token_urlsafe(32)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": jti,
    }
    raw = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return raw, hash_token(raw), expire


def decode_token(token: str, expected_type: str = "access") -> Dict[str, Any]:
    """Decode and validate a JWT access or refresh token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token") from exc

    if payload.get("type") != expected_type:
        raise AuthenticationError(f"Expected {expected_type} token")
    if not payload.get("sub"):
        raise AuthenticationError("Token missing subject claim")
    return payload


GoogleVerifierFn = Callable[[str, str], Dict[str, Any]]


def _default_google_verifier(token: str, client_id: str) -> Dict[str, Any]:
    """Verify a Google ID token against Google's public certificates."""
    request_adapter = google_requests.Request()
    return google_id_token.verify_oauth2_token(token, request_adapter, client_id)


def verify_google_id_token(
    id_token_str: str,
    verifier: Optional[GoogleVerifierFn] = None,
) -> Dict[str, Any]:
    """
    Validate a Google ID token and return normalized profile claims:
    {sub, email, email_verified, name, picture}.

    The optional `verifier` parameter is strictly for dependency injection in
    automated tests (never exposed as a production route parameter).
    """
    settings = get_settings()
    if not id_token_str or len(id_token_str.strip()) < 10:
        raise AuthenticationError("Missing or malformed Google ID token")

    client_id = settings.google_web_client_id.strip()
    if not verifier and (not client_id or client_id.startswith("YOUR_GOOGLE_WEB_CLIENT_ID")):
        raise AuthenticationError(
            "GOOGLE_WEB_CLIENT_ID is not configured on the backend. "
            "See docs/GOOGLE_LOGIN_SETUP.md."
        )

    fn = verifier or _default_google_verifier
    try:
        claims = fn(id_token_str.strip(), client_id)
    except Exception as exc:
        logger.warning("Google ID token verification failed: %s", exc)
        raise AuthenticationError("Invalid Google ID token") from exc

    if not claims or not claims.get("sub") or not claims.get("email"):
        raise AuthenticationError("Google token missing required identity claims")

    if not claims.get("email_verified", False):
        raise AuthenticationError("Google email address is not verified")

    return {
        "sub": str(claims["sub"]),
        "email": str(claims["email"]).lower().strip(),
        "email_verified": bool(claims.get("email_verified", False)),
        "name": str(claims.get("name") or claims["email"].split("@")[0]).strip(),
        "picture": str(claims.get("picture") or "").strip() or None,
    }
