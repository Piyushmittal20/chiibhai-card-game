"""Standard 52-card deck, suits, rankings, and cryptographically secure shuffle."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List


class Suit(str, Enum):
    SPADES = "SPADES"
    HEARTS = "HEARTS"
    DIAMONDS = "DIAMONDS"
    CLUBS = "CLUBS"

    @property
    def symbol(self) -> str:
        return {
            Suit.SPADES: "♠",
            Suit.HEARTS: "♥",
            Suit.DIAMONDS: "♦",
            Suit.CLUBS: "♣",
        }[self]

    @property
    def short_code(self) -> str:
        return self.value[0]

    @classmethod
    def from_code(cls, code: str) -> "Suit":
        normalized = code.strip().upper()
        for s in cls:
            if s.value == normalized or s.short_code == normalized:
                return s
        raise ValueError(f"Unknown suit: {code}")


class Rank(str, Enum):
    TWO = "2"
    THREE = "3"
    FOUR = "4"
    FIVE = "5"
    SIX = "6"
    SEVEN = "7"
    EIGHT = "8"
    NINE = "9"
    TEN = "10"
    JACK = "J"
    QUEEN = "Q"
    KING = "K"
    ACE = "A"

    @property
    def strength(self) -> int:
        return RANK_STRENGTH[self]


RANK_ORDER: List[Rank] = [
    Rank.TWO,
    Rank.THREE,
    Rank.FOUR,
    Rank.FIVE,
    Rank.SIX,
    Rank.SEVEN,
    Rank.EIGHT,
    Rank.NINE,
    Rank.TEN,
    Rank.JACK,
    Rank.QUEEN,
    Rank.KING,
    Rank.ACE,
]

RANK_STRENGTH: Dict[Rank, int] = {rank: idx + 2 for idx, rank in enumerate(RANK_ORDER)}


@dataclass(frozen=True)
class Card:
    rank: Rank
    suit: Suit

    @property
    def code(self) -> str:
        """Canonical card code such as 'AS', '10H', '2C'."""
        return f"{self.rank.value}{self.suit.short_code}"

    @property
    def strength(self) -> int:
        return self.rank.strength

    def to_dict(self) -> Dict[str, object]:
        return {
            "code": self.code,
            "rank": self.rank.value,
            "suit": self.suit.value,
            "symbol": self.suit.symbol,
            "strength": self.strength,
        }

    @classmethod
    def from_code(cls, code: str) -> "Card":
        cleaned = code.strip().upper()
        if len(cleaned) < 2:
            raise ValueError(f"Invalid card code: {code}")
        suit_char = cleaned[-1]
        rank_str = cleaned[:-1]
        try:
            rank = Rank(rank_str)
        except ValueError as exc:
            raise ValueError(f"Invalid card rank in '{code}'") from exc
        suit = Suit.from_code(suit_char)
        return cls(rank=rank, suit=suit)

    def __str__(self) -> str:
        return self.code


def create_deck() -> List[Card]:
    """Generate a standard 52-card deck with no jokers."""
    return [Card(rank=rank, suit=suit) for suit in Suit for rank in RANK_ORDER]


def secure_shuffle(deck: List[Card]) -> List[Card]:
    """Return a copy of the deck shuffled with a CSPRNG (secrets.SystemRandom)."""
    shuffled = list(deck)
    rng = secrets.SystemRandom()
    rng.shuffle(shuffled)
    return shuffled


def sort_hand(cards: List[Card]) -> List[Card]:
    """Sort a player's hand by suit then descending rank strength."""
    suit_order = {Suit.SPADES: 0, Suit.HEARTS: 1, Suit.DIAMONDS: 2, Suit.CLUBS: 3}
    return sorted(cards, key=lambda c: (suit_order[c.suit], -c.strength))
