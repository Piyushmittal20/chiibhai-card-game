"""Three-stage Court Piece dealing (5 + 4 + 4 cards per player) and dealer rotation."""

from __future__ import annotations

from typing import Dict, List

from app.game_engine.deck import Card, create_deck, secure_shuffle


NUM_PLAYERS = 4
FIRST_STAGE_COUNT = 5
SECOND_STAGE_COUNT = 4
THIRD_STAGE_COUNT = 4
TOTAL_CARDS_PER_PLAYER = FIRST_STAGE_COUNT + SECOND_STAGE_COUNT + THIRD_STAGE_COUNT  # 13


def next_seat(seat: int, direction: int = 1) -> int:
    """Return the next seat clockwise (direction=1) or counter-clockwise (-1)."""
    return (seat + direction) % NUM_PLAYERS


def rotate_dealer(current_dealer_seat: int, direction: int = 1) -> int:
    """Rotate dealer to the next seat for a new round."""
    return next_seat(current_dealer_seat, direction)


def trump_selector_for_dealer(dealer_seat: int, direction: int = 1) -> int:
    """The player immediately after the dealer selects the Trump suit."""
    return next_seat(dealer_seat, direction)


def deal_first_stage(
    dealer_seat: int,
    deck: List[Card] | None = None,
    direction: int = 1,
) -> tuple[Dict[int, List[Card]], List[Card]]:
    """
    Deal 5 cards to each of the 4 players starting after the dealer.
    Returns (hands_by_seat, remaining_deck_of_32_cards).
    """
    source_deck = list(deck) if deck is not None else secure_shuffle(create_deck())
    if len(source_deck) != 52:
        raise ValueError(f"Expected 52 cards in deck, got {len(source_deck)}")
    if len({c.code for c in source_deck}) != 52:
        raise ValueError("Deck contains duplicate cards")

    hands: Dict[int, List[Card]] = {seat: [] for seat in range(NUM_PLAYERS)}
    cursor = 0
    order = [next_seat(dealer_seat, direction * step) for step in range(1, NUM_PLAYERS + 1)]
    for seat in order:
        hands[seat].extend(source_deck[cursor : cursor + FIRST_STAGE_COUNT])
        cursor += FIRST_STAGE_COUNT

    return hands, source_deck[cursor:]


def deal_remaining_stages(
    hands: Dict[int, List[Card]],
    remaining_deck: List[Card],
    dealer_seat: int,
    direction: int = 1,
) -> tuple[Dict[int, List[Card]], Dict[str, Dict[int, List[str]]]]:
    """
    Deal Stage 2 (4 cards each) and Stage 3 (4 cards each) after Trump selection.
    Returns (updated_hands, stage_batches) so UI can animate 4+4 dealing cleanly.
    """
    expected_remaining = (SECOND_STAGE_COUNT + THIRD_STAGE_COUNT) * NUM_PLAYERS  # 32
    if len(remaining_deck) != expected_remaining:
        raise ValueError(
            f"Expected {expected_remaining} remaining cards, got {len(remaining_deck)}"
        )

    order = [next_seat(dealer_seat, direction * step) for step in range(1, NUM_PLAYERS + 1)]
    updated: Dict[int, List[Card]] = {seat: list(hands[seat]) for seat in range(NUM_PLAYERS)}
    cursor = 0

    stage2_batch: Dict[int, List[str]] = {}
    for seat in order:
        batch = remaining_deck[cursor : cursor + SECOND_STAGE_COUNT]
        updated[seat].extend(batch)
        stage2_batch[seat] = [c.code for c in batch]
        cursor += SECOND_STAGE_COUNT

    stage3_batch: Dict[int, List[str]] = {}
    for seat in order:
        batch = remaining_deck[cursor : cursor + THIRD_STAGE_COUNT]
        updated[seat].extend(batch)
        stage3_batch[seat] = [c.code for c in batch]
        cursor += THIRD_STAGE_COUNT

    for seat in range(NUM_PLAYERS):
        if len(updated[seat]) != TOTAL_CARDS_PER_PLAYER:
            raise ValueError(
                f"Seat {seat} received {len(updated[seat])} cards instead of {TOTAL_CARDS_PER_PLAYER}"
            )

    return updated, {"stage_2": stage2_batch, "stage_3": stage3_batch}
