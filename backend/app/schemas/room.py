"""Room, team selection, and bot assignment schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class CreateRoomRequest(BaseModel):
    bot_difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"


class CreatePracticeRoomRequest(BaseModel):
    bot_difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"


class ReadyRequest(BaseModel):
    ready: bool = True


class ChangeTeamRequest(BaseModel):
    team: Literal["A", "B"]
    preferred_seat: Optional[int] = Field(None, ge=0, le=3)
    target_player_id: Optional[int] = Field(
        None,
        description="Optional room_players.id when host manages another player's seat.",
    )


class AddBotRequest(BaseModel):
    team: Optional[Literal["A", "B"]] = None
    seat: Optional[int] = Field(None, ge=0, le=3)
    difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"


class RoomPlayerResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    display_name: str
    profile_picture: Optional[str] = None
    player_seat: int
    team: str
    ready_status: bool
    is_bot: bool
    bot_difficulty: Optional[str] = None
    bot_substituted: bool = False
    connection_status: str
    is_host: bool = False


class RoomResponse(BaseModel):
    id: int
    room_code: str
    host_user_id: int
    host_name: str
    status: str
    teams_locked: bool
    is_practice: bool
    bot_difficulty: str
    created_at: datetime
    player_count: int
    available_slots: int
    players: List[RoomPlayerResponse]
    team_a: List[RoomPlayerResponse]
    team_b: List[RoomPlayerResponse]
    active_session_id: Optional[int] = None
