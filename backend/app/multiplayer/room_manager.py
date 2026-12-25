"""Per-room asyncio lock registry and reconnect grace-period task tracking."""

from __future__ import annotations

import asyncio
from typing import Dict, Tuple


class RoomLockManager:
    """Provides one asyncio.Lock per room code to serialize game mutations."""

    def __init__(self) -> None:
        self._locks: Dict[str, asyncio.Lock] = {}
        self._reconnect_tasks: Dict[Tuple[str, int], asyncio.Task] = {}
        self._vote_timeout_tasks: Dict[str, asyncio.Task] = {}

    def get_lock(self, room_code: str) -> asyncio.Lock:
        key = room_code.upper()
        if key not in self._locks:
            self._locks[key] = asyncio.Lock()
        return self._locks[key]

    def set_reconnect_task(self, room_code: str, user_id: int, task: asyncio.Task) -> None:
        key = (room_code.upper(), user_id)
        old = self._reconnect_tasks.pop(key, None)
        if old and not old.done():
            old.cancel()
        self._reconnect_tasks[key] = task

    def cancel_reconnect_task(self, room_code: str, user_id: int) -> None:
        key = (room_code.upper(), user_id)
        old = self._reconnect_tasks.pop(key, None)
        if old and not old.done():
            old.cancel()

    def set_vote_timeout_task(self, room_code: str, task: asyncio.Task) -> None:
        key = room_code.upper()
        old = self._vote_timeout_tasks.pop(key, None)
        if old and not old.done():
            old.cancel()
        self._vote_timeout_tasks[key] = task

    def cancel_vote_timeout_task(self, room_code: str) -> None:
        key = room_code.upper()
        old = self._vote_timeout_tasks.pop(key, None)
        if old and not old.done():
            old.cancel()


room_lock_manager = RoomLockManager()
