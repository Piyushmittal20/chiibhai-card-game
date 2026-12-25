"""Authenticated real-time WebSocket endpoint: /ws/rooms/{room_code}."""

from __future__ import annotations

import asyncio
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.api.routes.games import _drive_bot_turns_async
from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.core.security import AuthenticationError, decode_token
from app.database.database import SessionLocal
from app.models.user import User
from app.multiplayer.event_manager import (
    EVT_BOT_ACTIVATED,
    EVT_ERROR,
    EVT_GAME_STATE_SYNC,
    EVT_PLAYER_CONNECTED,
    EVT_PLAYER_DISCONNECTED,
    EVT_PLAYER_RECONNECTED,
    EVT_QUICK_CHAT,
    EVT_REACTION,
    build_event,
)
from app.multiplayer.room_manager import room_lock_manager
from app.multiplayer.websocket_manager import ws_manager
from app.services.game_service import (
    activate_bot_for_player,
    build_game_view,
    mark_player_disconnected,
    mark_player_reconnected,
)
from app.services.room_service import RoomServiceError, get_room_by_code

logger = get_logger(__name__)
router = APIRouter()


def _authenticate_ws_token(token: Optional[str]) -> Optional[int]:
    if not token:
        return None
    try:
        payload = decode_token(token.strip(), expected_type="access")
        return int(payload["sub"])
    except (AuthenticationError, ValueError):
        return None


def _verify_user_in_room(room_code: str, user_id: int) -> tuple[bool, Optional[str], bool]:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            return False, None, False
        room = get_room_by_code(db, room_code)
        member = next((p for p in room.players if p.user_id == user_id), None)
        if member is None:
            return False, None, False
        was_bot = member.bot_substituted
        return True, user.display_name, was_bot
    except RoomServiceError:
        return False, None, False
    finally:
        db.close()


async def _grace_period_bot_takeover(room_code: str, user_id: int) -> None:
    settings = get_settings()
    try:
        await asyncio.sleep(settings.reconnect_grace_seconds)
    except asyncio.CancelledError:
        return

    if ws_manager.is_user_connected(room_code, user_id):
        return

    async with room_lock_manager.get_lock(room_code):
        db = SessionLocal()
        try:
            player = activate_bot_for_player(db, room_code, user_id)
            seat = player.player_seat if player else None
            diff = player.bot_difficulty if player else None
        finally:
            db.close()

    if player is not None:
        await ws_manager.broadcast_public(
            room_code,
            build_event(
                EVT_BOT_ACTIVATED,
                room_code,
                {"user_id": user_id, "seat": seat, "difficulty": diff},
            ),
        )
        await _drive_bot_turns_async(room_code)


@router.websocket("/ws/rooms/{room_code}")
async def room_websocket(websocket: WebSocket, room_code: str) -> None:
    code = room_code.strip().upper()
    token = websocket.query_params.get("token")
    if not token:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()

    user_id = _authenticate_ws_token(token)
    if user_id is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Unauthorized")
        return

    allowed, display_name, was_bot = _verify_user_in_room(code, user_id)
    if not allowed:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Not a room member")
        return

    await ws_manager.connect(code, user_id, websocket)
    room_lock_manager.cancel_reconnect_task(code, user_id)

    db = SessionLocal()
    try:
        mark_player_reconnected(db, code, user_id)
        try:
            initial_view = build_game_view(db, code, user_id)
        except RoomServiceError:
            initial_view = None
    finally:
        db.close()

    evt_name = EVT_PLAYER_RECONNECTED if was_bot else EVT_PLAYER_CONNECTED
    await ws_manager.broadcast_public(
        code,
        build_event(evt_name, code, {"user_id": user_id, "display_name": display_name}),
    )

    if initial_view is not None:
        await ws_manager.send_to_user(
            code, user_id, build_event(EVT_GAME_STATE_SYNC, code, initial_view)
        )

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = str(data.get("type", "")).lower()
            if msg_type == "ping":
                await websocket.send_json({"event": "pong"})
            elif msg_type == "reaction":
                emoji = str(data.get("emoji", ""))[:8]
                if emoji:
                    await ws_manager.broadcast_public(
                        code,
                        build_event(
                            EVT_REACTION,
                            code,
                            {"user_id": user_id, "display_name": display_name, "emoji": emoji},
                        ),
                    )
            elif msg_type == "chat":
                text = str(data.get("message", "")).strip()[:120]
                if text:
                    await ws_manager.broadcast_public(
                        code,
                        build_event(
                            EVT_QUICK_CHAT,
                            code,
                            {"user_id": user_id, "display_name": display_name, "message": text},
                        ),
                    )
            elif msg_type == "sync":
                db = SessionLocal()
                try:
                    view = build_game_view(db, code, user_id)
                    await ws_manager.send_to_user(
                        code, user_id, build_event(EVT_GAME_STATE_SYNC, code, view)
                    )
                except RoomServiceError:
                    pass
                finally:
                    db.close()
            else:
                await websocket.send_json(
                    build_event(EVT_ERROR, code, {"detail": f"Unsupported WS message type: {msg_type}"})
                )
    except WebSocketDisconnect:
        all_gone = ws_manager.disconnect(code, user_id, websocket)
        if all_gone:
            db = SessionLocal()
            try:
                mark_player_disconnected(db, code, user_id)
            except RoomServiceError:
                pass
            finally:
                db.close()
            await ws_manager.broadcast_public(
                code,
                build_event(
                    EVT_PLAYER_DISCONNECTED,
                    code,
                    {"user_id": user_id, "display_name": display_name},
                ),
            )
            task = asyncio.create_task(_grace_period_bot_takeover(code, user_id))
            room_lock_manager.set_reconnect_task(code, user_id, task)
    except Exception as exc:
        logger.warning("WS error in room=%s user=%s: %s", code, user_id, exc)
        ws_manager.disconnect(code, user_id, websocket)
