"""Server-authoritative Court Piece game session, voting, bot loop, and reconnect service."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.bots.base_bot import BotObservation
from app.bots.bot_manager import create_bot
from app.core.logging_config import get_logger
from app.game_engine.dealing import rotate_dealer
from app.game_engine.deck import Card, Suit
from app.game_engine.state import CourtPieceGameState, GameEngineError, GamePhase
from app.models.game_round import GameRound, GameStateRecord, TrickRecord
from app.models.game_session import GameSession, SessionVote
from app.models.room import Room, RoomPlayer
from app.models.user import User
from app.services.room_service import RoomServiceError, get_room_by_code
from app.services.statistics_service import (
    record_round_stats,
    record_session_completed_stats,
)

logger = get_logger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _snapshot_roster(room: Room) -> List[Dict[str, Any]]:
    return [
        {
            "player_id": p.id,
            "user_id": p.user_id,
            "display_name": p.display_name,
            "profile_picture": p.profile_picture,
            "player_seat": p.player_seat,
            "team": p.team,
            "is_bot": p.is_bot,
            "bot_difficulty": p.bot_difficulty,
            "bot_substituted": p.bot_substituted,
            "connection_status": p.connection_status,
            "is_host": (p.user_id == room.host_user_id and not p.is_bot),
        }
        for p in sorted(room.players, key=lambda x: x.player_seat)
    ]


def _get_active_session(db: Session, room: Room) -> GameSession:
    sess = (
        db.query(GameSession)
        .filter(
            GameSession.room_id == room.id,
            GameSession.status.in_(("ACTIVE", "VOTING")),
        )
        .order_by(GameSession.id.desc())
        .first()
    )
    if sess is None:
        raise RoomServiceError("No active game session for this room", status_code=404)
    return sess


def _get_latest_session(db: Session, room: Room) -> GameSession:
    sess = (
        db.query(GameSession)
        .filter(GameSession.room_id == room.id)
        .order_by(GameSession.id.desc())
        .first()
    )
    if sess is None:
        raise RoomServiceError("No game session found for this room", status_code=404)
    return sess


def _get_current_round(db: Session, session: GameSession) -> GameRound:
    rnd = (
        db.query(GameRound)
        .filter(GameRound.session_id == session.id)
        .order_by(GameRound.round_number.desc())
        .first()
    )
    if rnd is None:
        raise RoomServiceError("No round found for active session", status_code=404)
    return rnd


def _load_state(db: Session, game_round: GameRound) -> CourtPieceGameState:
    rec = (
        db.query(GameStateRecord)
        .filter(GameStateRecord.round_id == game_round.id)
        .first()
    )
    if rec is None:
        raise RoomServiceError("Missing persisted game state record", status_code=500)
    return CourtPieceGameState.deserialize(rec.state_json)


def _save_state(
    db: Session, game_round: GameRound, state: CourtPieceGameState
) -> None:
    rec = (
        db.query(GameStateRecord)
        .filter(GameStateRecord.round_id == game_round.id)
        .first()
    )
    serialized = state.serialize()
    if rec is None:
        db.add(GameStateRecord(round_id=game_round.id, state_json=serialized))
    else:
        rec.state_json = serialized
        rec.updated_at = _utcnow()


def _player_for_user(room: Room, user_id: int) -> Optional[RoomPlayer]:
    return next((p for p in room.players if p.user_id == user_id), None)


def _player_for_seat(room: Room, seat: int) -> Optional[RoomPlayer]:
    return next((p for p in room.players if p.player_seat == seat), None)


def _is_seat_bot_controlled(player: RoomPlayer) -> bool:
    return bool(player.is_bot or player.bot_substituted)


def build_game_view(
    db: Session, room_code: str, viewer_user_id: Optional[int]
) -> Dict[str, Any]:
    """
    Build the complete player-safe game view for `viewer_user_id`.
    CRITICAL: Never leaks hidden opponent or teammate cards.
    """
    room = get_room_by_code(db, room_code)
    sess = _get_latest_session(db, room)
    game_round = _get_current_round(db, sess)
    state = _load_state(db, game_round)

    viewer_player = (
        _player_for_user(room, viewer_user_id) if viewer_user_id is not None else None
    )
    viewer_seat = viewer_player.player_seat if viewer_player else None
    engine_view = state.public_view_for_seat(viewer_seat)

    votes_rows = (
        db.query(SessionVote)
        .filter(
            SessionVote.session_id == sess.id,
            SessionVote.round_number == game_round.round_number,
        )
        .all()
    )
    votes_summary = _format_votes_summary(room, sess, game_round.round_number, votes_rows)

    completed_rounds = [
        {
            "round_number": r.round_number,
            "dealer_seat": r.dealer_seat,
            "trump_suit": r.trump_suit,
            "team_a_tricks": r.team_a_tricks,
            "team_b_tricks": r.team_b_tricks,
            "winning_team": r.winning_team,
            "status": r.status,
        }
        for r in sess.rounds
    ]

    return {
        "room_code": room.room_code,
        "room_status": room.status,
        "teams_locked": room.teams_locked,
        "is_practice": room.is_practice,
        "session_id": sess.id,
        "session_status": sess.status,
        "team_a_rounds_won": sess.team_a_rounds_won,
        "team_b_rounds_won": sess.team_b_rounds_won,
        "team_a_total_tricks": sess.team_a_total_tricks,
        "team_b_total_tricks": sess.team_b_total_tricks,
        "rounds_history": completed_rounds,
        "players": _snapshot_roster(room),
        "voting": votes_summary,
        "game": engine_view,
    }


def _format_votes_summary(
    room: Room,
    session: GameSession,
    round_number: int,
    votes_rows: List[SessionVote],
) -> Dict[str, Any]:
    eligible = [
        p
        for p in room.players
        if not p.is_bot and not p.bot_substituted and p.user_id is not None
    ]
    eligible_ids = {p.user_id for p in eligible}
    active_votes = [v for v in votes_rows if v.player_id in eligible_ids]
    cont = sum(1 for v in active_votes if v.decision == "CONTINUE")
    end = sum(1 for v in active_votes if v.decision == "END")
    return {
        "round_number": round_number,
        "votes": [
            {
                "player_id": v.player_id,
                "decision": v.decision,
                "voted_at": v.voted_at.isoformat(),
            }
            for v in active_votes
        ],
        "continue_count": cont,
        "end_count": end,
        "eligible_voters": len(eligible),
        "resolved": session.status != "VOTING",
        "outcome": (
            "ENDED"
            if session.status == "COMPLETED"
            else ("CONTINUED" if session.status == "ACTIVE" and session.current_round_number > round_number else None)
        ),
    }


def _create_round_record(
    db: Session,
    session: GameSession,
    round_number: int,
    dealer_seat: int,
    deck: Optional[List[Card]] = None,
) -> tuple[GameRound, CourtPieceGameState]:
    state = CourtPieceGameState.new_round(
        round_number=round_number,
        dealer_seat=dealer_seat,
        deck=deck,
    )
    game_round = GameRound(
        session_id=session.id,
        round_number=round_number,
        dealer_seat=dealer_seat,
        trump_selector_seat=state.trump_selector_seat,
        status=state.phase.value,
    )
    db.add(game_round)
    db.flush()
    _save_state(db, game_round, state)
    return game_round, state


def start_game(
    db: Session,
    room_code: str,
    host: User,
    deck: Optional[List[Card]] = None,
) -> tuple[Room, GameSession, GameRound, CourtPieceGameState]:
    """Start a new game session, locking teams permanently for the session."""
    room = get_room_by_code(db, room_code)
    if room.host_user_id != host.id:
        raise RoomServiceError("Only the room host can start the game", status_code=403)
    if room.status == "PLAYING":
        raise RoomServiceError("Game is already in progress", status_code=409)
    if len(room.players) != 4:
        raise RoomServiceError(
            f"Exactly 4 players are required to start (currently {len(room.players)}/4)",
            status_code=409,
        )
    team_a = [p for p in room.players if p.team == "A"]
    team_b = [p for p in room.players if p.team == "B"]
    if len(team_a) != 2 or len(team_b) != 2:
        raise RoomServiceError(
            "Both Team A and Team B must have exactly 2 players to start",
            status_code=409,
        )

    # Lock teams for the entire multi-round session
    room.status = "PLAYING"
    room.teams_locked = True

    roster = _snapshot_roster(room)
    session = GameSession(
        room_id=room.id,
        status="ACTIVE",
        current_round_number=1,
        current_dealer_seat=0,
        roster_snapshot_json=json.dumps(roster),
    )
    db.add(session)
    db.flush()

    game_round, state = _create_round_record(
        db, session, round_number=1, dealer_seat=0, deck=deck
    )
    db.commit()
    db.refresh(room)
    db.refresh(session)
    return room, session, game_round, state


def _apply_trump_selection(
    db: Session,
    room: Room,
    session: GameSession,
    game_round: GameRound,
    state: CourtPieceGameState,
    seat: int,
    suit: Suit,
) -> Dict[str, Any]:
    try:
        result = state.select_trump(seat, suit)
    except GameEngineError as exc:
        raise RoomServiceError(str(exc), status_code=400) from exc

    game_round.trump_suit = suit.value
    game_round.status = state.phase.value
    _save_state(db, game_round, state)
    db.commit()
    return result


def select_trump(
    db: Session, room_code: str, user: User, suit_str: str
) -> Dict[str, Any]:
    room = get_room_by_code(db, room_code)
    session = _get_active_session(db, room)
    game_round = _get_current_round(db, session)
    state = _load_state(db, game_round)

    player = _player_for_user(room, user.id)
    if player is None:
        raise RoomServiceError("You are not a player in this room", status_code=403)
    if player.bot_substituted:
        raise RoomServiceError(
            "A bot is temporarily controlling your seat. Reclaim control at the next turn boundary.",
            status_code=409,
        )

    try:
        suit = Suit.from_code(suit_str)
    except ValueError as exc:
        raise RoomServiceError(str(exc), status_code=400) from exc

    return _apply_trump_selection(db, room, session, game_round, state, player.player_seat, suit)


def _apply_card_play(
    db: Session,
    room: Room,
    session: GameSession,
    game_round: GameRound,
    state: CourtPieceGameState,
    seat: int,
    card: Card,
) -> Dict[str, Any]:
    try:
        result = state.play_card(seat, card)
    except GameEngineError as exc:
        raise RoomServiceError(str(exc), status_code=400) from exc

    if result.get("trick_completed"):
        ct = result["completed_trick"]
        db.add(
            TrickRecord(
                round_id=game_round.id,
                trick_number=ct["trick_number"],
                lead_seat=ct["lead_seat"],
                lead_suit=ct["lead_suit"],
                cards_json=json.dumps(ct["cards"]),
                winning_seat=ct["winning_seat"],
                winning_team=ct["winning_team"],
            )
        )
        game_round.team_a_tricks = state.team_a_tricks
        game_round.team_b_tricks = state.team_b_tricks

    if result.get("round_completed"):
        game_round.winning_team = state.winning_team
        game_round.status = "COMPLETED"
        game_round.completed_at = _utcnow()

        session.team_a_total_tricks += state.team_a_tricks
        session.team_b_total_tricks += state.team_b_tricks
        if state.winning_team == "A":
            session.team_a_rounds_won += 1
        elif state.winning_team == "B":
            session.team_b_rounds_won += 1

        session.status = "VOTING"
        session.voting_started_at = _utcnow()

        # Update human player stats for this round
        tricks_by_seat = {s: 0 for s in range(4)}
        for trick in state.completed_tricks:
            tricks_by_seat[trick.winning_seat] += 1
        record_round_stats(db, _snapshot_roster(room), state.winning_team or "", tricks_by_seat)

    _save_state(db, game_round, state)
    db.commit()
    return result


def play_card(
    db: Session,
    room_code: str,
    user: User,
    card_code: str,
    expected_move_sequence: Optional[int] = None,
) -> Dict[str, Any]:
    room = get_room_by_code(db, room_code)
    session = _get_active_session(db, room)
    game_round = _get_current_round(db, session)
    state = _load_state(db, game_round)

    player = _player_for_user(room, user.id)
    if player is None:
        raise RoomServiceError("You are not a player in this room", status_code=403)
    if player.bot_substituted:
        raise RoomServiceError(
            "A bot is temporarily playing for your seat. Reconnect to reclaim control.",
            status_code=409,
        )
    if (
        expected_move_sequence is not None
        and expected_move_sequence != state.move_sequence
    ):
        raise RoomServiceError(
            "Game state has already advanced. Please refresh before playing.",
            status_code=409,
        )

    try:
        card = Card.from_code(card_code)
    except ValueError as exc:
        raise RoomServiceError(str(exc), status_code=400) from exc

    return _apply_card_play(db, room, session, game_round, state, player.player_seat, card)


def run_bot_turns_step(db: Session, room_code: str) -> Optional[Dict[str, Any]]:
    """
    Execute AT MOST ONE bot action if the current active seat is controlled by a bot
    (either a permanent AI bot or a temporarily bot-substituted disconnected human).
    Returns the event payload dict if a bot acted, else None.
    """
    room = get_room_by_code(db, room_code)
    if room.status != "PLAYING":
        return None
    sess = (
        db.query(GameSession)
        .filter(GameSession.room_id == room.id, GameSession.status == "ACTIVE")
        .order_by(GameSession.id.desc())
        .first()
    )
    if sess is None:
        return None
    game_round = _get_current_round(db, sess)
    state = _load_state(db, game_round)

    if state.phase == GamePhase.ROUND_COMPLETE:
        return None

    active_seat = (
        state.trump_selector_seat
        if state.phase == GamePhase.TRUMP_SELECTION
        else state.current_turn_seat
    )
    player = _player_for_seat(room, active_seat)
    if player is None or not _is_seat_bot_controlled(player):
        return None

    bot = create_bot(player.bot_difficulty or room.bot_difficulty)
    # Build STRICTLY fair observation (zero hidden opponent cards)
    observation = BotObservation.from_game_state(state, active_seat)

    if state.phase == GamePhase.TRUMP_SELECTION:
        chosen_suit = bot.choose_trump(observation)
        res = _apply_trump_selection(db, room, sess, game_round, state, active_seat, chosen_suit)
        return {"action": "trump_selected", "result": res, "bot_seat": active_seat}

    chosen_card = bot.choose_card(observation)
    res = _apply_card_play(db, room, sess, game_round, state, active_seat, chosen_card)
    return {"action": "card_played", "result": res, "bot_seat": active_seat}


def run_all_pending_bot_turns(
    db: Session, room_code: str, max_steps: int = 60
) -> List[Dict[str, Any]]:
    """Run consecutive bot actions synchronously (handy for tests & instant catch-up)."""
    events: List[Dict[str, Any]] = []
    for _ in range(max_steps):
        evt = run_bot_turns_step(db, room_code)
        if evt is None:
            break
        events.append(evt)
    return events


def cast_round_vote(
    db: Session,
    room_code: str,
    user: User,
    decision: str,
) -> Dict[str, Any]:
    """
    Record a human player's CONTINUE / END vote after a completed round.
    - Bots do NOT vote.
    - Majority wins.
    - Tie is decided by the host's vote.
    """
    room = get_room_by_code(db, room_code)
    session = _get_active_session(db, room)
    if session.status != "VOTING":
        raise RoomServiceError("Voting is only available after a round completes", status_code=409)

    player = _player_for_user(room, user.id)
    if player is None:
        raise RoomServiceError("You are not a player in this room", status_code=403)
    if player.is_bot:
        raise RoomServiceError("Bots do not vote", status_code=400)

    normalized = decision.strip().upper()
    if normalized not in ("CONTINUE", "END"):
        raise RoomServiceError("Decision must be CONTINUE or END", status_code=400)

    round_num = session.current_round_number
    existing = (
        db.query(SessionVote)
        .filter(
            SessionVote.session_id == session.id,
            SessionVote.round_number == round_num,
            SessionVote.player_id == user.id,
        )
        .first()
    )
    if existing:
        existing.decision = normalized
        existing.voted_at = _utcnow()
    else:
        db.add(
            SessionVote(
                session_id=session.id,
                round_number=round_num,
                player_id=user.id,
                decision=normalized,
            )
        )
    db.commit()

    return evaluate_votes(db, room, session, force_resolve=False)


def evaluate_votes(
    db: Session,
    room: Room,
    session: GameSession,
    force_resolve: bool = False,
) -> Dict[str, Any]:
    round_num = session.current_round_number
    votes = (
        db.query(SessionVote)
        .filter(
            SessionVote.session_id == session.id,
            SessionVote.round_number == round_num,
        )
        .all()
    )
    eligible = [
        p
        for p in room.players
        if not p.is_bot and not p.bot_substituted and p.user_id is not None
    ]
    eligible_ids = {p.user_id for p in eligible}
    valid_votes = [v for v in votes if v.player_id in eligible_ids]

    cont = sum(1 for v in valid_votes if v.decision == "CONTINUE")
    end = sum(1 for v in valid_votes if v.decision == "END")
    total_eligible = len(eligible)

    outcome: Optional[str] = None
    # Resolve if all eligible humans voted, strict majority achieved, or timeout forced
    strict_majority = (total_eligible // 2) + 1 if total_eligible > 0 else 1
    if total_eligible == 0:
        outcome = "END"
    elif cont >= strict_majority:
        outcome = "CONTINUE"
    elif end >= strict_majority:
        outcome = "END"
    elif len(valid_votes) >= total_eligible or force_resolve:
        if cont > end:
            outcome = "CONTINUE"
        elif end > cont:
            outcome = "END"
        else:
            # Tie-breaker: host's decision
            host_vote = next((v for v in valid_votes if v.player_id == room.host_user_id), None)
            outcome = host_vote.decision if host_vote else "CONTINUE"

    if outcome == "CONTINUE":
        _start_next_round(db, room, session)
    elif outcome == "END":
        _finalize_session(db, room, session)

    db.refresh(session)
    return {
        "round_number": round_num,
        "continue_count": cont,
        "end_count": end,
        "eligible_voters": total_eligible,
        "resolved": outcome is not None,
        "outcome": outcome,
    }


def _start_next_round(db: Session, room: Room, session: GameSession) -> GameRound:
    """
    Start the next consecutive round:
    - Teams & seats remain LOCKED and unchanged.
    - Dealer rotates clockwise.
    - Cumulative session score is preserved.
    """
    next_round_num = session.current_round_number + 1
    next_dealer = rotate_dealer(session.current_dealer_seat)
    session.current_round_number = next_round_num
    session.current_dealer_seat = next_dealer
    session.status = "ACTIVE"
    session.voting_started_at = None

    game_round, _ = _create_round_record(
        db, session, round_number=next_round_num, dealer_seat=next_dealer
    )
    db.commit()
    return game_round


def _finalize_session(db: Session, room: Room, session: GameSession) -> None:
    """Complete the game session, update player stats, and UNLOCK teams."""
    session.status = "COMPLETED"
    session.session_end = _utcnow()
    session.voting_started_at = None

    roster = _snapshot_roster(room)
    session.roster_snapshot_json = json.dumps(roster)
    record_session_completed_stats(db, session, roster)

    # Unlock teams and return room to LOBBY for the next session
    room.status = "LOBBY"
    room.teams_locked = False
    for p in room.players:
        if p.bot_substituted:
            p.bot_substituted = False
            p.connection_status = "OFFLINE"
        if not p.is_bot:
            p.ready_status = p.user_id == room.host_user_id

    db.commit()


def end_session_by_host(db: Session, room_code: str, user: User) -> Dict[str, Any]:
    """Allow host to end an active or voting session directly (or trigger summary)."""
    room = get_room_by_code(db, room_code)
    if room.host_user_id != user.id:
        raise RoomServiceError("Only the room host can end the session directly", status_code=403)
    session = _get_active_session(db, room)
    _finalize_session(db, room, session)
    return build_final_session_summary(db, room, session)


def build_final_session_summary(
    db: Session, room: Room, session: GameSession
) -> Dict[str, Any]:
    roster = json.loads(session.roster_snapshot_json) if session.roster_snapshot_json else _snapshot_roster(room)
    winning_team = None
    if session.team_a_rounds_won > session.team_b_rounds_won:
        winning_team = "A"
    elif session.team_b_rounds_won > session.team_a_rounds_won:
        winning_team = "B"
    completed_rounds = [r for r in session.rounds if r.status == "COMPLETED"]
    return {
        "session_id": session.id,
        "room_code": room.room_code,
        "status": session.status,
        "winning_team": winning_team,
        "rounds_played": len(completed_rounds),
        "team_a_rounds_won": session.team_a_rounds_won,
        "team_b_rounds_won": session.team_b_rounds_won,
        "team_a_total_tricks": session.team_a_total_tricks,
        "team_b_total_tricks": session.team_b_total_tricks,
        "teams_unlocked": not room.teams_locked,
        "players": roster,
    }


def mark_player_disconnected(db: Session, room_code: str, user_id: int) -> Optional[RoomPlayer]:
    room = get_room_by_code(db, room_code)
    player = _player_for_user(room, user_id)
    if player is None:
        return None
    player.connection_status = "RECONNECTING" if room.status == "PLAYING" else "OFFLINE"
    player.disconnected_at = _utcnow()
    db.commit()
    db.refresh(player)
    return player


def activate_bot_for_player(db: Session, room_code: str, user_id: int) -> Optional[RoomPlayer]:
    room = get_room_by_code(db, room_code)
    if room.status != "PLAYING":
        return None
    player = _player_for_user(room, user_id)
    if player is None or player.connection_status == "ONLINE":
        return None
    player.bot_substituted = True
    player.bot_difficulty = player.bot_difficulty or room.bot_difficulty
    player.connection_status = "BOT"
    db.commit()
    db.refresh(player)
    return player


def mark_player_reconnected(db: Session, room_code: str, user_id: int) -> Optional[RoomPlayer]:
    room = get_room_by_code(db, room_code)
    player = _player_for_user(room, user_id)
    if player is None:
        return None
    was_bot = player.bot_substituted
    player.bot_substituted = False
    player.connection_status = "ONLINE"
    player.disconnected_at = None
    db.commit()
    db.refresh(player)
    if was_bot:
        logger.info("Player %s reclaimed control from bot in room %s", user_id, room_code)
    return player
