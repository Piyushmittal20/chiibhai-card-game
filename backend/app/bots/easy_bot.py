"""Easy AI Bot: selects random legal cards and valid Trump."""

from __future__ import annotations

import random
from typing import Optional

from app.bots.base_bot import BaseBot, BotDifficulty, BotObservation
from app.game_engine.deck import Card, Suit


class EasyBot(BaseBot):
    difficulty = BotDifficulty.EASY

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)

    def choose_trump(self, observation: BotObservation) -> Suit:
        choices = observation.available_trump_suits
        if not choices:
            raise ValueError("No available suits for Trump selection")
        return self._rng.choice(choices)

    def choose_card(self, observation: BotObservation) -> Card:
        legal = observation.legal_cards
        if not legal:
            raise ValueError("No legal cards available")
        return self._rng.choice(legal)
