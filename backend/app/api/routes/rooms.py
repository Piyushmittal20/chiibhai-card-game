"""Room management routes: create, practice, get, join, leave, ready."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, handle_room_error
from app.core.rate_limit import limit_general
from app.database.database import get_db
from app.models.user import User
from app.multiplayer.event_manager import (
    EVT_BOT_ACTIVATED,
    EVT_PLAYER_JOINED,
    EVT_PLAYER_LEFT,
    EVT_PLAYER_READY,
    build_event,
)
from app.multiplayer.room_manager import room_lock_manager
from app.multiplayer.websocket_manager import ws_manager
from app.schemas.room import (
    CreatePracticeRoomRequest,
    CreateRoomRequest,
    ReadyRequest,
    RoomResponse,
)
from app.services.room_service import (
    RoomServiceError,
    create_room,
    get_room_by_code,
    join_room,
    leave_room,
    serialize_room,
    set_player_ready,
)

router = APIRouter(prefix="/rooms", tags=["Rooms"])


@router.post(
    "",
    response_model=RoomResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_general)],
    summary="Create a private multiplayer room",
)
def api_create_room(
    body: CreateRoomRequest = CreateRoomRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoomResponse:
    room = create_room(db, current_user, bot_difficulty=body.bot_difficulty, is_practice=False)
    return serialize_room(db, room)


@router.post(
    "/practice",
    response_model=RoomResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_general)],
    summary="Create a Practice with Bots room (1 human + 3 AI bots)",
)
def api_create_practice_room(
    body: CreatePracticeRoomRequest = CreatePracticeRoomRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoomResponse:
    room = create_room(db, current_user, bot_difficulty=body.bot_difficulty, is_practice=True)
    return serialize_room(db, room)


@router.get("/{room_code}", response_model=RoomResponse, summary="Get room details (no private cards)")
def api_get_room(
    room_code: str,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoomResponse:
    try:
        room = get_room_by_code(db, room_code)
    except RoomServiceError as exc:
        raise handle_room_error(exc) from exc
    return serialize_room(db, room)


@router.post(
    "/{room_code}/join",
    response_model=RoomResponse,
    dependencies=[Depends(limit_general)],
    summary="Join a private room by room code",
)
async def api_join_room(
    room_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoomResponse:
    async with room_lock_manager.get_lock(room_code):
        try:
            room, player = join_room(db, room_code, current_user)
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        resp = serialize_room(db, room)

    await ws_manager.broadcast_public(
        room.room_code,
        build_event(
            EVT_PLAYER_JOINED,
            room.room_code,
            {"room": resp.model_dump(mode="json"), "joined_seat": player.player_seat},
        ),
    )
    return resp


@router.post("/{room_code}/leave", response_model=RoomResponse, summary="Leave a room")
async def api_leave_room(
    room_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoomResponse:
    async with room_lock_manager.get_lock(room_code):
        try:
            room, seat, bot_activated = leave_room(db, room_code, current_user)
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        resp = serialize_room(db, room)

    evt_type = EVT_BOT_ACTIVATED if bot_activated else EVT_PLAYER_LEFT
    await ws_manager.broadcast_public(
        room.room_code,
        build_event(
            evt_type,
            room.room_code,
            {"room": resp.model_dump(mode="json"), "seat": seat, "user_id": current_user.id},
        ),
    )
    return resp


@router.post("/{room_code}/ready", response_model=RoomResponse, summary="Update player ready status")
async def api_set_ready(
    room_code: str,
    body: ReadyRequest = ReadyRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoomResponse:
    async with room_lock_manager.get_lock(room_code):
        try:
            room, player = set_player_ready(db, room_code, current_user, body.ready)
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        resp = serialize_room(db, room)

    await ws_manager.broadcast_public(
        room.room_code,
        build_event(
            EVT_PLAYER_READY,
            room.room_code,
            {
                "room": resp.model_dump(mode="json"),
                "seat": player.player_seat,
                "ready": player.ready_status,
            },
        ),
    )
    return resp
