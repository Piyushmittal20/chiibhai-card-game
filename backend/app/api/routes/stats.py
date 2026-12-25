"""Leaderboard route."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.database import get_db
from app.models.user import User
from app.schemas.player import LeaderboardResponse
from app.services.statistics_service import get_leaderboard

router = APIRouter(tags=["Leaderboard"])


@router.get("/leaderboard", response_model=LeaderboardResponse, summary="Global player leaderboard")
def leaderboard(
    limit: int = Query(50, ge=1, le=100),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeaderboardResponse:
    entries = get_leaderboard(db, limit=limit)
    return LeaderboardResponse(entries=entries)
