"""Comprehensive unit tests for the Court Piece Game Engine."""

from __future__ import annotations

import pytest

from app.game_engine.dealing import (
    deal_first_stage,
    deal_remaining_stages,
    rotate_dealer,
    trump_selector_for_dealer,
)
from app.game_engine.deck import Card, Suit, create_deck, secure_shuffle
from app.game_engine.rules import is_legal_move, legal_cards_for_hand
from app.game_engine.scoring import partner_seat, team_for_seat
from app.game_engine.state import CourtPieceGameState, GameEngineError, GamePhase
from app.game_engine.tricks import TrickEntry, determine_trick_winner


def test_deck_has_52_unique_cards_and_13_per_suit():
    deck = create_deck()
    assert len(deck) == 52
    assert len({c.code for c in deck}) == 52
    for suit in Suit:
        assert sum(1 for c in deck if c.suit == suit) == 13
    shuffled = secure_shuffle(deck)
    assert len(shuffled) == 52
    assert {c.code for c in shuffled} == {c.code for c in deck}


def test_teams_sit_opposite():
    assert team_for_seat(0) == "A"
    assert team_for_seat(2) == "A"
    assert team_for_seat(1) == "B"
    assert team_for_seat(3) == "B"
    assert partner_seat(0) == 2
    assert partner_seat(1) == 3
    assert partner_seat(2) == 0
    assert partner_seat(3) == 1


def test_three_stage_deal_5_plus_4_plus_4():
    hands1, remaining = deal_first_stage(dealer_seat=0)
    assert len(remaining) == 32
    for seat in range(4):
        assert len(hands1[seat]) == 5

    final_hands, batches = deal_remaining_stages(hands1, remaining, dealer_seat=0)
    all_codes = []
    for seat in range(4):
        assert len(final_hands[seat]) == 13
        assert len(batches["stage_2"][seat]) == 4
        assert len(batches["stage_3"][seat]) == 4
        all_codes.extend(c.code for c in final_hands[seat])
    assert len(all_codes) == 52
    assert len(set(all_codes)) == 52


def test_dealer_rotation_and_trump_selector():
    assert trump_selector_for_dealer(0) == 1
    assert trump_selector_for_dealer(3) == 0
    assert rotate_dealer(0) == 1
    assert rotate_dealer(3) == 0


def test_trump_selection_must_come_from_initial_five_cards():
    state = CourtPieceGameState.new_round(round_number=1, dealer_seat=0)
    selector = state.trump_selector_seat
    allowed = state.get_available_trump_suits()
    assert len(allowed) >= 1

    # Wrong seat cannot select trump
    with pytest.raises(GameEngineError):
        state.select_trump((selector + 1) % 4, allowed[0])

    # Unavailable suit rejected if selector is missing one
    disallowed = [s for s in Suit if s not in allowed]
    if disallowed:
        with pytest.raises(GameEngineError):
            state.select_trump(selector, disallowed[0])

    # Valid selection deals remaining 4+4 cards and selector leads first trick
    info = state.select_trump(selector, allowed[0])
    assert info["trump_suit"] == allowed[0].value
    assert state.phase == GamePhase.PLAYING
    assert state.current_turn_seat == selector
    assert state.lead_seat == selector
    for s in range(4):
        assert len(state.hands[s]) == 13


def test_follow_suit_and_off_suit_rules():
    hand = [Card.from_code("AS"), Card.from_code("5S"), Card.from_code("KH")]
    legal = legal_cards_for_hand(hand, Suit.SPADES)
    assert {c.code for c in legal} == {"AS", "5S"}
    assert is_legal_move(hand, Card.from_code("AS"), Suit.SPADES)
    assert not is_legal_move(hand, Card.from_code("KH"), Suit.SPADES)

    # Void in diamonds -> any card including trump is legal
    legal_void = legal_cards_for_hand(hand, Suit.DIAMONDS)
    assert len(legal_void) == 3


def test_trick_winner_trump_and_lead_suit():
    # No trump played -> highest lead suit wins
    e1 = [
        TrickEntry(0, Card.from_code("10H")),
        TrickEntry(1, Card.from_code("AH")),
        TrickEntry(2, Card.from_code("AS")),  # off-suit non-trump
        TrickEntry(3, Card.from_code("KH")),
    ]
    assert determine_trick_winner(e1, Suit.CLUBS).seat == 1

    # Trump played -> highest trump beats Ace of lead suit
    e2 = [
        TrickEntry(0, Card.from_code("AH")),
        TrickEntry(1, Card.from_code("2C")),  # low trump
        TrickEntry(2, Card.from_code("5C")),  # higher trump
        TrickEntry(3, Card.from_code("KH")),
    ]
    assert determine_trick_winner(e2, Suit.CLUBS).seat == 2


def test_full_13_trick_round_and_private_view_isolation():
    state = CourtPieceGameState.new_round(round_number=1, dealer_seat=0)
    selector = state.trump_selector_seat
    trump = state.get_available_trump_suits()[0]
    state.select_trump(selector, trump)

    # Verify private view NEVER includes other players' cards
    view0 = state.public_view_for_seat(0)
    view1 = state.public_view_for_seat(1)
    hand0 = {c["code"] for c in view0["my_hand"]}
    hand1 = {c["code"] for c in view1["my_hand"]}
    assert hand0.isdisjoint(hand1)
    assert "hands" not in view0

    tricks_done = 0
    while state.phase == GamePhase.PLAYING:
        seat = state.current_turn_seat
        legal = state.get_legal_cards(seat)
        assert legal, "Active player must always have a legal card"
        # Out-of-turn move must fail (when next player still holds a card)
        other = (seat + 1) % 4
        if state.hands[other]:
            with pytest.raises(GameEngineError):
                state.play_card(other, state.hands[other][0])
        res = state.play_card(seat, legal[0])
        if res["trick_completed"]:
            tricks_done += 1
        # Test serialization round-trip mid-game
        state = CourtPieceGameState.deserialize(state.serialize())

    assert tricks_done == 13
    assert state.team_a_tricks + state.team_b_tricks == 13
    assert state.winning_team == ("A" if state.team_a_tricks >= 7 else "B")
    assert all(len(state.hands[s]) == 0 for s in range(4))
