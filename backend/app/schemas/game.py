"""Game action and state schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class SelectTrumpRequest(BaseModel):
    suit: Literal["SPADES", "HEARTS", "DIAMONDS", "CLUBS"]


class PlayCardRequest(BaseModel):
    card_code: str = Field(..., min_length=2, max_length=3, examples=["AS", "10H", "2C"])
    expected_move_sequence: Optional[int] = Field(
        None,
        description="Optional optimistic concurrency check to prevent duplicate submissions.",
    )


class RoundVoteRequest(BaseModel):
    decision: Literal["CONTINUE", "END"]


class EmojiReactionRequest(BaseModel):
    emoji: str = Field(..., min_length=1, max_length=8)


class QuickChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=120)


class GameActionResponse(BaseModel):
    status: str = "ok"
    event: Dict[str, Any]
    game_state: Dict[str, Any]


class VoteSummaryResponse(BaseModel):
    round_number: int
    votes: List[Dict[str, Any]]
    continue_count: int
    end_count: int
    eligible_voters: int
    resolved: bool
    outcome: Optional[str] = None
