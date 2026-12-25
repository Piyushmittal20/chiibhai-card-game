"""Player profile, statistics, history, and leaderboard schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class UpdateProfileRequest(BaseModel):
    display_name: str = Field(..., min_length=2, max_length=30, description="Player-chosen display name")


class PlayerStatsResponse(BaseModel):
    user_id: int
    games_played: int
    games_won: int
    rounds_won: int
    tricks_won: int
    win_percentage: float


class PlayerProfileResponse(BaseModel):
    id: int
    google_subject: str
    email: str
    display_name: str
    profile_picture: Optional[str] = None
    needs_profile_setup: bool = False
    created_at: datetime
    stats: PlayerStatsResponse


class MatchHistoryItem(BaseModel):
    session_id: int
    room_code: str
    status: str
    played_at: datetime
    ended_at: Optional[datetime] = None
    rounds_played: int
    team_a_rounds_won: int
    team_b_rounds_won: int
    team_a_total_tricks: int
    team_b_total_tricks: int
    my_team: Optional[str] = None
    won: Optional[bool] = None


class MatchHistoryResponse(BaseModel):
    items: List[MatchHistoryItem]


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: int
    display_name: str
    profile_picture: Optional[str] = None
    games_played: int
    games_won: int
    rounds_won: int
    tricks_won: int
    win_percentage: float


class LeaderboardResponse(BaseModel):
    entries: List[LeaderboardEntry]
