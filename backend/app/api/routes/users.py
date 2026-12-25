"""User profile, statistics, and match history routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.database import get_db
from app.models.room import RoomPlayer
from app.models.user import User
from app.schemas.player import (
    MatchHistoryResponse,
    PlayerProfileResponse,
    PlayerStatsResponse,
    UpdateProfileRequest,
)
from app.services.statistics_service import build_stats_response, get_match_history

router = APIRouter(prefix="/users", tags=["Player Data"])


@router.get("/me", response_model=PlayerProfileResponse, summary="Current player profile")
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlayerProfileResponse:
    stats = build_stats_response(db, current_user.id)
    return PlayerProfileResponse(
        id=current_user.id,
        google_subject=current_user.google_subject,
        email=current_user.email,
        display_name=current_user.display_name,
        profile_picture=None,
        needs_profile_setup=not bool((current_user.display_name or "").strip()),
        created_at=current_user.created_at,
        stats=stats,
    )


@router.put("/me/profile", response_model=PlayerProfileResponse, summary="Set or update player-chosen display name")
def update_profile(
    body: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlayerProfileResponse:
    cleaned = " ".join(body.display_name.strip().split())
    if len(cleaned) < 2 or len(cleaned) > 30:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Display name must be between 2 and 30 characters.",
        )
    current_user.display_name = cleaned
    current_user.profile_picture = None
    # Keep active room seat labels in sync
    db.query(RoomPlayer).filter(RoomPlayer.user_id == current_user.id).update(
        {"display_name": cleaned, "profile_picture": None}
    )
    db.commit()
    db.refresh(current_user)
    stats = build_stats_response(db, current_user.id)
    return PlayerProfileResponse(
        id=current_user.id,
        google_subject=current_user.google_subject,
        email=current_user.email,
        display_name=current_user.display_name,
        profile_picture=None,
        needs_profile_setup=False,
        created_at=current_user.created_at,
        stats=stats,
    )


@router.get("/me/stats", response_model=PlayerStatsResponse, summary="Current player statistics")
def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlayerStatsResponse:
    return build_stats_response(db, current_user.id)


@router.get("/me/history", response_model=MatchHistoryResponse, summary="Current player match history")
def get_history(
    limit: int = Query(25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MatchHistoryResponse:
    items = get_match_history(db, current_user.id, limit=limit)
    return MatchHistoryResponse(items=items)
