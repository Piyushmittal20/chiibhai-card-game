"""FastAPI shared dependencies (authentication, DB, Google verifier hook)."""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import AuthenticationError, GoogleVerifierFn, decode_token
from app.database.database import get_db
from app.models.user import User
from app.services.room_service import RoomServiceError


def get_google_verifier() -> Optional[GoogleVerifierFn]:
    """
    Production returns None (uses real Google certificate verification).
    Automated pytest suites may override this dependency via app.dependency_overrides.
    """
    return None


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_token(token, expected_type="access")
        user_id = int(payload["sub"])
    except (AuthenticationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists",
        )
    return user


def handle_room_error(exc: RoomServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=str(exc))
