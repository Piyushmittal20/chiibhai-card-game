"""Google authentication, refresh-token rotation, and logout service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    AuthenticationError,
    GoogleVerifierFn,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    verify_google_id_token,
)
from app.models.user import PlayerStatistics, RefreshToken, User


def _ensure_aware_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def authenticate_with_google(
    db: Session,
    id_token_str: str,
    verifier: Optional[GoogleVerifierFn] = None,
) -> tuple[User, str, str, int, bool]:
    """
    Verify Google ID token, create or update the user in SQLite,
    and return (user, access_token, refresh_token, expires_in_seconds, is_new_user).
    """
    claims = verify_google_id_token(id_token_str, verifier=verifier)
    google_sub = claims["sub"]
    email = claims["email"]

    user = db.query(User).filter(User.google_subject == google_sub).first()
    is_new_user = False

    if user is None:
        existing_email = db.query(User).filter(User.email == email).first()
        if existing_email is not None:
            raise AuthenticationError(
                "An account with this email is already linked to a different Google identity."
            )
        # Do NOT store Google's display name or profile photo URL — player chooses their own name.
        user = User(
            google_subject=google_sub,
            email=email,
            display_name="",
            profile_picture=None,
        )
        db.add(user)
        db.flush()
        db.add(PlayerStatistics(user_id=user.id))
        is_new_user = True
    else:
        # Never overwrite player-chosen display_name or pull Google profile photo.
        user.profile_picture = None
        if user.statistics is None:
            db.add(PlayerStatistics(user_id=user.id))

    access_token = create_access_token(user.id, user.email, user.display_name)
    raw_refresh, refresh_hash, expires_at = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=expires_at,
            revoked=False,
        )
    )
    db.commit()
    db.refresh(user)

    settings = get_settings()
    return (
        user,
        access_token,
        raw_refresh,
        settings.access_token_expire_minutes * 60,
        is_new_user,
    )


def rotate_refresh_token(
    db: Session, raw_refresh_token: str
) -> tuple[User, str, str, int]:
    """Validate and rotate a refresh token, revoking the old token."""
    payload = decode_token(raw_refresh_token, expected_type="refresh")
    user_id = int(payload["sub"])
    token_hash = hash_token(raw_refresh_token)

    stored = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash)
        .first()
    )
    if stored is None or stored.user_id != user_id:
        raise AuthenticationError("Refresh token not recognized")
    if stored.revoked:
        db.query(RefreshToken).filter(
            RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False)
        ).update({"revoked": True})
        db.commit()
        raise AuthenticationError("Refresh token has been revoked")
    if _ensure_aware_utc(stored.expires_at) <= datetime.now(timezone.utc):
        stored.revoked = True
        db.commit()
        raise AuthenticationError("Refresh token has expired")

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise AuthenticationError("User not found")

    stored.revoked = True
    access_token = create_access_token(user.id, user.email, user.display_name)
    new_raw, new_hash, new_expires = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=new_hash,
            expires_at=new_expires,
            revoked=False,
        )
    )
    db.commit()

    settings = get_settings()
    return user, access_token, new_raw, settings.access_token_expire_minutes * 60


def logout_user(
    db: Session, user_id: int, raw_refresh_token: Optional[str] = None
) -> None:
    """Revoke the provided refresh token, or all refresh tokens for this user."""
    if raw_refresh_token:
        token_hash = hash_token(raw_refresh_token)
        stored = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.token_hash == token_hash,
                RefreshToken.user_id == user_id,
            )
            .first()
        )
        if stored:
            stored.revoked = True
    else:
        db.query(RefreshToken).filter(
            RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False)
        ).update({"revoked": True})
    db.commit()
