"""Base bot interface and strictly fair BotObservation (zero hidden opponent cards)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple

from app.game_engine.deck import Card, Suit
from app.game_engine.rules import legal_cards_for_hand
from app.game_engine.scoring import partner_seat, team_for_seat
from app.game_engine.state import CompletedTrick, CourtPieceGameState, PlayedCard
from app.game_engine.tricks import TrickEntry, determine_trick_winner
from app.game_engine.trump import available_trump_suits


class BotDifficulty(str, Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"

    @classmethod
    def parse(cls, raw: str | None) -> "BotDifficulty":
        if not raw:
            return cls.MEDIUM
        try:
            return cls(raw.strip().upper())
        except ValueError:
            return cls.MEDIUM


@dataclass(frozen=True)
class BotObservation:
    """
    Strictly public information plus the bot's own private hand.
    Opponents' and teammate's unplayed cards are NEVER exposed here.
    """

    seat: int
    team: str
    partner: int
    hand: Tuple[Card, ...]
    hand_counts: Dict[int, int]
    trump_suit: Optional[Suit]
    current_trick: Tuple[PlayedCard, ...]
    completed_tricks: Tuple[CompletedTrick, ...]
    team_a_tricks: int
    team_b_tricks: int
    direction: int = 1

    @property
    def lead_suit(self) -> Optional[Suit]:
        if not self.current_trick:
            return None
        return self.current_trick[0].card.suit

    @property
    def legal_cards(self) -> List[Card]:
        return legal_cards_for_hand(list(self.hand), self.lead_suit)

    @property
    def available_trump_suits(self) -> List[Suit]:
        return available_trump_suits(list(self.hand))

    def played_cards(self) -> Set[Card]:
        cards: Set[Card] = set()
        for trick in self.completed_tricks:
            for pc in trick.cards:
                cards.add(pc.card)
        for pc in self.current_trick:
            cards.add(pc.card)
        return cards

    def inferred_voids(self) -> Dict[int, Set[Suit]]:
        """
        Deduce suits each player is confirmed void in based solely on observed
        failures to follow the lead suit.
        """
        voids: Dict[int, Set[Suit]] = {s: set() for s in range(4)}
        for trick in self.completed_tricks:
            lead = trick.lead_suit
            for pc in trick.cards[1:]:
                if pc.card.suit != lead:
                    voids[pc.seat].add(lead)
        if self.current_trick:
            lead = self.current_trick[0].card.suit
            for pc in self.current_trick[1:]:
                if pc.card.suit != lead:
                    voids[pc.seat].add(lead)
        return voids

    def current_winning_entry(self) -> Optional[TrickEntry]:
        if not self.current_trick or self.trump_suit is None:
            return None
        entries = [TrickEntry(seat=pc.seat, card=pc.card) for pc in self.current_trick]
        return determine_trick_winner(entries, self.trump_suit)

    @classmethod
    def from_game_state(cls, state: CourtPieceGameState, seat: int) -> "BotObservation":
        return cls(
            seat=seat,
            team=team_for_seat(seat),
            partner=partner_seat(seat),
            hand=tuple(state.hands[seat]),
            hand_counts={s: len(state.hands[s]) for s in range(4)},
            trump_suit=state.trump_suit,
            current_trick=tuple(state.current_trick),
            completed_tricks=tuple(state.completed_tricks),
            team_a_tricks=state.team_a_tricks,
            team_b_tricks=state.team_b_tricks,
            direction=state.direction,
        )


class BaseBot(ABC):
    difficulty: BotDifficulty

    @abstractmethod
    def choose_trump(self, observation: BotObservation) -> Suit:
        """Select a valid Trump suit from the initial 5 cards."""

    @abstractmethod
    def choose_card(self, observation: BotObservation) -> Card:
        """Select a legal card from observation.legal_cards."""
