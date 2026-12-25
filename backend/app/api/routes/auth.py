"""Authentication routes: Google Sign-In, refresh-token rotation, logout, me."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_google_verifier
from app.core.config import get_settings
from app.core.rate_limit import limit_auth
from app.core.security import AuthenticationError, GoogleVerifierFn
from app.database.database import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    GoogleAuthRequest,
    LogoutRequest,
    RefreshTokenRequest,
    UserSummary,
)
from app.services.auth_service import (
    authenticate_with_google,
    logout_user,
    rotate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/config", summary="Public Google OAuth client configuration")
def get_auth_config() -> dict:
    """Return the public Google Web Client ID (never secrets) for web/mobile clients."""
    client_id = get_settings().google_web_client_id.strip()
    configured = bool(client_id and not client_id.startswith("YOUR_GOOGLE_WEB_CLIENT_ID"))
    return {
        "google_web_client_id": client_id if configured else "",
        "configured": configured,
    }


def _user_summary(user: User) -> UserSummary:
    return UserSummary(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        profile_picture=None,
        needs_profile_setup=not bool((user.display_name or "").strip()),
        created_at=user.created_at,
    )


@router.post(
    "/google",
    response_model=AuthTokenResponse,
    dependencies=[Depends(limit_auth)],
    summary="Authenticate with Google ID Token",
)
def google_login(
    body: GoogleAuthRequest,
    db: Session = Depends(get_db),
    verifier: Optional[GoogleVerifierFn] = Depends(get_google_verifier),
) -> AuthTokenResponse:
    try:
        user, access, refresh, expires_in, is_new = authenticate_with_google(
            db, body.id_token, verifier=verifier
        )
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc

    return AuthTokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=expires_in,
        user=_user_summary(user),
        is_new_user=is_new,
    )


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    dependencies=[Depends(limit_auth)],
    summary="Rotate refresh token and issue a new access token",
)
def refresh_tokens(
    body: RefreshTokenRequest,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    try:
        user, access, new_refresh, expires_in = rotate_refresh_token(
            db, body.refresh_token
        )
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc

    return AuthTokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        expires_in=expires_in,
        user=_user_summary(user),
        is_new_user=False,
    )


@router.post("/logout", summary="Revoke refresh token and log out")
def logout(
    body: LogoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    logout_user(db, current_user.id, body.refresh_token)
    return {"status": "ok", "message": "Logged out successfully"}


@router.get("/me", response_model=UserSummary, summary="Get authenticated user")
def get_me(current_user: User = Depends(get_current_user)) -> UserSummary:
    return _user_summary(current_user)
