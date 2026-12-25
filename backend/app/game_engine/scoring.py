"""Team assignment and round scoring rules for Court Piece."""

from __future__ import annotations

from typing import Optional

TOTAL_TRICKS_PER_ROUND = 13
TRICKS_TO_WIN_ROUND = 7


def team_for_seat(seat: int) -> str:
    """
    Teammates sit opposite each other:
    - Team A: seats 0 and 2
    - Team B: seats 1 and 3
    """
    if seat not in (0, 1, 2, 3):
        raise ValueError(f"Seat must be in 0..3, got {seat}")
    return "A" if seat % 2 == 0 else "B"


def partner_seat(seat: int) -> int:
    """Return the teammate's seat (directly opposite)."""
    if seat not in (0, 1, 2, 3):
        raise ValueError(f"Seat must be in 0..3, got {seat}")
    return (seat + 2) % 4


def calculate_round_winner(team_a_tricks: int, team_b_tricks: int) -> Optional[str]:
    """
    Return 'A' or 'B' once a team wins >= 7 tricks, or None if round is not finished.
    For a complete 13-trick round, exactly one team has >= 7 tricks.
    """
    if team_a_tricks + team_b_tricks < TOTAL_TRICKS_PER_ROUND:
        return None
    if team_a_tricks >= TRICKS_TO_WIN_ROUND:
        return "A"
    if team_b_tricks >= TRICKS_TO_WIN_ROUND:
        return "B"
    raise ValueError(
        f"Invalid trick totals: A={team_a_tricks}, B={team_b_tricks}"
    )
