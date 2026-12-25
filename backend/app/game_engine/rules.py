"""Legal card validation rules for Court Piece."""

from __future__ import annotations

from typing import List, Optional

from app.game_engine.deck import Card, Suit


def legal_cards_for_hand(hand: List[Card], lead_suit: Optional[Suit]) -> List[Card]:
    """
    Determine legal cards a player may play:
    - If leading a trick (lead_suit is None): any card in hand is legal.
    - If following: must play lead_suit if at least one card of that suit is held.
    - If void in lead_suit: may play any card (including Trump).
    """
    if not hand:
        return []
    if lead_suit is None:
        return list(hand)
    matching = [card for card in hand if card.suit == lead_suit]
    return matching if matching else list(hand)


def is_legal_move(hand: List[Card], card: Card, lead_suit: Optional[Suit]) -> bool:
    """Return True iff `card` is in `hand` and obeys follow-suit rules."""
    if card not in hand:
        return False
    return card in legal_cards_for_hand(hand, lead_suit)


def validate_card_play(hand: List[Card], card: Card, lead_suit: Optional[Suit]) -> None:
    """Raise ValueError describing why `card` cannot legally be played."""
    if card not in hand:
        raise ValueError(f"Card {card.code} is not in the player's hand")
    if lead_suit is not None and card.suit != lead_suit:
        has_lead = any(c.suit == lead_suit for c in hand)
        if has_lead:
            raise ValueError(
                f"Must follow lead suit {lead_suit.value}; cannot play {card.code}"
            )
