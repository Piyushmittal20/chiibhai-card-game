# CHII BHAI — Native Android Multiplayer Court Piece

**CHII BHAI** (`com.chiibhai.cardgame`) is a production-structured, server-authoritative native Android multiplayer card game implementing the traditional Indian game **Court Piece (Coat Piece / Coat Pees)**.

## Tech Stack
- **Android Frontend**: Kotlin, Jetpack Compose, Material 3, Navigation Compose, Coroutines & Flow, Retrofit, OkHttp WebSockets, DataStore, Android Credential Manager (Google Sign-In only — no Guest Login, no WebView, no Firebase).
- **Backend**: Python 3.14, FastAPI, Pydantic v2, SQLAlchemy 2, Uvicorn, WebSockets, independent Court Piece Game Engine & Fair AI Bot Engine (Easy / Medium / Hard).
- **Database**: SQLite with WAL mode, foreign keys, unique constraints, and versioned migration runner (`alembic.ini` included).
- **Testing**: `pytest` (20 passing automated tests) & Postman Collection + Environment.

## Project Structure
```text
chiibhai-card-game/
├── android/         # Native Kotlin + Jetpack Compose Android Studio project
├── backend/         # FastAPI backend, game engine, AI bots, WebSockets, pytest suite
├── postman/         # CHII_BHAI_API_Collection.json & CHII_BHAI_Environment.json
├── docs/            # GAME_RULES, API_DOCUMENTATION, GOOGLE_LOGIN_SETUP, Postman guide
├── README.md
└── .gitignore
```

## Quick Start — Backend
```powershell
cd chiibhai-card-game\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
Copy-Item .env.example .env   # Fill in GOOGLE_WEB_CLIENT_ID and JWT_SECRET_KEY
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
- API Docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Run Automated Tests:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest -v
  ```

## Quick Start — Android App
1. Open `chiibhai-card-game/android` in **Android Studio** (Ladybug or newer, JDK 17, Android SDK 35).
2. Copy `android/local.properties.example` to `android/local.properties` and set:
   - `sdk.dir` (auto-filled by Android Studio)
   - `GOOGLE_WEB_CLIENT_ID` (see [docs/GOOGLE_LOGIN_SETUP.md](docs/GOOGLE_LOGIN_SETUP.md))
3. Sync Gradle and run on an **Android Emulator** or **Physical Device**:
   - **Android Emulator**: Default `http://10.0.2.2:8000/` connects directly to your host machine's port `8000`.
   - **Physical Device (same Wi-Fi)**: Find your PC's LAN IP via `ipconfig`, start Uvicorn with `--host 0.0.0.0`, and set the Server URL in **Settings** inside the app to `http://<YOUR_LAN_IP>:8000/`.
   - **Friends over the Internet**: Deploy `chii-bhai-backend` behind HTTPS/WSS (TLS) on a cloud VM/container, configure CORS & production `JWT_SECRET_KEY`, and point the app to `https://your-domain.com/` (WebSocket automatically uses `wss://`).

## SQLite Scaling Note
The initial deployment targets a **single backend instance** backed by SQLite in WAL mode with per-room `asyncio.Lock` serialization and SQLAlchemy transactions. When scaling horizontally to multiple backend replicas in the future, migrate the database to PostgreSQL and back room locks/WebSocket pub-sub with Redis.
