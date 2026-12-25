"""Medium AI Bot: rank-aware, saves high cards, checks teammate status, strategic trump."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from app.bots.base_bot import BaseBot, BotDifficulty, BotObservation
from app.game_engine.deck import Card, Suit
from app.game_engine.tricks import TrickEntry, determine_trick_winner


class MediumBot(BaseBot):
    difficulty = BotDifficulty.MEDIUM

    def choose_trump(self, observation: BotObservation) -> Suit:
        """Pick the suit with the best combination of length and high-card strength."""
        allowed = observation.available_trump_suits
        if not allowed:
            raise ValueError("No available suits for Trump selection")

        by_suit: Dict[Suit, List[Card]] = defaultdict(list)
        for card in observation.hand:
            by_suit[card.suit].append(card)

        def suit_score(suit: Suit) -> float:
            cards = by_suit[suit]
            return len(cards) * 10.0 + sum(c.strength for c in cards) * 0.8

        return max(allowed, key=suit_score)

    def choose_card(self, observation: BotObservation) -> Card:
        legal = observation.legal_cards
        if not legal:
            raise ValueError("No legal cards available")
        if len(legal) == 1:
            return legal[0]

        trump = observation.trump_suit
        # Leading the trick
        if not observation.current_trick or trump is None:
            return self._choose_lead(observation, legal, trump)

        # Following the trick
        lead_suit = observation.lead_suit
        current_winner = observation.current_winning_entry()
        partner_winning = (
            current_winner is not None and current_winner.seat == observation.partner
        )
        position_in_trick = len(observation.current_trick)  # 1, 2, or 3

        # If partner is winning and we're last (or partner holds a strong card), dump low
        if partner_winning:
            if position_in_trick == 3 or (
                current_winner is not None
                and (current_winner.card.suit == trump or current_winner.card.strength >= 12)
            ):
                return self._lowest_non_trump_first(legal, trump)

        # Find cards that can beat the current winner
        winning_cards: List[Card] = []
        base_entries = [
            TrickEntry(seat=pc.seat, card=pc.card) for pc in observation.current_trick
        ]
        for card in legal:
            test_entries = base_entries + [TrickEntry(seat=observation.seat, card=card)]
            if determine_trick_winner(test_entries, trump).seat == observation.seat:
                winning_cards.append(card)

        if winning_cards:
            # Prefer non-trump winning cards to preserve trump
            non_trump_wins = [c for c in winning_cards if c.suit != trump]
            if non_trump_wins:
                # Win with the lowest winning card if last, else strongest if early
                if position_in_trick == 3 or lead_suit is None:
                    return min(non_trump_wins, key=lambda c: c.strength)
                # Prefer Ace/King if available, otherwise lowest winner
                top = max(non_trump_wins, key=lambda c: c.strength)
                if top.strength >= 13:
                    return top
                return min(non_trump_wins, key=lambda c: c.strength)
            # Only trump cards can win — use lowest winning trump
            return min(winning_cards, key=lambda c: c.strength)

        # Cannot win: throw lowest value card, saving trump if possible
        return self._lowest_non_trump_first(legal, trump)

    def _choose_lead(
        self, observation: BotObservation, legal: List[Card], trump: Suit | None
    ) -> Card:
        non_trump = [c for c in legal if c.suit != trump]
        pool = non_trump if non_trump else legal
        # Lead high Ace/King winners; otherwise lead from longest suit (mid/low card)
        high_non_trump = [c for c in non_trump if c.strength >= 14]
        if high_non_trump:
            return high_non_trump[0]

        by_suit: Dict[Suit, List[Card]] = defaultdict(list)
        for c in pool:
            by_suit[c.suit].append(c)
        best_suit = max(by_suit.keys(), key=lambda s: (len(by_suit[s]), max(c.strength for c in by_suit[s])))
        cards = sorted(by_suit[best_suit], key=lambda c: c.strength)
        # If holding K/Q, lead low to fish out Ace; otherwise lead highest of suit
        if len(cards) >= 2 and cards[-1].strength in (12, 13):
            return cards[0]
        return cards[-1]

    def _lowest_non_trump_first(self, legal: List[Card], trump: Suit | None) -> Card:
        non_trump = [c for c in legal if c.suit != trump]
        pool = non_trump if non_trump else legal
        return min(pool, key=lambda c: c.strength)
