"""Structured event builders for CHII BHAI real-time WebSocket broadcasts."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict


def build_event(event_type: str, room_code: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "event": event_type,
        "room_code": room_code,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": payload,
    }


# Standard real-time event names
EVT_PLAYER_CONNECTED = "player_connected"
EVT_PLAYER_DISCONNECTED = "player_disconnected"
EVT_PLAYER_JOINED = "player_joined"
EVT_PLAYER_LEFT = "player_left"
EVT_TEAM_CHANGED = "team_changed"
EVT_PLAYER_READY = "player_ready"
EVT_BOT_ADDED = "bot_added"
EVT_BOT_ACTIVATED = "bot_activated"
EVT_PLAYER_RECONNECTED = "player_reconnected"
EVT_GAME_STARTED = "game_started"
EVT_TRUMP_SELECTED = "trump_selected"
EVT_CARD_PLAYED = "card_played"
EVT_TRICK_COMPLETED = "trick_completed"
EVT_TURN_CHANGED = "turn_changed"
EVT_ROUND_COMPLETED = "round_completed"
EVT_VOTING_UPDATED = "voting_updated"
EVT_SESSION_COMPLETED = "session_completed"
EVT_GAME_STATE_SYNC = "game_state_sync"
EVT_REACTION = "quick_reaction"
EVT_QUICK_CHAT = "quick_chat"
EVT_ERROR = "error"
