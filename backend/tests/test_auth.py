"""Authentication, refresh token rotation, persistence, and logout tests."""

from __future__ import annotations

from tests.conftest import auth_headers, login_user


def test_google_login_creates_user_and_persists_identity(client):
    first = login_user(client, "valid-token-alice-12345")
    assert first["is_new_user"] is True
    assert first["user"]["email"] == "alice@example.com"
    # Must NOT pull Google's name or profile photo URL
    assert first["user"]["display_name"] == ""
    assert first["user"]["profile_picture"] is None
    assert first["user"]["needs_profile_setup"] is True
    assert first["access_token"]
    assert first["refresh_token"]

    # Player chooses her own custom display name
    upd = client.put(
        "/api/v1/users/me/profile",
        json={"display_name": "QueenOfSpades"},
        headers=auth_headers(first["access_token"]),
    )
    assert upd.status_code == 200
    assert upd.json()["display_name"] == "QueenOfSpades"
    assert upd.json()["profile_picture"] is None
    assert upd.json()["needs_profile_setup"] is False

    # Short/blank name rejected
    bad = client.put(
        "/api/v1/users/me/profile",
        json={"display_name": "A"},
        headers=auth_headers(first["access_token"]),
    )
    assert bad.status_code == 422

    # Second login with same Google account preserves chosen name & still ignores Google photo/name
    second = login_user(client, "valid-token-alice-12345")
    assert second["is_new_user"] is False
    assert second["user"]["id"] == first["user"]["id"]
    assert second["user"]["display_name"] == "QueenOfSpades"
    assert second["user"]["profile_picture"] is None
    assert second["user"]["needs_profile_setup"] is False


def test_invalid_and_unverified_google_tokens_rejected(client):
    r1 = client.post("/api/v1/auth/google", json={"id_token": "totally-invalid-token-xyz"})
    assert r1.status_code == 401

    r2 = client.post("/api/v1/auth/google", json={"id_token": "unverified-token-123456"})
    assert r2.status_code == 401


def test_refresh_token_rotation_and_logout(client):
    tokens = login_user(client, "valid-token-bob-123456")
    old_refresh = tokens["refresh_token"]

    # Refresh issues a brand new pair
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert refreshed.status_code == 200
    new_data = refreshed.json()
    assert new_data["refresh_token"] != old_refresh

    # Replaying old revoked refresh token fails
    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert replay.status_code == 401

    # Logout revokes current refresh token (after replay revoked all, re-login cleanly)
    fresh = login_user(client, "valid-token-bob-123456")
    logout_res = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": fresh["refresh_token"]},
        headers=auth_headers(fresh["access_token"]),
    )
    assert logout_res.status_code == 200

    after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": fresh["refresh_token"]})
    assert after_logout.status_code == 401


def test_protected_endpoint_requires_bearer_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    tokens = login_user(client, "valid-token-carol-12345")
    me = client.get("/api/v1/users/me", headers=auth_headers(tokens["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "carol@example.com"


def test_public_auth_config_and_web_app(client):
    cfg = client.get("/api/v1/auth/config")
    assert cfg.status_code == 200
    assert cfg.json()["configured"] is True
    assert "google_web_client_id" in cfg.json()

    page = client.get("/")
    assert page.status_code == 200
    assert "CHII BHAI" in page.text
