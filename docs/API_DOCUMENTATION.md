# CHII BHAI – API Documentation

Base URL (local): `http://127.0.0.1:8000`
Versioned REST Prefix: `/api/v1`
Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

All protected endpoints require `Authorization: Bearer <access_token>`.

## Authentication
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/google` | Verify Google ID token, create/update user, return JWT access & refresh tokens |
| `POST` | `/api/v1/auth/refresh` | Rotate refresh token and issue a fresh token pair |
| `POST` | `/api/v1/auth/logout` | Revoke refresh token(s) |
| `GET` | `/api/v1/auth/me` | Return authenticated user summary |

## Rooms & Teams
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/rooms` | Create a private 4-player room |
| `POST` | `/api/v1/rooms/practice` | Create a solo practice room (1 human + 3 AI bots) |
| `GET` | `/api/v1/rooms/{room_code}` | Public room details (never contains private hands) |
| `POST` | `/api/v1/rooms/{room_code}/join` | Join room by code (max 4 players) |
| `POST` | `/api/v1/rooms/{room_code}/leave` | Leave lobby (or trigger bot substitution during active play) |
| `POST` | `/api/v1/rooms/{room_code}/ready` | Toggle ready status |
| `PUT` | `/api/v1/rooms/{room_code}/team` | Switch team/seat before game starts (`409` when locked) |
| `POST` | `/api/v1/rooms/{room_code}/add-bot` | Host adds Easy/Medium/Hard AI bot to an empty seat |

## Gameplay
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/rooms/{room_code}/start` | Host starts game (requires 4 players, 2v2, locks teams) |
| `GET` | `/api/v1/rooms/{room_code}/game` | Authenticated player's safe game state (ONLY own private hand) |
| `POST` | `/api/v1/rooms/{room_code}/trump` | Select Trump suit from initial 5 cards |
| `POST` | `/api/v1/rooms/{room_code}/play-card` | Play a legal card (server validates turn, hand, follow-suit, sequence) |
| `POST` | `/api/v1/rooms/{room_code}/round-vote` | Vote `CONTINUE` or `END` after a round finishes |
| `POST` | `/api/v1/rooms/{room_code}/end-session` | Host ends active session and unlocks teams |
| `POST` | `/api/v1/rooms/{room_code}/reaction` | Broadcast quick emoji reaction |
| `POST` | `/api/v1/rooms/{room_code}/chat` | Broadcast quick chat message |

## Player Data & Leaderboard
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/users/me` | Profile & statistics |
| `GET` | `/api/v1/users/me/stats` | Games played, won, rounds won, tricks won, win % |
| `GET` | `/api/v1/users/me/history` | Recent match history |
| `GET` | `/api/v1/leaderboard` | Global leaderboard |

## Real-Time WebSocket
Connect to:
```
ws://<host>:8000/ws/rooms/{room_code}?token=<access_token>
```
(Use `wss://` over HTTPS in production.)

### Server Events
`player_connected`, `player_disconnected`, `player_joined`, `player_left`, `team_changed`, `player_ready`, `bot_added`, `bot_activated`, `player_reconnected`, `game_started`, `trump_selected`, `card_played`, `trick_completed`, `turn_changed`, `round_completed`, `voting_updated`, `session_completed`, `game_state_sync`, `quick_reaction`, `quick_chat`, `error`.

> Security guarantee: `game_state_sync` is always delivered **per-user** and contains only that user's own private hand.
