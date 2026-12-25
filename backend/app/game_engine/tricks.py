"""Trick winner calculation for Court Piece."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from app.game_engine.deck import Card, Suit


@dataclass(frozen=True)
class TrickEntry:
    seat: int
    card: Card


def determine_trick_winner(entries: List[TrickEntry], trump_suit: Suit) -> TrickEntry:
    """
    Determine the winner of a trick:
    - First card establishes the lead suit.
    - If any Trump card is played, the highest-ranking Trump card wins.
    - Otherwise, the highest-ranking card of the lead suit wins.
    """
    if not entries:
        raise ValueError("Cannot determine winner of an empty trick")

    lead_suit = entries[0].card.suit
    best = entries[0]

    for entry in entries[1:]:
        best_is_trump = best.card.suit == trump_suit
        curr_is_trump = entry.card.suit == trump_suit

        if curr_is_trump and not best_is_trump:
            best = entry
        elif curr_is_trump and best_is_trump:
            if entry.card.strength > best.card.strength:
                best = entry
        elif not best_is_trump and entry.card.suit == lead_suit:
            if entry.card.strength > best.card.strength:
                best = entry

    return best


def determine_current_winning_seat(
    trick_cards: List[Tuple[int, Card]], trump_suit: Suit
) -> int:
    """Return the seat currently winning an in-progress trick."""
    entries = [TrickEntry(seat=s, card=c) for s, c in trick_cards]
    return determine_trick_winner(entries, trump_suit).seat
