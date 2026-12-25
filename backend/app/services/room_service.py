"""Room lifecycle, flexible team selection, team locking, and bot seating service."""

from __future__ import annotations

import secrets
import string
from typing import Optional

from sqlalchemy.orm import Session

from app.bots.bot_manager import default_bot_name
from app.game_engine.scoring import team_for_seat
from app.models.game_session import GameSession
from app.models.room import Room, RoomPlayer
from app.models.user import User
from app.schemas.room import RoomPlayerResponse, RoomResponse

ROOM_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
TEAM_A_SEATS = (0, 2)
TEAM_B_SEATS = (1, 3)


class RoomServiceError(Exception):
    """Domain error with HTTP status code."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _generate_room_code(db: Session, length: int = 6) -> str:
    for _ in range(25):
        code = "".join(secrets.choice(ROOM_CODE_ALPHABET) for _ in range(length))
        exists = db.query(Room.id).filter(Room.room_code == code).first()
        if exists is None:
            return code
    return "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))


def get_room_by_code(db: Session, room_code: str) -> Room:
    room = (
        db.query(Room)
        .filter(Room.room_code == room_code.strip().upper())
        .first()
    )
    if room is None:
        raise RoomServiceError(f"Room '{room_code}' not found", status_code=404)
    return room


def _find_open_seat(room: Room, preferred_team: Optional[str] = None) -> Optional[int]:
    occupied = {p.player_seat for p in room.players}
    if preferred_team == "A":
        candidates = list(TEAM_A_SEATS)
    elif preferred_team == "B":
        candidates = list(TEAM_B_SEATS)
    else:
        a_count = sum(1 for p in room.players if p.team == "A")
        b_count = sum(1 for p in room.players if p.team == "B")
        candidates = (
            list(TEAM_A_SEATS + TEAM_B_SEATS)
            if a_count <= b_count
            else list(TEAM_B_SEATS + TEAM_A_SEATS)
        )

    for seat in candidates:
        if seat not in occupied:
            return seat
    return None


def serialize_room(db: Session, room: Room) -> RoomResponse:
    host = db.query(User).filter(User.id == room.host_user_id).first()
    active_session = (
        db.query(GameSession)
        .filter(
            GameSession.room_id == room.id,
            GameSession.status.in_(("ACTIVE", "VOTING")),
        )
        .order_by(GameSession.id.desc())
        .first()
    )
    players = [
        RoomPlayerResponse(
            id=p.id,
            user_id=p.user_id,
            display_name=p.display_name,
            profile_picture=p.profile_picture,
            player_seat=p.player_seat,
            team=p.team,
            ready_status=p.ready_status,
            is_bot=p.is_bot,
            bot_difficulty=p.bot_difficulty,
            bot_substituted=p.bot_substituted,
            connection_status=p.connection_status,
            is_host=(p.user_id == room.host_user_id and not p.is_bot),
        )
        for p in sorted(room.players, key=lambda x: x.player_seat)
    ]
    team_a = [p for p in players if p.team == "A"]
    team_b = [p for p in players if p.team == "B"]
    return RoomResponse(
        id=room.id,
        room_code=room.room_code,
        host_user_id=room.host_user_id,
        host_name=(host.display_name or "Host") if host else "Host",
        status=room.status,
        teams_locked=room.teams_locked,
        is_practice=room.is_practice,
        bot_difficulty=room.bot_difficulty,
        created_at=room.created_at,
        player_count=len(players),
        available_slots=4 - len(players),
        players=players,
        team_a=team_a,
        team_b=team_b,
        active_session_id=active_session.id if active_session else None,
    )


def create_room(
    db: Session,
    host: User,
    bot_difficulty: str = "MEDIUM",
    is_practice: bool = False,
) -> Room:
    code = _generate_room_code(db)
    room = Room(
        room_code=code,
        host_user_id=host.id,
        status="LOBBY",
        teams_locked=False,
        is_practice=is_practice,
        bot_difficulty=bot_difficulty.upper(),
    )
    db.add(room)
    db.flush()

    db.add(
        RoomPlayer(
            room_id=room.id,
            user_id=host.id,
            display_name=(host.display_name or "").strip() or "Player",
            profile_picture=None,
            player_seat=0,
            team="A",
            ready_status=True,
            is_bot=False,
            connection_status="ONLINE",
        )
    )

    if is_practice:
        diff = bot_difficulty.upper()
        for seat in (1, 2, 3):
            db.add(
                RoomPlayer(
                    room_id=room.id,
                    user_id=None,
                    display_name=default_bot_name(seat, diff),
                    profile_picture=None,
                    player_seat=seat,
                    team=team_for_seat(seat),
                    ready_status=True,
                    is_bot=True,
                    bot_difficulty=diff,
                    connection_status="BOT",
                )
            )

    db.commit()
    db.refresh(room)
    return room


def join_room(db: Session, room_code: str, user: User) -> tuple[Room, RoomPlayer]:
    room = get_room_by_code(db, room_code)
    existing = next((p for p in room.players if p.user_id == user.id), None)
    if existing is not None:
        existing.connection_status = "ONLINE"
        existing.disconnected_at = None
        db.commit()
        db.refresh(room)
        return room, existing

    if room.status != "LOBBY":
        raise RoomServiceError("Cannot join a game that is already in progress", status_code=409)
    if len(room.players) >= 4:
        raise RoomServiceError("Room is already full (4/4 players)", status_code=409)

    seat = _find_open_seat(room)
    if seat is None:
        raise RoomServiceError("No available seats in this room", status_code=409)

    player = RoomPlayer(
        room_id=room.id,
        user_id=user.id,
        display_name=(user.display_name or "").strip() or "Player",
        profile_picture=None,
        player_seat=seat,
        team=team_for_seat(seat),
        ready_status=False,
        is_bot=False,
        connection_status="ONLINE",
    )
    db.add(player)
    db.commit()
    db.refresh(room)
    db.refresh(player)
    return room, player


def leave_room(db: Session, room_code: str, user: User) -> tuple[Room, Optional[int], bool]:
    room = get_room_by_code(db, room_code)
    player = next((p for p in room.players if p.user_id == user.id), None)
    if player is None:
        raise RoomServiceError("You are not a member of this room", status_code=404)

    seat = player.player_seat
    if room.status == "PLAYING":
        player.connection_status = "BOT"
        player.bot_substituted = True
        player.bot_difficulty = player.bot_difficulty or room.bot_difficulty
        db.commit()
        db.refresh(room)
        return room, seat, True

    db.delete(player)
    db.flush()

    remaining_humans = [p for p in room.players if not p.is_bot and p.user_id is not None]
    if room.host_user_id == user.id and remaining_humans:
        room.host_user_id = remaining_humans[0].user_id  # type: ignore[assignment]

    db.commit()
    db.refresh(room)
    return room, seat, False


def set_player_ready(db: Session, room_code: str, user: User, ready: bool) -> tuple[Room, RoomPlayer]:
    room = get_room_by_code(db, room_code)
    player = next((p for p in room.players if p.user_id == user.id), None)
    if player is None:
        raise RoomServiceError("You are not in this room", status_code=404)
    player.ready_status = ready
    db.commit()
    db.refresh(room)
    db.refresh(player)
    return room, player


def change_team(
    db: Session,
    room_code: str,
    actor: User,
    target_team: str,
    preferred_seat: Optional[int] = None,
    target_player_id: Optional[int] = None,
) -> Room:
    """
    Switch a player between Team A (seats 0, 2) and Team B (seats 1, 3).
    STRICTLY blocked once teams_locked is True or the room is PLAYING.
    """
    room = get_room_by_code(db, room_code)
    if room.teams_locked or room.status == "PLAYING":
        raise RoomServiceError(
            "Teams are LOCKED during an active game session and cannot be changed.",
            status_code=409,
        )

    if target_team not in ("A", "B"):
        raise RoomServiceError("Team must be 'A' or 'B'", status_code=400)

    if target_player_id is not None:
        if room.host_user_id != actor.id:
            raise RoomServiceError("Only the host can manage another player's seat", status_code=403)
        player = next((p for p in room.players if p.id == target_player_id), None)
        if player is None:
            raise RoomServiceError("Target player not found in room", status_code=404)
    else:
        player = next((p for p in room.players if p.user_id == actor.id), None)
        if player is None:
            raise RoomServiceError("You are not in this room", status_code=404)

    desired_seats = TEAM_A_SEATS if target_team == "A" else TEAM_B_SEATS
    if preferred_seat is not None:
        if preferred_seat not in desired_seats:
            raise RoomServiceError(
                f"Seat {preferred_seat} belongs to Team {team_for_seat(preferred_seat)}, not Team {target_team}",
                status_code=400,
            )
        target_seat = preferred_seat
    else:
        if player.team == target_team:
            return room
        occupied = {p.player_seat for p in room.players}
        empty = [s for s in desired_seats if s not in occupied]
        if empty:
            target_seat = empty[0]
        else:
            raise RoomServiceError(
                f"Team {target_team} already has 2 players (maximum allowed).",
                status_code=409,
            )

    occupant = next((p for p in room.players if p.player_seat == target_seat), None)
    if occupant is not None and occupant.id != player.id:
        # Swap occupants safely without violating UNIQUE(room_id, player_seat)
        player.user_id, occupant.user_id = occupant.user_id, player.user_id
        player.display_name, occupant.display_name = occupant.display_name, player.display_name
        player.profile_picture, occupant.profile_picture = occupant.profile_picture, player.profile_picture
        player.ready_status, occupant.ready_status = occupant.ready_status, player.ready_status
        player.is_bot, occupant.is_bot = occupant.is_bot, player.is_bot
        player.bot_difficulty, occupant.bot_difficulty = occupant.bot_difficulty, player.bot_difficulty
        player.bot_substituted, occupant.bot_substituted = occupant.bot_substituted, player.bot_substituted
        player.connection_status, occupant.connection_status = occupant.connection_status, player.connection_status
        player.disconnected_at, occupant.disconnected_at = occupant.disconnected_at, player.disconnected_at
    else:
        player.player_seat = target_seat
        player.team = target_team

    db.commit()
    db.refresh(room)
    return room


def add_bot_to_room(
    db: Session,
    room_code: str,
    host: User,
    team: Optional[str] = None,
    seat: Optional[int] = None,
    difficulty: str = "MEDIUM",
) -> tuple[Room, RoomPlayer]:
    room = get_room_by_code(db, room_code)
    if room.host_user_id != host.id:
        raise RoomServiceError("Only the room host can add AI bots", status_code=403)
    if room.teams_locked or room.status == "PLAYING":
        raise RoomServiceError("Cannot add bots while a game is in progress", status_code=409)
    if len(room.players) >= 4:
        raise RoomServiceError("Room is already full (4/4 seats occupied)", status_code=409)

    occupied = {p.player_seat for p in room.players}
    chosen_seat: Optional[int] = None
    if seat is not None:
        if seat in occupied:
            raise RoomServiceError(f"Seat {seat} is already occupied", status_code=409)
        if team is not None and team_for_seat(seat) != team:
            raise RoomServiceError(
                f"Seat {seat} belongs to Team {team_for_seat(seat)}, not Team {team}",
                status_code=400,
            )
        chosen_seat = seat
    else:
        chosen_seat = _find_open_seat(room, preferred_team=team)

    if chosen_seat is None:
        if team is not None:
            raise RoomServiceError(f"Team {team} already has 2 players", status_code=409)
        raise RoomServiceError("No available seats in room", status_code=409)

    diff = difficulty.upper()
    bot = RoomPlayer(
        room_id=room.id,
        user_id=None,
        display_name=default_bot_name(chosen_seat, diff),
        profile_picture=None,
        player_seat=chosen_seat,
        team=team_for_seat(chosen_seat),
        ready_status=True,
        is_bot=True,
        bot_difficulty=diff,
        connection_status="BOT",
    )
    db.add(bot)
    db.commit()
    db.refresh(room)
    db.refresh(bot)
    return room, bot
