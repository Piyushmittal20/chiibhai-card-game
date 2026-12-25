"""Room and RoomPlayer models."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    room_code: Mapped[str] = mapped_column(String(12), unique=True, nullable=False, index=True)
    host_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(32), default="LOBBY", nullable=False, index=True
    )  # LOBBY | PLAYING | ENDED
    teams_locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_practice: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    bot_difficulty: Mapped[str] = mapped_column(String(16), default="MEDIUM", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    players: Mapped[List["RoomPlayer"]] = relationship(
        back_populates="room",
        cascade="all, delete-orphan",
        order_by="RoomPlayer.player_seat",
    )
    sessions: Mapped[List["GameSession"]] = relationship(  # noqa: F821
        back_populates="room", cascade="all, delete-orphan"
    )


class RoomPlayer(Base):
    __tablename__ = "room_players"
    __table_args__ = (
        UniqueConstraint("room_id", "player_seat", name="uq_room_seat"),
        CheckConstraint("player_seat >= 0 AND player_seat <= 3", name="ck_seat_range"),
        CheckConstraint("team IN ('A', 'B')", name="ck_team_ab"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    room_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    profile_picture: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    player_seat: Mapped[int] = mapped_column(Integer, nullable=False)  # 0,2=Team A; 1,3=Team B
    team: Mapped[str] = mapped_column(String(1), nullable=False)  # 'A' or 'B'
    ready_status: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_bot: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    bot_difficulty: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    bot_substituted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    connection_status: Mapped[str] = mapped_column(
        String(24), default="ONLINE", nullable=False
    )  # ONLINE | OFFLINE | RECONNECTING | BOT
    disconnected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    room: Mapped["Room"] = relationship(back_populates="players")
