"""
Hard AI Bot: card counting, void inference, trump tracking, and bounded
Monte Carlo rollouts using ONLY legitimately observable information.
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Dict, List, Optional, Set

from app.bots.base_bot import BaseBot, BotDifficulty, BotObservation
from app.bots.medium_bot import MediumBot
from app.game_engine.deck import Card, Suit, create_deck
from app.game_engine.rules import legal_cards_for_hand
from app.game_engine.scoring import team_for_seat
from app.game_engine.tricks import TrickEntry, determine_trick_winner


class HardBot(BaseBot):
    difficulty = BotDifficulty.HARD

    def __init__(self, rollouts_per_card: int = 18, seed: Optional[int] = None) -> None:
        self._rollouts = rollouts_per_card
        self._rng = random.Random(seed)
        self._fallback = MediumBot()

    def choose_trump(self, observation: BotObservation) -> Suit:
        """Choose suit maximizing control (length + honours + Ace bonus)."""
        allowed = observation.available_trump_suits
        if not allowed:
            raise ValueError("No available suits for Trump selection")

        by_suit: Dict[Suit, List[Card]] = defaultdict(list)
        for card in observation.hand:
            by_suit[card.suit].append(card)

        def score(suit: Suit) -> float:
            cards = by_suit[suit]
            strengths = {c.strength for c in cards}
            val = len(cards) * 14.0
            if 14 in strengths:
                val += 12.0
            if 13 in strengths:
                val += 8.0
            if 12 in strengths:
                val += 5.0
            if 11 in strengths:
                val += 3.0
            # Small bonus for side-suit aces (easy tricks once trump is drawn)
            side_aces = sum(1 for c in observation.hand if c.suit != suit and c.strength == 14)
            return val + side_aces * 2.0 + sum(c.strength for c in cards) * 0.4

        return max(allowed, key=score)

    def choose_card(self, observation: BotObservation) -> Card:
        legal = observation.legal_cards
        if not legal:
            raise ValueError("No legal cards available")
        if len(legal) == 1 or observation.trump_suit is None:
            return legal[0]

        # Build pool of unknown cards (strictly deck - played - own hand)
        known = observation.played_cards() | set(observation.hand)
        unknown_cards = [c for c in create_deck() if c not in known]
        other_seats = [s for s in range(4) if s != observation.seat]
        voids = observation.inferred_voids()
        trump = observation.trump_suit

        # Fast-path: if only 1 card remains, handled above. Otherwise run MC evaluation
        best_card = legal[0]
        best_score = float("-inf")

        for candidate in legal:
            total = 0.0
            completed = 0
            for _ in range(self._rollouts):
                sim_hands = self._sample_consistent_hands(
                    unknown_cards, other_seats, observation.hand_counts, voids
                )
                if sim_hands is None:
                    continue
                total += self._simulate_trick_and_playout(
                    observation, candidate, sim_hands, trump
                )
                completed += 1

            avg_score = (total / completed) if completed > 0 else 0.0
            # Tie-breaker: slight preference to conserve high cards and trumps
            conservation_bonus = -0.004 * candidate.strength
            if candidate.suit == trump:
                conservation_bonus -= 0.02
            adjusted = avg_score + conservation_bonus
            if adjusted > best_score:
                best_score = adjusted
                best_card = candidate

        return best_card

    def _sample_consistent_hands(
        self,
        unknown_cards: List[Card],
        other_seats: List[int],
        hand_counts: Dict[int, int],
        voids: Dict[int, Set[Suit]],
    ) -> Optional[Dict[int, List[Card]]]:
        """Randomly assign unknown cards to other seats honoring counts and inferred voids."""
        needed = {s: hand_counts.get(s, 0) for s in other_seats}
        pool = list(unknown_cards)
        self._rng.shuffle(pool)
        assigned: Dict[int, List[Card]] = {s: [] for s in other_seats}

        for card in pool:
            eligible = [
                s
                for s in other_seats
                if len(assigned[s]) < needed[s] and card.suit not in voids.get(s, set())
            ]
            if not eligible:
                # Relax void constraint only if sampling hit a dead end
                eligible = [s for s in other_seats if len(assigned[s]) < needed[s]]
            if not eligible:
                return None
            chosen = self._rng.choice(eligible)
            assigned[chosen].append(card)
        return assigned

    def _simulate_trick_and_playout(
        self,
        obs: BotObservation,
        candidate: Card,
        sim_hands: Dict[int, List[Card]],
        trump: Suit,
    ) -> float:
        """
        Simulate completion of the current trick plus a quick greedy 1-trick lookahead
        to reward both winning the current trick and retaining strong lead control.
        """
        hands: Dict[int, List[Card]] = {s: list(cards) for s, cards in sim_hands.items()}
        hands[obs.seat] = [c for c in obs.hand if c != candidate]

        trick: List[TrickEntry] = [
            TrickEntry(seat=pc.seat, card=pc.card) for pc in obs.current_trick
        ]
        trick.append(TrickEntry(seat=obs.seat, card=candidate))
        lead_suit = trick[0].card.suit

        curr_seat = (obs.seat + obs.direction) % 4
        while len(trick) < 4:
            hand = hands[curr_seat]
            if not hand:
                break
            legal = legal_cards_for_hand(hand, lead_suit)
            choice = self._fast_policy(curr_seat, legal, trick, trump)
            hand.remove(choice)
            trick.append(TrickEntry(seat=curr_seat, card=choice))
            curr_seat = (curr_seat + obs.direction) % 4

        winner = determine_trick_winner(trick, trump)
        my_team = obs.team
        won_current = 1.0 if team_for_seat(winner.seat) == my_team else 0.0

        # Shallow evaluation of remaining hand strength + trump count control
        if not hands[obs.seat]:
            return won_current

        # Reward keeping trumps and Aces when they aren't needed to win this trick
        remaining_trumps = sum(1 for c in hands[obs.seat] if c.suit == trump)
        remaining_aces = sum(1 for c in hands[obs.seat] if c.strength == 14)
        remaining_kings = sum(1 for c in hands[obs.seat] if c.strength == 13)
        lead_control = 0.08 if winner.seat == obs.seat else 0.0

        return (
            won_current
            + lead_control
            + 0.04 * remaining_trumps
            + 0.03 * remaining_aces
            + 0.015 * remaining_kings
        )

    def _fast_policy(
        self,
        seat: int,
        legal: List[Card],
        trick: List[TrickEntry],
        trump: Suit,
    ) -> Card:
        winner = determine_trick_winner(trick, trump)
        my_team = team_for_seat(seat)
        if team_for_seat(winner.seat) == my_team:
            non_trump = [c for c in legal if c.suit != trump]
            pool = non_trump if non_trump else legal
            return min(pool, key=lambda c: c.strength)
        # Try lowest winning card
        wins = [
            c
            for c in legal
            if determine_trick_winner(trick + [TrickEntry(seat=seat, card=c)], trump).seat
            == seat
        ]
        if wins:
            non_trump_wins = [c for c in wins if c.suit != trump]
            pool = non_trump_wins if non_trump_wins else wins
            return min(pool, key=lambda c: c.strength)
        non_trump = [c for c in legal if c.suit != trump]
        pool = non_trump if non_trump else legal
        return min(pool, key=lambda c: c.strength)
