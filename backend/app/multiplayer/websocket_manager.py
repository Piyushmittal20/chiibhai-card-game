"""Authenticated WebSocket manager with strict per-user private card delivery."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from fastapi import WebSocket

from app.core.logging_config import get_logger
from app.multiplayer.event_manager import EVT_GAME_STATE_SYNC, build_event

logger = get_logger(__name__)


@dataclass
class ConnectedClient:
    websocket: WebSocket
    user_id: int
    room_code: str


class WebSocketManager:
    """Manages active authenticated WebSocket connections grouped by room code."""

    def __init__(self) -> None:
        # room_code -> user_id -> list[ConnectedClient]
        self._rooms: Dict[str, Dict[int, List[ConnectedClient]]] = {}

    async def connect(self, room_code: str, user_id: int, websocket: WebSocket) -> None:
        code = room_code.upper()
        await websocket.accept()
        room = self._rooms.setdefault(code, {})
        clients = room.setdefault(user_id, [])
        clients.append(ConnectedClient(websocket=websocket, user_id=user_id, room_code=code))
        logger.info("WS connected: room=%s user=%s", code, user_id)

    def disconnect(self, room_code: str, user_id: int, websocket: WebSocket) -> bool:
        """
        Remove a WebSocket connection.
        Returns True if the user has NO remaining active sockets in this room.
        """
        code = room_code.upper()
        room = self._rooms.get(code)
        if not room:
            return True
        clients = room.get(user_id)
        if not clients:
            return True
        room[user_id] = [c for c in clients if c.websocket is not websocket]
        remaining = len(room[user_id])
        if remaining == 0:
            room.pop(user_id, None)
        if not room:
            self._rooms.pop(code, None)
        logger.info("WS disconnected: room=%s user=%s remaining=%d", code, user_id, remaining)
        return remaining == 0

    def is_user_connected(self, room_code: str, user_id: int) -> bool:
        code = room_code.upper()
        return bool(self._rooms.get(code, {}).get(user_id))

    async def send_to_user(self, room_code: str, user_id: int, message: Dict[str, Any]) -> None:
        code = room_code.upper()
        clients = list(self._rooms.get(code, {}).get(user_id, []))
        dead: List[WebSocket] = []
        for client in clients:
            try:
                await client.websocket.send_json(message)
            except Exception:
                dead.append(client.websocket)
        for ws in dead:
            self.disconnect(code, user_id, ws)

    async def broadcast_public(self, room_code: str, message: Dict[str, Any]) -> None:
        """Broadcast a PUBLIC event (must NEVER contain private cards)."""
        code = room_code.upper()
        room = self._rooms.get(code, {})
        for user_id in list(room.keys()):
            await self.send_to_user(code, user_id, message)

    async def broadcast_private_game_states(
        self,
        room_code: str,
        state_builder: Callable[[int], Optional[Dict[str, Any]]],
    ) -> None:
        """
        Deliver each connected player's individualized view so opponents' hidden
        cards are NEVER transmitted to another user.
        """
        code = room_code.upper()
        room = self._rooms.get(code, {})
        for user_id in list(room.keys()):
            view = state_builder(user_id)
            if view is not None:
                event = build_event(EVT_GAME_STATE_SYNC, code, view)
                await self.send_to_user(code, user_id, event)


ws_manager = WebSocketManager()
