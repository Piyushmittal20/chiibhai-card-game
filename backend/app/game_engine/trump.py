"""Trump suit eligibility and validation."""

from __future__ import annotations

from typing import List

from app.game_engine.deck import Card, Suit


def available_trump_suits(initial_hand: List[Card]) -> List[Suit]:
    """
    Return the suits present in the selector's initial 5 cards in canonical order.
    Only these suits may be selected as Trump.
    """
    present = {card.suit for card in initial_hand}
    return [suit for suit in Suit if suit in present]


def validate_trump_selection(initial_hand: List[Card], chosen_suit: Suit) -> None:
    """Raise ValueError if chosen_suit is not present in the selector's initial 5 cards."""
    allowed = available_trump_suits(initial_hand)
    if chosen_suit not in allowed:
        allowed_names = ", ".join(s.value for s in allowed)
        raise ValueError(
            f"Cannot select {chosen_suit.value} as Trump. "
            f"Available suits from initial 5 cards: {allowed_names}"
        )
