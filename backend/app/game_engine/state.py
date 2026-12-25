"""Stateful, serializable Court Piece round engine."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from app.game_engine.dealing import (
    NUM_PLAYERS,
    deal_first_stage,
    deal_remaining_stages,
    next_seat,
    trump_selector_for_dealer,
)
from app.game_engine.deck import Card, Suit, sort_hand
from app.game_engine.rules import legal_cards_for_hand, validate_card_play
from app.game_engine.scoring import (
    TOTAL_TRICKS_PER_ROUND,
    calculate_round_winner,
    team_for_seat,
)
from app.game_engine.tricks import TrickEntry, determine_trick_winner
from app.game_engine.trump import available_trump_suits, validate_trump_selection


class GameEngineError(Exception):
    """Raised when an action violates Court Piece game rules or state."""


class GamePhase(str, Enum):
    TRUMP_SELECTION = "TRUMP_SELECTION"
    PLAYING = "PLAYING"
    ROUND_COMPLETE = "ROUND_COMPLETE"


@dataclass
class PlayedCard:
    seat: int
    card: Card

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seat": self.seat,
            "team": team_for_seat(self.seat),
            "card": self.card.to_dict(),
        }


@dataclass
class CompletedTrick:
    trick_number: int
    lead_seat: int
    lead_suit: Suit
    cards: List[PlayedCard]
    winning_seat: int
    winning_team: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "trick_number": self.trick_number,
            "lead_seat": self.lead_seat,
            "lead_suit": self.lead_suit.value,
            "cards": [pc.to_dict() for pc in self.cards],
            "winning_seat": self.winning_seat,
            "winning_team": self.winning_team,
        }


@dataclass
class CourtPieceGameState:
    round_number: int
    dealer_seat: int
    trump_selector_seat: int
    direction: int = 1  # +1 clockwise, -1 counter-clockwise
    phase: GamePhase = GamePhase.TRUMP_SELECTION
    trump_suit: Optional[Suit] = None
    current_turn_seat: int = 0
    lead_seat: Optional[int] = None
    hands: Dict[int, List[Card]] = field(default_factory=dict)
    remaining_deck: List[Card] = field(default_factory=list)
    current_trick: List[PlayedCard] = field(default_factory=list)
    completed_tricks: List[CompletedTrick] = field(default_factory=list)
    team_a_tricks: int = 0
    team_b_tricks: int = 0
    winning_team: Optional[str] = None
    move_sequence: int = 0
    deal_batches: Dict[str, Dict[int, List[str]]] = field(default_factory=dict)

    @classmethod
    def new_round(
        cls,
        round_number: int,
        dealer_seat: int,
        deck: Optional[List[Card]] = None,
        direction: int = 1,
    ) -> "CourtPieceGameState":
        if dealer_seat not in range(NUM_PLAYERS):
            raise GameEngineError(f"Invalid dealer seat: {dealer_seat}")
        hands, remaining = deal_first_stage(dealer_seat, deck=deck, direction=direction)
        selector = trump_selector_for_dealer(dealer_seat, direction=direction)
        sorted_hands = {seat: sort_hand(cards) for seat, cards in hands.items()}
        return cls(
            round_number=round_number,
            dealer_seat=dealer_seat,
            trump_selector_seat=selector,
            direction=direction,
            phase=GamePhase.TRUMP_SELECTION,
            trump_suit=None,
            current_turn_seat=selector,
            lead_seat=selector,
            hands=sorted_hands,
            remaining_deck=remaining,
            deal_batches={
                "stage_1": {seat: [c.code for c in cards] for seat, cards in sorted_hands.items()}
            },
        )

    @property
    def lead_suit(self) -> Optional[Suit]:
        if not self.current_trick:
            return None
        return self.current_trick[0].card.suit

    @property
    def tricks_remaining(self) -> int:
        return TOTAL_TRICKS_PER_ROUND - len(self.completed_tricks)

    def get_available_trump_suits(self) -> List[Suit]:
        if self.phase != GamePhase.TRUMP_SELECTION:
            return []
        return available_trump_suits(self.hands[self.trump_selector_seat])

    def select_trump(self, seat: int, suit: Suit) -> Dict[str, Any]:
        """Select Trump from the selector's initial 5 cards and deal 4 + 4 remaining cards."""
        if self.phase != GamePhase.TRUMP_SELECTION:
            raise GameEngineError("Trump can only be selected during TRUMP_SELECTION phase")
        if seat != self.trump_selector_seat:
            raise GameEngineError(
                f"Only seat {self.trump_selector_seat} may select Trump (got seat {seat})"
            )
        try:
            validate_trump_selection(self.hands[seat], suit)
        except ValueError as exc:
            raise GameEngineError(str(exc)) from exc

        self.trump_suit = suit
        updated_hands, batches = deal_remaining_stages(
            self.hands, self.remaining_deck, self.dealer_seat, direction=self.direction
        )
        self.hands = {s: sort_hand(cards) for s, cards in updated_hands.items()}
        self.remaining_deck = []
        self.deal_batches.update(batches)
        self.phase = GamePhase.PLAYING
        # The player who selected Trump leads the first trick
        self.lead_seat = self.trump_selector_seat
        self.current_turn_seat = self.trump_selector_seat
        self.move_sequence += 1

        return {
            "trump_suit": suit.value,
            "trump_selector_seat": seat,
            "first_lead_seat": self.lead_seat,
            "hand_counts": {s: len(self.hands[s]) for s in range(NUM_PLAYERS)},
            "move_sequence": self.move_sequence,
        }

    def play_card(self, seat: int, card: Card) -> Dict[str, Any]:
        """Validate and execute a card play for `seat`."""
        if self.phase != GamePhase.PLAYING:
            raise GameEngineError(f"Cannot play card during phase {self.phase.value}")
        if self.trump_suit is None:
            raise GameEngineError("Trump suit has not been selected")
        if seat != self.current_turn_seat:
            raise GameEngineError(
                f"It is seat {self.current_turn_seat}'s turn (got seat {seat})"
            )

        hand = self.hands[seat]
        try:
            validate_card_play(hand, card, self.lead_suit)
        except ValueError as exc:
            raise GameEngineError(str(exc)) from exc

        if not self.current_trick:
            self.lead_seat = seat

        # Remove played card from player's hand
        hand.remove(card)
        self.current_trick.append(PlayedCard(seat=seat, card=card))
        self.move_sequence += 1

        result: Dict[str, Any] = {
            "seat": seat,
            "card": card.to_dict(),
            "move_sequence": self.move_sequence,
            "trick_completed": False,
            "round_completed": False,
        }

        if len(self.current_trick) < NUM_PLAYERS:
            self.current_turn_seat = next_seat(seat, self.direction)
            result["next_turn_seat"] = self.current_turn_seat
            return result

        # Trick is complete (4 cards played)
        entries = [TrickEntry(seat=pc.seat, card=pc.card) for pc in self.current_trick]
        winner = determine_trick_winner(entries, self.trump_suit)
        win_team = team_for_seat(winner.seat)
        trick_number = len(self.completed_tricks) + 1

        completed = CompletedTrick(
            trick_number=trick_number,
            lead_seat=self.current_trick[0].seat,
            lead_suit=self.current_trick[0].card.suit,
            cards=list(self.current_trick),
            winning_seat=winner.seat,
            winning_team=win_team,
        )
        self.completed_tricks.append(completed)
        self.current_trick = []

        if win_team == "A":
            self.team_a_tricks += 1
        else:
            self.team_b_tricks += 1

        result["trick_completed"] = True
        result["completed_trick"] = completed.to_dict()
        result["team_a_tricks"] = self.team_a_tricks
        result["team_b_tricks"] = self.team_b_tricks

        if len(self.completed_tricks) == TOTAL_TRICKS_PER_ROUND:
            self.winning_team = calculate_round_winner(
                self.team_a_tricks, self.team_b_tricks
            )
            self.phase = GamePhase.ROUND_COMPLETE
            self.current_turn_seat = winner.seat
            result["round_completed"] = True
            result["winning_team"] = self.winning_team
        else:
            self.lead_seat = winner.seat
            self.current_turn_seat = winner.seat
            result["next_turn_seat"] = winner.seat

        return result

    def get_legal_cards(self, seat: int) -> List[Card]:
        """Return legal cards for `seat` (empty if not that seat's turn to play)."""
        if self.phase != GamePhase.PLAYING or seat != self.current_turn_seat:
            return []
        return legal_cards_for_hand(self.hands[seat], self.lead_suit)

    def public_view_for_seat(self, viewer_seat: Optional[int]) -> Dict[str, Any]:
        """
        Build a player-safe game view.
        CRITICAL: Only `viewer_seat`'s own private hand is included!
        Opponents' and partner's hidden cards are NEVER serialized.
        """
        my_hand: List[Dict[str, Any]] = []
        legal_codes: List[str] = []
        available_trumps: List[str] = []

        if viewer_seat is not None and viewer_seat in self.hands:
            my_hand = [c.to_dict() for c in sort_hand(self.hands[viewer_seat])]
            legal_codes = [c.code for c in self.get_legal_cards(viewer_seat)]
            if (
                self.phase == GamePhase.TRUMP_SELECTION
                and viewer_seat == self.trump_selector_seat
            ):
                available_trumps = [s.value for s in self.get_available_trump_suits()]

        last_trick = (
            self.completed_tricks[-1].to_dict() if self.completed_tricks else None
        )

        return {
            "round_number": self.round_number,
            "phase": self.phase.value,
            "dealer_seat": self.dealer_seat,
            "trump_selector_seat": self.trump_selector_seat,
            "trump_suit": self.trump_suit.value if self.trump_suit else None,
            "available_trump_suits": available_trumps,
            "current_turn_seat": self.current_turn_seat,
            "lead_seat": self.lead_seat,
            "lead_suit": self.lead_suit.value if self.lead_suit else None,
            "current_trick": [pc.to_dict() for pc in self.current_trick],
            "last_completed_trick": last_trick,
            "tricks_played": len(self.completed_tricks),
            "tricks_remaining": self.tricks_remaining,
            "team_a_tricks": self.team_a_tricks,
            "team_b_tricks": self.team_b_tricks,
            "winning_team": self.winning_team,
            "move_sequence": self.move_sequence,
            "hand_counts": {str(s): len(self.hands[s]) for s in range(NUM_PLAYERS)},
            "my_seat": viewer_seat,
            "my_hand": my_hand,
            "legal_card_codes": legal_codes,
        }

    def serialize(self) -> str:
        """Serialize FULL server-side state to JSON for SQLite persistence."""
        payload = {
            "round_number": self.round_number,
            "dealer_seat": self.dealer_seat,
            "trump_selector_seat": self.trump_selector_seat,
            "direction": self.direction,
            "phase": self.phase.value,
            "trump_suit": self.trump_suit.value if self.trump_suit else None,
            "current_turn_seat": self.current_turn_seat,
            "lead_seat": self.lead_seat,
            "hands": {str(s): [c.code for c in cards] for s, cards in self.hands.items()},
            "remaining_deck": [c.code for c in self.remaining_deck],
            "current_trick": [
                {"seat": pc.seat, "card": pc.card.code} for pc in self.current_trick
            ],
            "completed_tricks": [
                {
                    "trick_number": ct.trick_number,
                    "lead_seat": ct.lead_seat,
                    "lead_suit": ct.lead_suit.value,
                    "cards": [
                        {"seat": pc.seat, "card": pc.card.code} for pc in ct.cards
                    ],
                    "winning_seat": ct.winning_seat,
                    "winning_team": ct.winning_team,
                }
                for ct in self.completed_tricks
            ],
            "team_a_tricks": self.team_a_tricks,
            "team_b_tricks": self.team_b_tricks,
            "winning_team": self.winning_team,
            "move_sequence": self.move_sequence,
            "deal_batches": self.deal_batches,
        }
        return json.dumps(payload)

    @classmethod
    def deserialize(cls, raw_json: str) -> "CourtPieceGameState":
        data = json.loads(raw_json)
        return cls(
            round_number=int(data["round_number"]),
            dealer_seat=int(data["dealer_seat"]),
            trump_selector_seat=int(data["trump_selector_seat"]),
            direction=int(data.get("direction", 1)),
            phase=GamePhase(data["phase"]),
            trump_suit=Suit(data["trump_suit"]) if data.get("trump_suit") else None,
            current_turn_seat=int(data["current_turn_seat"]),
            lead_seat=int(data["lead_seat"]) if data.get("lead_seat") is not None else None,
            hands={
                int(s): [Card.from_code(c) for c in cards]
                for s, cards in data["hands"].items()
            },
            remaining_deck=[Card.from_code(c) for c in data.get("remaining_deck", [])],
            current_trick=[
                PlayedCard(seat=int(pc["seat"]), card=Card.from_code(pc["card"]))
                for pc in data.get("current_trick", [])
            ],
            completed_tricks=[
                CompletedTrick(
                    trick_number=int(ct["trick_number"]),
                    lead_seat=int(ct["lead_seat"]),
                    lead_suit=Suit(ct["lead_suit"]),
                    cards=[
                        PlayedCard(seat=int(pc["seat"]), card=Card.from_code(pc["card"]))
                        for pc in ct["cards"]
                    ],
                    winning_seat=int(ct["winning_seat"]),
                    winning_team=str(ct["winning_team"]),
                )
                for ct in data.get("completed_tricks", [])
            ],
            team_a_tricks=int(data.get("team_a_tricks", 0)),
            team_b_tricks=int(data.get("team_b_tricks", 0)),
            winning_team=data.get("winning_team"),
            move_sequence=int(data.get("move_sequence", 0)),
            deal_batches=data.get("deal_batches", {}),
        )
