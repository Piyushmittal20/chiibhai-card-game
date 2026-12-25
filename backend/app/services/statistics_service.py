"""Player statistics, match history, and leaderboard service."""

from __future__ import annotations

import json
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models.game_session import GameSession
from app.models.room import Room
from app.models.user import PlayerStatistics, User
from app.schemas.player import (
    LeaderboardEntry,
    MatchHistoryItem,
    PlayerStatsResponse,
)


def get_or_create_stats(db: Session, user_id: int) -> PlayerStatistics:
    stats = (
        db.query(PlayerStatistics)
        .filter(PlayerStatistics.user_id == user_id)
        .first()
    )
    if stats is None:
        stats = PlayerStatistics(user_id=user_id)
        db.add(stats)
        db.flush()
    return stats


def record_round_stats(
    db: Session,
    roster: List[Dict],
    winning_team: str,
    tricks_by_seat: Dict[int, int],
) -> None:
    """Increment rounds_won and tricks_won for human players after a completed round."""
    for player in roster:
        user_id = player.get("user_id")
        if user_id is None or player.get("is_bot"):
            continue
        seat = int(player["player_seat"])
        stats = get_or_create_stats(db, int(user_id))
        stats.tricks_won += tricks_by_seat.get(seat, 0)
        if player.get("team") == winning_team:
            stats.rounds_won += 1


def record_session_completed_stats(
    db: Session, session: GameSession, roster: List[Dict]
) -> None:
    """Increment games_played, games_won, and recompute win_percentage."""
    if session.team_a_rounds_won > session.team_b_rounds_won:
        winning_team = "A"
    elif session.team_b_rounds_won > session.team_a_rounds_won:
        winning_team = "B"
    else:
        winning_team = None

    seen_users = set()
    for player in roster:
        user_id = player.get("user_id")
        if user_id is None or player.get("is_bot") or user_id in seen_users:
            continue
        seen_users.add(user_id)
        stats = get_or_create_stats(db, int(user_id))
        stats.games_played += 1
        if winning_team and player.get("team") == winning_team:
            stats.games_won += 1
        stats.win_percentage = (
            round((stats.games_won / stats.games_played) * 100.0, 2)
            if stats.games_played > 0
            else 0.0
        )


def build_stats_response(db: Session, user_id: int) -> PlayerStatsResponse:
    stats = get_or_create_stats(db, user_id)
    db.commit()
    return PlayerStatsResponse(
        user_id=stats.user_id,
        games_played=stats.games_played,
        games_won=stats.games_won,
        rounds_won=stats.rounds_won,
        tricks_won=stats.tricks_won,
        win_percentage=stats.win_percentage,
    )


def get_match_history(db: Session, user_id: int, limit: int = 25) -> List[MatchHistoryItem]:
    sessions = (
        db.query(GameSession, Room)
        .join(Room, Room.id == GameSession.room_id)
        .order_by(GameSession.session_start.desc())
        .limit(100)
        .all()
    )
    items: List[MatchHistoryItem] = []
    for sess, room in sessions:
        if not sess.roster_snapshot_json:
            continue
        try:
            roster = json.loads(sess.roster_snapshot_json)
        except json.JSONDecodeError:
            continue
        mine = next((p for p in roster if p.get("user_id") == user_id), None)
        if mine is None:
            continue
        my_team = mine.get("team")
        won = None
        if sess.status == "COMPLETED":
            if sess.team_a_rounds_won > sess.team_b_rounds_won:
                won = my_team == "A"
            elif sess.team_b_rounds_won > sess.team_a_rounds_won:
                won = my_team == "B"
        completed_rounds = sum(1 for r in sess.rounds if r.status == "COMPLETED")
        items.append(
            MatchHistoryItem(
                session_id=sess.id,
                room_code=room.room_code,
                status=sess.status,
                played_at=sess.session_start,
                ended_at=sess.session_end,
                rounds_played=completed_rounds,
                team_a_rounds_won=sess.team_a_rounds_won,
                team_b_rounds_won=sess.team_b_rounds_won,
                team_a_total_tricks=sess.team_a_total_tricks,
                team_b_total_tricks=sess.team_b_total_tricks,
                my_team=my_team,
                won=won,
            )
        )
        if len(items) >= limit:
            break
    return items


def get_leaderboard(db: Session, limit: int = 50) -> List[LeaderboardEntry]:
    rows = (
        db.query(User, PlayerStatistics)
        .join(PlayerStatistics, PlayerStatistics.user_id == User.id)
        .order_by(
            PlayerStatistics.games_won.desc(),
            PlayerStatistics.rounds_won.desc(),
            PlayerStatistics.win_percentage.desc(),
            PlayerStatistics.tricks_won.desc(),
        )
        .limit(limit)
        .all()
    )
    return [
        LeaderboardEntry(
            rank=idx + 1,
            user_id=user.id,
            display_name=user.display_name,
            profile_picture=user.profile_picture,
            games_played=stats.games_played,
            games_won=stats.games_won,
            rounds_won=stats.rounds_won,
            tricks_won=stats.tricks_won,
            win_percentage=stats.win_percentage,
        )
        for idx, (user, stats) in enumerate(rows)
    ]
