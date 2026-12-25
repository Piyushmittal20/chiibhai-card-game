"""GameSession and SessionVote models."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GameSession(Base):
    __tablename__ = "game_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    room_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(32), default="ACTIVE", nullable=False, index=True
    )  # ACTIVE | VOTING | COMPLETED
    session_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    session_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    team_a_rounds_won: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    team_b_rounds_won: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    team_a_total_tricks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    team_b_total_tricks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_round_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    current_dealer_seat: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    voting_started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    # Snapshot of locked seat assignments (JSON string) for session history
    roster_snapshot_json: Mapped[Optional[str]] = mapped_column(String(4096), nullable=True)

    room: Mapped["Room"] = relationship(back_populates="sessions")  # noqa: F821
    rounds: Mapped[List["GameRound"]] = relationship(  # noqa: F821
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="GameRound.round_number",
    )
    votes: Mapped[List["SessionVote"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class SessionVote(Base):
    __tablename__ = "session_votes"
    __table_args__ = (
        UniqueConstraint("session_id", "round_number", "player_id", name="uq_session_round_vote"),
        CheckConstraint("decision IN ('CONTINUE', 'END')", name="ck_vote_decision"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    player_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision: Mapped[str] = mapped_column(String(16), nullable=False)  # CONTINUE | END
    voted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    session: Mapped["GameSession"] = relationship(back_populates="votes")
