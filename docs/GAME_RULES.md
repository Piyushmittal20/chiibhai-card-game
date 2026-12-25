# CHII BHAI – Court Piece Game Rules

Court Piece (also known as Coat Piece / Coat Pees) is a traditional four-player, partnership trick-taking card game played with a standard 52-card deck.

## Players & Teams
- **4 Players** in **2 Teams** of 2.
- Partners always sit **opposite** each other:
  - **Team A**: Seat 1 (index `0`) & Seat 3 (index `2`)
  - **Team B**: Seat 2 (index `1`) & Seat 4 (index `3`)
- Teams can be switched freely before the host starts a session.
- **Once the game starts, teams are LOCKED** for the entire multi-round session until the session ends.

## Deck & Ranking
- Standard **52-card deck** (no Jokers).
- Suits: Spades (`♠`), Hearts (`♥`), Diamonds (`♦`), Clubs (`♣`).
- Card Ranking (highest to lowest): `A > K > Q > J > 10 > 9 > 8 > 7 > 6 > 5 > 4 > 3 > 2`.

## Dealing (3 Stages: 5 + 4 + 4)
1. **Stage 1**: Deal **5 cards** to each player in clockwise order starting after the dealer.
2. **Trump Selection**: The player immediately after the dealer (`(dealer_seat + 1) % 4`) chooses the **Trump Suit**. Only suits present in that player's initial 5 cards are selectable.
3. **Stage 2**: Deal **4 more cards** to each player.
4. **Stage 3**: Deal the remaining **4 cards** to each player.
5. Every player now holds exactly **13 cards**.

## Playing Each Trick
- The player who selected **Trump** leads the first trick.
- Play proceeds **clockwise**.
- **Follow Suit Rule**: A player must play a card of the **lead suit** if they hold at least one card of that suit.
- If **void** in the lead suit, the player may play any card, including a **Trump** card.
- **Trick Winner**:
  - If any Trump card is played, the **highest-ranking Trump card** wins.
  - Otherwise, the **highest-ranking card of the lead suit** wins.
- The winner of the trick leads the next trick.

## Winning a Round & Multi-Round Sessions
- Each round consists of **13 tricks**.
- The team winning **at least 7 tricks** wins the round.
- After every round, players see the round result & cumulative session scoreboard and vote:
  - **CONTINUE GAME**: Same locked teams, rotated dealer (`(dealer_seat + 1) % 4`), preserved cumulative scores, fresh 52-card deal.
  - **END GAME**: Majority vote decides (ties broken by the host; AI bots do not vote). When ended, teams unlock and the room returns to the lobby.
