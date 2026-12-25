"""Tests for Easy, Medium, and Hard AI bots verifying legality and fair observation."""

from __future__ import annotations

import pytest

from app.bots import BotDifficulty, BotObservation, create_bot
from app.game_engine.state import CourtPieceGameState, GamePhase


@pytest.mark.parametrize("difficulty", ["EASY", "MEDIUM", "HARD"])
def test_bot_plays_full_legal_round_without_hidden_info(difficulty: str):
    bots = [create_bot(BotDifficulty.parse(difficulty)) for _ in range(4)]
    state = CourtPieceGameState.new_round(round_number=1, dealer_seat=0)

    selector = state.trump_selector_seat
    obs = BotObservation.from_game_state(state, selector)
    # Ensure BotObservation contains zero hidden hands attribute
    assert not hasattr(obs, "hands")
    assert set(obs.hand) == set(state.hands[selector])

    trump = bots[selector].choose_trump(obs)
    assert trump in obs.available_trump_suits
    state.select_trump(selector, trump)

    moves = 0
    while state.phase == GamePhase.PLAYING:
        seat = state.current_turn_seat
        obs = BotObservation.from_game_state(state, seat)
        card = bots[seat].choose_card(obs)
        assert card in obs.legal_cards
        state.play_card(seat, card)
        moves += 1

    assert moves == 52
    assert len(state.completed_tricks) == 13
    assert state.team_a_tricks + state.team_b_tricks == 13
    assert state.winning_team in ("A", "B")
