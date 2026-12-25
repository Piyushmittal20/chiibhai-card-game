"""Gameplay routes: start, get game state, trump, play card, voting, end session."""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, handle_room_error
from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.core.rate_limit import limit_general
from app.database.database import SessionLocal, get_db
from app.models.game_session import GameSession
from app.models.user import User
from app.multiplayer.event_manager import (
    EVT_CARD_PLAYED,
    EVT_GAME_STARTED,
    EVT_QUICK_CHAT,
    EVT_REACTION,
    EVT_ROUND_COMPLETED,
    EVT_SESSION_COMPLETED,
    EVT_TRICK_COMPLETED,
    EVT_TRUMP_SELECTED,
    EVT_TURN_CHANGED,
    EVT_VOTING_UPDATED,
    build_event,
)
from app.multiplayer.room_manager import room_lock_manager
from app.multiplayer.websocket_manager import ws_manager
from app.schemas.game import (
    EmojiReactionRequest,
    GameActionResponse,
    PlayCardRequest,
    QuickChatRequest,
    RoundVoteRequest,
    SelectTrumpRequest,
)
from app.services.game_service import (
    build_final_session_summary,
    build_game_view,
    cast_round_vote,
    end_session_by_host,
    evaluate_votes,
    play_card,
    run_bot_turns_step,
    select_trump,
    start_game,
)
from app.services.room_service import RoomServiceError, get_room_by_code

logger = get_logger(__name__)
router = APIRouter(prefix="/rooms", tags=["Games"])


async def _broadcast_private_states(room_code: str) -> None:
    db = SessionLocal()
    try:
        def _builder(uid: int) -> Dict[str, Any] | None:
            try:
                return build_game_view(db, room_code, uid)
            except Exception:
                return None
        await ws_manager.broadcast_private_game_states(room_code, _builder)
    finally:
        db.close()


async def _drive_bot_turns_async(
    room_code: str,
    delay_override: float | None = None,
    initial_pause: float = 0.0,
) -> List[Dict[str, Any]]:
    """
    Advance consecutive AI bot turns safely under the room lock.
    Sends real-time public events + private per-player state snapshots after each move.
    """
    settings = get_settings()
    delay = settings.bot_move_delay_seconds if delay_override is None else delay_override
    # Hold completed 4-card tricks visibly for 1.5s in live play (keep 0 in pytest)
    trick_pause = 1.5 if delay > 0 else 0.0
    if initial_pause > 0 and delay > 0:
        await asyncio.sleep(initial_pause)
    bot_events: List[Dict[str, Any]] = []

    for _ in range(60):
        if delay > 0:
            await asyncio.sleep(delay)
        async with room_lock_manager.get_lock(room_code):
            db = SessionLocal()
            try:
                step = run_bot_turns_step(db, room_code)
            except Exception as exc:
                logger.exception("Bot turn failed in room=%s: %s", room_code, exc)
                break
            finally:
                db.close()

        if step is None:
            break

        bot_events.append(step)
        if step["action"] == "trump_selected":
            await ws_manager.broadcast_public(
                room_code,
                build_event(EVT_TRUMP_SELECTED, room_code, step["result"]),
            )
        else:
            res = step["result"]
            await ws_manager.broadcast_public(
                room_code,
                build_event(EVT_CARD_PLAYED, room_code, res),
            )
            if res.get("trick_completed"):
                await ws_manager.broadcast_public(
                    room_code,
                    build_event(EVT_TRICK_COMPLETED, room_code, res["completed_trick"]),
                )
            if res.get("round_completed"):
                await ws_manager.broadcast_public(
                    room_code,
                    build_event(
                        EVT_ROUND_COMPLETED,
                        room_code,
                        {
                            "winning_team": res["winning_team"],
                            "team_a_tricks": res["team_a_tricks"],
                            "team_b_tricks": res["team_b_tricks"],
                        },
                    ),
                )
                _schedule_vote_timeout(room_code)
            elif "next_turn_seat" in res:
                await ws_manager.broadcast_public(
                    room_code,
                    build_event(EVT_TURN_CHANGED, room_code, {"seat": res["next_turn_seat"]}),
                )

        await _broadcast_private_states(room_code)

        # Keep the 4th card visible for 1.5s before the next trick begins
        if step["action"] != "trump_selected" and step["result"].get("trick_completed") and trick_pause > 0:
            await asyncio.sleep(trick_pause)

    return bot_events


def _schedule_vote_timeout(room_code: str) -> None:
    """Resolve voting automatically if disconnected/idle players don't respond in time."""
    settings = get_settings()
    if settings.vote_timeout_seconds <= 0:
        return

    async def _timeout_task() -> None:
        await asyncio.sleep(settings.vote_timeout_seconds)
        async with room_lock_manager.get_lock(room_code):
            db = SessionLocal()
            try:
                room = get_room_by_code(db, room_code)
                sess = (
                    db.query(GameSession)
                    .filter(GameSession.room_id == room.id, GameSession.status == "VOTING")
                    .order_by(GameSession.id.desc())
                    .first()
                )
                if sess is None:
                    return
                res = evaluate_votes(db, room, sess, force_resolve=True)
            finally:
                db.close()

        await ws_manager.broadcast_public(
            room_code, build_event(EVT_VOTING_UPDATED, room_code, res)
        )
        await _broadcast_private_states(room_code)
        if res.get("outcome") == "CONTINUE":
            await _drive_bot_turns_async(room_code)

    try:
        loop = asyncio.get_running_loop()
        task = loop.create_task(_timeout_task())
        room_lock_manager.set_vote_timeout_task(room_code, task)
    except RuntimeError:
        pass


@router.post("/{room_code}/start", response_model=GameActionResponse, summary="Start game and lock teams")
async def api_start_game(
    room_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GameActionResponse:
    async with room_lock_manager.get_lock(room_code):
        try:
            room, session, game_round, state = start_game(db, room_code, current_user)
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        view = build_game_view(db, room.room_code, current_user.id)

    event_payload = {
        "session_id": session.id,
        "round_number": game_round.round_number,
        "dealer_seat": game_round.dealer_seat,
        "trump_selector_seat": state.trump_selector_seat,
        "teams_locked": True,
    }
    await ws_manager.broadcast_public(
        room.room_code, build_event(EVT_GAME_STARTED, room.room_code, event_payload)
    )
    await _broadcast_private_states(room.room_code)

    # If the trump selector is a bot, schedule/run its selection cleanly
    asyncio.create_task(_drive_bot_turns_async(room.room_code))

    return GameActionResponse(event=event_payload, game_state=view)


@router.get("/{room_code}/game", summary="Get authenticated player's private game state view")
def api_get_game(
    room_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    try:
        return build_game_view(db, room_code, current_user.id)
    except RoomServiceError as exc:
        raise handle_room_error(exc) from exc


@router.post(
    "/{room_code}/trump",
    response_model=GameActionResponse,
    dependencies=[Depends(limit_general)],
    summary="Select Trump suit from initial 5 cards",
)
async def api_select_trump(
    room_code: str,
    body: SelectTrumpRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GameActionResponse:
    async with room_lock_manager.get_lock(room_code):
        try:
            result = select_trump(db, room_code, current_user, body.suit)
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        code = room_code.strip().upper()
        view = build_game_view(db, code, current_user.id)

    await ws_manager.broadcast_public(code, build_event(EVT_TRUMP_SELECTED, code, result))
    await _broadcast_private_states(code)
    return GameActionResponse(event=result, game_state=view)


@router.post(
    "/{room_code}/play-card",
    response_model=GameActionResponse,
    dependencies=[Depends(limit_general)],
    summary="Play a legal card on your turn",
)
async def api_play_card(
    room_code: str,
    body: PlayCardRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GameActionResponse:
    code = room_code.strip().upper()
    async with room_lock_manager.get_lock(code):
        try:
            result = play_card(
                db,
                code,
                current_user,
                body.card_code,
                expected_move_sequence=body.expected_move_sequence,
            )
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        view = build_game_view(db, code, current_user.id)

    await ws_manager.broadcast_public(code, build_event(EVT_CARD_PLAYED, code, result))
    if result.get("trick_completed"):
        await ws_manager.broadcast_public(
            code, build_event(EVT_TRICK_COMPLETED, code, result["completed_trick"])
        )
    if result.get("round_completed"):
        await ws_manager.broadcast_public(
            code,
            build_event(
                EVT_ROUND_COMPLETED,
                code,
                {
                    "winning_team": result["winning_team"],
                    "team_a_tricks": result["team_a_tricks"],
                    "team_b_tricks": result["team_b_tricks"],
                },
            ),
        )
        _schedule_vote_timeout(code)
    elif "next_turn_seat" in result:
        await ws_manager.broadcast_public(
            code, build_event(EVT_TURN_CHANGED, code, {"seat": result["next_turn_seat"]})
        )

    await _broadcast_private_states(code)

    if not result.get("round_completed"):
        pause = 1.5 if result.get("trick_completed") else 0.0
        asyncio.create_task(_drive_bot_turns_async(code, initial_pause=pause))

    return GameActionResponse(event=result, game_state=view)


@router.post("/{room_code}/round-vote", summary="Vote CONTINUE or END after a completed round")
async def api_round_vote(
    room_code: str,
    body: RoundVoteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    code = room_code.strip().upper()
    async with room_lock_manager.get_lock(code):
        try:
            vote_result = cast_round_vote(db, code, current_user, body.decision)
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc
        view = build_game_view(db, code, current_user.id)

    if vote_result.get("resolved"):
        room_lock_manager.cancel_vote_timeout_task(code)

    summary_payload: Dict[str, Any] | None = None
    if vote_result.get("outcome") == "END":
        room_obj = get_room_by_code(db, code)
        sess_obj = (
            db.query(GameSession)
            .filter(GameSession.room_id == room_obj.id)
            .order_by(GameSession.id.desc())
            .first()
        )
        if sess_obj is not None:
            summary_payload = build_final_session_summary(db, room_obj, sess_obj)

    await ws_manager.broadcast_public(
        code, build_event(EVT_VOTING_UPDATED, code, vote_result)
    )
    if vote_result.get("outcome") == "END":
        await ws_manager.broadcast_public(
            code,
            build_event(EVT_SESSION_COMPLETED, code, summary_payload or {"room_code": code}),
        )
    elif vote_result.get("outcome") == "CONTINUE":
        await _broadcast_private_states(code)
        asyncio.create_task(_drive_bot_turns_async(code))

    return {
        "status": "ok",
        "voting": vote_result,
        "game_state": view,
        "summary": summary_payload,
    }


@router.post("/{room_code}/end-session", summary="Host ends session and unlocks teams")
async def api_end_session(
    room_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    code = room_code.strip().upper()
    async with room_lock_manager.get_lock(code):
        try:
            summary = end_session_by_host(db, code, current_user)
        except RoomServiceError as exc:
            raise handle_room_error(exc) from exc

    room_lock_manager.cancel_vote_timeout_task(code)
    await ws_manager.broadcast_public(
        code, build_event(EVT_SESSION_COMPLETED, code, summary)
    )
    return {"status": "ok", "summary": summary}


@router.post("/{room_code}/reaction", summary="Send quick emoji reaction to game table")
async def api_reaction(
    room_code: str,
    body: EmojiReactionRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    code = room_code.strip().upper()
    evt = build_event(
        EVT_REACTION,
        code,
        {"user_id": current_user.id, "display_name": current_user.display_name, "emoji": body.emoji},
    )
    await ws_manager.broadcast_public(code, evt)
    return {"status": "ok", "event": evt}


@router.post("/{room_code}/chat", summary="Send quick chat message to game table")
async def api_quick_chat(
    room_code: str,
    body: QuickChatRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    code = room_code.strip().upper()
    evt = build_event(
        EVT_QUICK_CHAT,
        code,
        {"user_id": current_user.id, "display_name": current_user.display_name, "message": body.message},
    )
    await ws_manager.broadcast_public(code, evt)
    return {"status": "ok", "event": evt}
