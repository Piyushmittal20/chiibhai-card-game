"""Integration tests for rooms, flexible teams, locking, multi-round voting, bots, and WebSockets."""

from __future__ import annotations

from starlette.websockets import WebSocketDisconnect

from app.services.game_service import (
    activate_bot_for_player,
    mark_player_disconnected,
    mark_player_reconnected,
    run_all_pending_bot_turns,
)
from tests.conftest import auth_headers, login_user


def _setup_4_player_room(client):
    alice = login_user(client, "valid-token-alice-12345")
    bob = login_user(client, "valid-token-bob-123456")
    carol = login_user(client, "valid-token-carol-12345")
    dave = login_user(client, "valid-token-dave-123456")

    created = client.post(
        "/api/v1/rooms",
        json={"bot_difficulty": "MEDIUM"},
        headers=auth_headers(alice["access_token"]),
    )
    assert created.status_code == 201
    code = created.json()["room_code"]

    for u in (bob, carol, dave):
        r = client.post(f"/api/v1/rooms/{code}/join", headers=auth_headers(u["access_token"]))
        assert r.status_code == 200

    return code, (alice, bob, carol, dave)


def test_room_capacity_and_duplicate_join(client):
    code, (alice, bob, _carol, _dave) = _setup_4_player_room(client)
    eve = login_user(client, "valid-token-eve-1234567")

    # 5th player rejected
    full = client.post(f"/api/v1/rooms/{code}/join", headers=auth_headers(eve["access_token"]))
    assert full.status_code == 409

    # Existing member rejoin is idempotent
    rejoin = client.post(f"/api/v1/rooms/{code}/join", headers=auth_headers(bob["access_token"]))
    assert rejoin.status_code == 200
    assert rejoin.json()["player_count"] == 4


def test_flexible_team_switching_and_locking(client):
    alice = login_user(client, "valid-token-alice-12345")
    bob = login_user(client, "valid-token-bob-123456")

    code = client.post(
        "/api/v1/rooms",
        json={"bot_difficulty": "EASY"},
        headers=auth_headers(alice["access_token"]),
    ).json()["room_code"]

    client.post(f"/api/v1/rooms/{code}/join", headers=auth_headers(bob["access_token"]))

    # Bob switches from Team B to Team A (allowed before start)
    sw = client.put(
        f"/api/v1/rooms/{code}/team",
        json={"team": "A"},
        headers=auth_headers(bob["access_token"]),
    )
    assert sw.status_code == 200
    assert len(sw.json()["team_a"]) == 2
    assert len(sw.json()["team_b"]) == 0

    # Cannot start with only 2 players
    bad_start = client.post(f"/api/v1/rooms/{code}/start", headers=auth_headers(alice["access_token"]))
    assert bad_start.status_code == 409

    # Add 2 bots to fill Team B
    b1 = client.post(
        f"/api/v1/rooms/{code}/add-bot",
        json={"team": "B", "difficulty": "EASY"},
        headers=auth_headers(alice["access_token"]),
    )
    b2 = client.post(
        f"/api/v1/rooms/{code}/add-bot",
        json={"team": "B", "difficulty": "MEDIUM"},
        headers=auth_headers(alice["access_token"]),
    )
    assert b1.status_code == 200 and b2.status_code == 200

    # 3rd bot rejected because room is full
    b3 = client.post(
        f"/api/v1/rooms/{code}/add-bot",
        json={"team": "A", "difficulty": "HARD"},
        headers=auth_headers(alice["access_token"]),
    )
    assert b3.status_code == 409

    # Start game -> teams LOCKED
    started = client.post(f"/api/v1/rooms/{code}/start", headers=auth_headers(alice["access_token"]))
    assert started.status_code == 200
    assert started.json()["game_state"]["teams_locked"] is True

    # Team switching MUST be rejected after start
    locked = client.put(
        f"/api/v1/rooms/{code}/team",
        json={"team": "B"},
        headers=auth_headers(bob["access_token"]),
    )
    assert locked.status_code == 409


def test_full_multi_round_session_voting_and_unlock(client):
    code, (alice, bob, carol, dave) = _setup_4_player_room(client)
    users = [alice, bob, carol, dave]

    # Map user by seat
    room_data = client.get(f"/api/v1/rooms/{code}", headers=auth_headers(alice["access_token"])).json()
    by_seat = {p["player_seat"]: next(u for u in users if u["user"]["id"] == p["user_id"]) for p in room_data["players"]}

    # Start round 1
    assert client.post(f"/api/v1/rooms/{code}/start", headers=auth_headers(alice["access_token"])).status_code == 200

    # Helper to play one full 13-trick round via API
    def play_full_round():
        g = client.get(f"/api/v1/rooms/{code}/game", headers=auth_headers(alice["access_token"])).json()
        selector_seat = g["game"]["trump_selector_seat"]
        selector = by_seat[selector_seat]
        sel_view = client.get(f"/api/v1/rooms/{code}/game", headers=auth_headers(selector["access_token"])).json()
        trump = sel_view["game"]["available_trump_suits"][0]
        assert client.post(
            f"/api/v1/rooms/{code}/trump",
            json={"suit": trump},
            headers=auth_headers(selector["access_token"]),
        ).status_code == 200

        while True:
            state = client.get(f"/api/v1/rooms/{code}/game", headers=auth_headers(alice["access_token"])).json()
            if state["game"]["phase"] == "ROUND_COMPLETE":
                return state
            turn_seat = state["game"]["current_turn_seat"]
            actor = by_seat[turn_seat]
            actor_view = client.get(f"/api/v1/rooms/{code}/game", headers=auth_headers(actor["access_token"])).json()
            card_code = actor_view["game"]["legal_card_codes"][0]
            seq = actor_view["game"]["move_sequence"]

            # Out-of-turn player rejected
            wrong = by_seat[(turn_seat + 1) % 4]
            assert client.post(
                f"/api/v1/rooms/{code}/play-card",
                json={"card_code": card_code},
                headers=auth_headers(wrong["access_token"]),
            ).status_code == 400

            play_res = client.post(
                f"/api/v1/rooms/{code}/play-card",
                json={"card_code": card_code, "expected_move_sequence": seq},
                headers=auth_headers(actor["access_token"]),
            )
            assert play_res.status_code == 200, play_res.text

            # Stale duplicate move rejected
            dup_res = client.post(
                f"/api/v1/rooms/{code}/play-card",
                json={"card_code": card_code, "expected_move_sequence": seq},
                headers=auth_headers(actor["access_token"]),
            )
            assert dup_res.status_code == 409

    r1 = play_full_round()
    assert r1["session_status"] == "VOTING"
    assert r1["game"]["tricks_played"] == 13
    r1_a_tricks = r1["team_a_total_tricks"]
    r1_b_tricks = r1["team_b_total_tricks"]
    assert r1_a_tricks + r1_b_tricks == 13

    # Test tie vote: host (alice) breaks tie -> CONTINUE
    for u, dec in ((bob, "END"), (carol, "END"), (dave, "CONTINUE"), (alice, "CONTINUE")):
        vr = client.post(
            f"/api/v1/rooms/{code}/round-vote",
            json={"decision": dec},
            headers=auth_headers(u["access_token"]),
        )
        assert vr.status_code == 200

    # Round 2 started: teams STILL locked, dealer rotated, cumulative scores preserved
    r2_state = client.get(f"/api/v1/rooms/{code}/game", headers=auth_headers(alice["access_token"])).json()
    assert r2_state["game"]["round_number"] == 2
    assert r2_state["game"]["dealer_seat"] == 1
    assert r2_state["teams_locked"] is True
    assert r2_state["team_a_total_tricks"] == r1_a_tricks
    assert r2_state["team_b_total_tricks"] == r1_b_tricks

    # Play Round 2 and majority vote END
    play_full_round()
    last_vote_res = None
    for u in (bob, carol, dave):
        last_vote_res = client.post(
            f"/api/v1/rooms/{code}/round-vote",
            json={"decision": "END"},
            headers=auth_headers(u["access_token"]),
        )
    assert last_vote_res is not None and last_vote_res.status_code == 200
    assert last_vote_res.json()["summary"] is not None
    assert last_vote_res.json()["summary"]["rounds_played"] == 2
    assert last_vote_res.json()["summary"]["teams_unlocked"] is True

    # Teams unlocked & stats updated
    room_after = client.get(f"/api/v1/rooms/{code}", headers=auth_headers(alice["access_token"])).json()
    assert room_after["teams_locked"] is False
    assert room_after["status"] == "LOBBY"

    stats = client.get("/api/v1/users/me/stats", headers=auth_headers(alice["access_token"])).json()
    assert stats["games_played"] == 1
    history = client.get("/api/v1/users/me/history", headers=auth_headers(alice["access_token"])).json()
    assert len(history["items"]) == 1
    assert history["items"][0]["rounds_played"] == 2


def test_practice_mode_and_bot_substitution(client, db_session):
    alice = login_user(client, "valid-token-alice-12345")
    room = client.post(
        "/api/v1/rooms/practice",
        json={"bot_difficulty": "HARD"},
        headers=auth_headers(alice["access_token"]),
    ).json()
    code = room["room_code"]
    assert room["is_practice"] is True
    assert room["player_count"] == 4

    assert client.post(f"/api/v1/rooms/{code}/start", headers=auth_headers(alice["access_token"])).status_code == 200
    run_all_pending_bot_turns(db_session, code)

    # Simulate Alice disconnecting and bot substituting so entire round finishes!
    mark_player_disconnected(db_session, code, alice["user"]["id"])
    activate_bot_for_player(db_session, code, alice["user"]["id"])
    run_all_pending_bot_turns(db_session, code)

    state = client.get(f"/api/v1/rooms/{code}/game", headers=auth_headers(alice["access_token"])).json()
    assert state["game"]["phase"] == "ROUND_COMPLETE"

    # Reconnect reclaims control
    reclaimed = mark_player_reconnected(db_session, code, alice["user"]["id"])
    assert reclaimed is not None and reclaimed.bot_substituted is False


def test_websocket_auth_and_private_hand_delivery(client):
    code, (alice, bob, _carol, _dave) = _setup_4_player_room(client)
    client.post(f"/api/v1/rooms/{code}/start", headers=auth_headers(alice["access_token"]))

    # Unauthenticated WebSocket rejected
    try:
        with client.websocket_connect(f"/ws/rooms/{code}"):
            assert False, "Should have rejected unauthenticated WS"
    except WebSocketDisconnect:
        pass

    # Authenticated WebSocket receives ONLY own private hand
    with client.websocket_connect(f"/ws/rooms/{code}?token={alice['access_token']}") as ws_a:
        _connected = ws_a.receive_json()
        sync_a = ws_a.receive_json()
        assert sync_a["event"] == "game_state_sync"
        hand_a = {c["code"] for c in sync_a["data"]["game"]["my_hand"]}
        assert len(hand_a) == 5

        with client.websocket_connect(f"/ws/rooms/{code}?token={bob['access_token']}") as ws_b:
            # drain connect notice on ws_b and receive sync
            msg1 = ws_b.receive_json()
            msg2 = ws_b.receive_json()
            sync_b = msg2 if msg2["event"] == "game_state_sync" else msg1
            hand_b = {c["code"] for c in sync_b["data"]["game"]["my_hand"]}
            assert len(hand_b) == 5
            assert hand_a.isdisjoint(hand_b)
