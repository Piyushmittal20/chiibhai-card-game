"""User profile, statistics, and match history routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.database import get_db
from app.models.user import User
from app.schemas.player import (
    MatchHistoryResponse,
    PlayerProfileResponse,
    PlayerStatsResponse,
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
        profile_picture=current_user.profile_picture,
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
