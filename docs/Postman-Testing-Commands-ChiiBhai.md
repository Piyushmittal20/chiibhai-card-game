# CHII BHAI – Postman Testing Commands

Freshly authored API & WebSocket testing guide for **CHII BHAI** (`chii-bhai-backend`).

## 1. Import Files in Postman
1. Open **Postman → Import**.
2. Import both files:
   - `postman/CHII_BHAI_API_Collection.json`
   - `postman/CHII_BHAI_Environment.json`
3. Select the **CHII BHAI – Local Development** environment in the top-right dropdown.

## 2. Start the Backend Server
```powershell
cd chiibhai-card-game\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Verify: `GET http://127.0.0.1:8000/health` → `200 OK`.

## 3. Obtaining a Real Access Token for Postman
CHII BHAI does **not** expose an insecure fake login endpoint. To test with Postman:
1. Obtain a real Google ID token using:
   - Google OAuth 2.0 Playground (using your own Web Client ID with scopes `openid email profile`), OR
   - Log in once on the CHII BHAI Android app (debug build) and copy the `id_token`.
2. Paste it into the Postman environment variable `google_id_token`.
3. Run **1. Google Authentication** (`POST /api/v1/auth/google`).
   - Test scripts automatically save `access_token` and `refresh_token` to your environment!

> For automated CI/unit testing without real Google credentials, `backend/tests/conftest.py` uses FastAPI's `app.dependency_overrides[get_google_verifier]` strictly inside pytest.

## 4. Recommended Testing Flow
1. `0. Health Check` → `200 OK`
2. `1. Google Authentication` → `200 OK` (sets `access_token`, `refresh_token`)
3. `2. Retrieve Current Player Profile` → `200 OK`
4. `3. Create Private Room` → `201 Created` (sets `room_code`)
5. `5. Get Room Details` → `200 OK`
6. `6. Change Team` → `200 OK` (before game starts)
7. `7. Add AI Bot` → add 3 bots (or have friends join via `4. Join Room`)
8. `8. Mark Player Ready` → `200 OK`
9. `9. Start Game (Locks Teams)` → `200 OK` (sets `session_id`, `teams_locked: true`)
   - Re-running `6. Change Team` now returns **`409 Conflict`**!
10. `12. Get Private Game State` → inspect `game.my_hand` & `game.available_trump_suits`
11. `10. Select Trump Suit` → `200 OK` (deals remaining 4+4 cards; hand now has 13 cards)
12. `11. Play Card` / `13. Complete a Trick` → play legal cards from `game.legal_card_codes`
13. `14. Complete a Round` → verify 13 tricks total & `session_status: VOTING`
14. `15. Continue Game Voting` or `16. End Game Voting`
15. `17. End Session / Final Result` → verifies `teams_unlocked: true`
16. `18. Get Player Statistics`, `19. Get Match History`, `23. Get Leaderboard`
17. `21. Refresh Token Rotation` → rotates refresh token
18. `20. Logout` → revokes refresh token

## 5. WebSocket Testing in Postman
1. Click **New → WebSocket** in Postman.
2. URL:
   ```
   ws://127.0.0.1:8000/ws/rooms/{{room_code}}?token={{access_token}}
   ```
3. Click **Connect**. You will immediately receive `player_connected` and (if a game has started) a private `game_state_sync` containing **only your own hand**.
4. Send test frames:
   ```json
   { "type": "ping" }
   { "type": "reaction", "emoji": "🔥" }
   { "type": "chat", "message": "Nice play!" }
   { "type": "sync" }
   ```
