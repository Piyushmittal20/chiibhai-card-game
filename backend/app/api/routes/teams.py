"""Team switching and AI bot assignment routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, handle_room_error
from app.database.database import get_db
from app.models.user import User
from app.multiplayer.event_manager import EVT_BOT_ADDED, EVT_TEAM_CHANGED, build_event
from app.multiplayer.room_manager import room_lock_manager
from app.multiplayer.websocket_manager import ws_manager
from app.schemas.room import AddBotRequest, ChangeTeamRequest, RoomResponse
from app.services.room_service import (
    RoomServiceError,
    add_bot_to_room,
    change_team,
    serialize_room,
)

router = APIRouter(prefix="/rooms", tags=["Teams & Bots"])


@router.put(
    "/{room_code}/team",
    response_model=RoomResponse,
    summary="Switch team/seat before game starts (blocked once locked)",
)
async def api_change_team(
    room_code: str,
    body: ChangeTeamRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoomResponse:
    async with room_lock_manager.get_lock(room_code):
        try:
            room = change_team(
                db,
                room_code,
                current_user,
                target_team=body.team,
                preferred_seat=body.preferred_seat,
                target_player_id=body.target_player_id,
            )
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        resp = serialize_room(db, room)

    await ws_manager.broadcast_public(
        room.room_code,
        build_event(EVT_TEAM_CHANGED, room.room_code, {"room": resp.model_dump(mode="json")}),
    )
    return resp


@router.post(
    "/{room_code}/add-bot",
    response_model=RoomResponse,
    summary="Host assigns an AI bot to an empty seat",
)
async def api_add_bot(
    room_code: str,
    body: AddBotRequest = AddBotRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoomResponse:
    async with room_lock_manager.get_lock(room_code):
        try:
            room, bot = add_bot_to_room(
                db,
                room_code,
                current_user,
                team=body.team,
                seat=body.seat,
                difficulty=body.difficulty,
            )
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        resp = serialize_room(db, room)

    await ws_manager.broadcast_public(
        room.room_code,
        build_event(
            EVT_BOT_ADDED,
            room.room_code,
            {"room": resp.model_dump(mode="json"), "bot_seat": bot.player_seat},
        ),
    )
    return resp
