"""GameRound, GameStateRecord, and TrickRecord models."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GameRound(Base):
    __tablename__ = "game_rounds"
    __table_args__ = (
        UniqueConstraint("session_id", "round_number", name="uq_session_round"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    dealer_seat: Mapped[int] = mapped_column(Integer, nullable=False)
    trump_selector_seat: Mapped[int] = mapped_column(Integer, nullable=False)
    trump_suit: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    team_a_tricks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    team_b_tricks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    winning_team: Mapped[Optional[str]] = mapped_column(String(1), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default="TRUMP_SELECTION", nullable=False
    )  # TRUMP_SELECTION | PLAYING | COMPLETED
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    session: Mapped["GameSession"] = relationship(back_populates="rounds")  # noqa: F821
    state_record: Mapped[Optional["GameStateRecord"]] = relationship(
        back_populates="game_round", uselist=False, cascade="all, delete-orphan"
    )
    tricks: Mapped[List["TrickRecord"]] = relationship(
        back_populates="game_round",
        cascade="all, delete-orphan",
        order_by="TrickRecord.trick_number",
    )


class GameStateRecord(Base):
    """Server-authoritative serialized game state (NEVER exposed directly via API)."""

    __tablename__ = "game_state_records"

    round_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("game_rounds.id", ondelete="CASCADE"), primary_key=True
    )
    state_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    game_round: Mapped["GameRound"] = relationship(back_populates="state_record")


class TrickRecord(Base):
    __tablename__ = "trick_records"
    __table_args__ = (
        UniqueConstraint("round_id", "trick_number", name="uq_round_trick"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    round_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("game_rounds.id", ondelete="CASCADE"), nullable=False, index=True
    )
    trick_number: Mapped[int] = mapped_column(Integer, nullable=False)
    lead_seat: Mapped[int] = mapped_column(Integer, nullable=False)
    lead_suit: Mapped[str] = mapped_column(String(16), nullable=False)
    cards_json: Mapped[str] = mapped_column(Text, nullable=False)
    winning_seat: Mapped[int] = mapped_column(Integer, nullable=False)
    winning_team: Mapped[str] = mapped_column(String(1), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    game_round: Mapped["GameRound"] = relationship(back_populates="tricks")
