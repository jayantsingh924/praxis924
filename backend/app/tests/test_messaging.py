# Praxis924 — tests for direct messaging (REST slice + WS auth guard).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The REST slice runs fully on the SQLite test DB (via the get_db override).
# Live cross-socket WebSocket delivery (message/typing/read fan-out through Redis)
# is exercised by the integration smoke in the running stack, not here — the unit
# env has no Redis backplane and the WS handler uses its own DB session. What we
# CAN assert here without Redis is that the WS refuses an invalid token.

import pytest
from fastapi import WebSocketDisconnect


def _register(client, tag):
    email = f"msg_{tag}@domain.com"
    client.post("/api/v1/auth/register", json={
        "email": email, "password": "strongPassword123!", "full_name": f"Msg {tag}",
        "experience_level": "1-3_years", "target_role": "Python Developer",
    })
    token = client.post("/api/v1/auth/token", json={
        "email": email, "password": "strongPassword123!",
    }).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    user_id = client.get("/api/v1/users/me", headers=headers).json()["id"]
    return headers, user_id, token


def _make_mutual(client, a_headers, a_id, b_headers, b_id):
    client.post(f"/api/v1/social/{b_id}/follow", headers=a_headers)
    client.post(f"/api/v1/social/{a_id}/follow", headers=b_headers)


def test_non_mutual_cannot_start_direct(client):
    a_headers, a_id, _ = _register(client, "a1")
    b_headers, b_id, _ = _register(client, "b1")
    # A follows B, but not vice-versa → not mutual.
    client.post(f"/api/v1/social/{b_id}/follow", headers=a_headers)
    resp = client.post("/api/v1/messaging/conversations/direct", json={"user_id": b_id}, headers=a_headers)
    assert resp.status_code == 403


def test_mutual_can_start_and_dedup(client):
    a_headers, a_id, _ = _register(client, "a2")
    b_headers, b_id, _ = _register(client, "b2")
    _make_mutual(client, a_headers, a_id, b_headers, b_id)

    r1 = client.post("/api/v1/messaging/conversations/direct", json={"user_id": b_id}, headers=a_headers)
    assert r1.status_code == 201
    conv = r1.json()
    assert conv["is_group"] is False
    assert len(conv["participants"]) == 2

    # Starting again returns the SAME conversation (dedup), not a duplicate.
    r2 = client.post("/api/v1/messaging/conversations/direct", json={"user_id": b_id}, headers=a_headers)
    assert r2.json()["id"] == conv["id"]


def test_send_and_history_ordering(client):
    a_headers, a_id, _ = _register(client, "a3")
    b_headers, b_id, _ = _register(client, "b3")
    _make_mutual(client, a_headers, a_id, b_headers, b_id)
    cid = client.post("/api/v1/messaging/conversations/direct", json={"user_id": b_id}, headers=a_headers).json()["id"]

    client.post(f"/api/v1/messaging/conversations/{cid}/messages", json={"content": "first from A"}, headers=a_headers)
    client.post(f"/api/v1/messaging/conversations/{cid}/messages", json={"content": "second from B"}, headers=b_headers)

    hist = client.get(f"/api/v1/messaging/conversations/{cid}/messages", headers=a_headers).json()
    assert len(hist["items"]) == 2
    assert hist["items"][0]["content"] == "first from A"  # oldest first
    assert hist["items"][1]["content"] == "second from B"


def test_unread_count_and_mark_read(client):
    a_headers, a_id, _ = _register(client, "a4")
    b_headers, b_id, _ = _register(client, "b4")
    _make_mutual(client, a_headers, a_id, b_headers, b_id)
    cid = client.post("/api/v1/messaging/conversations/direct", json={"user_id": b_id}, headers=a_headers).json()["id"]
    client.post(f"/api/v1/messaging/conversations/{cid}/messages", json={"content": "ping"}, headers=a_headers)

    # B has one unread (A's message).
    lst = client.get("/api/v1/messaging/conversations", headers=b_headers).json()
    conv_b = next(c for c in lst["items"] if c["id"] == cid)
    assert conv_b["unread_count"] == 1
    assert lst["total_unread"] == 1

    # After B reads, unread drops to 0.
    assert client.post(f"/api/v1/messaging/conversations/{cid}/read", headers=b_headers).status_code == 204
    lst2 = client.get("/api/v1/messaging/conversations", headers=b_headers).json()
    assert next(c for c in lst2["items"] if c["id"] == cid)["unread_count"] == 0


def test_non_participant_cannot_read_history(client):
    a_headers, a_id, _ = _register(client, "a5")
    b_headers, b_id, _ = _register(client, "b5")
    c_headers, c_id, _ = _register(client, "c5")
    _make_mutual(client, a_headers, a_id, b_headers, b_id)
    cid = client.post("/api/v1/messaging/conversations/direct", json={"user_id": b_id}, headers=a_headers).json()["id"]

    resp = client.get(f"/api/v1/messaging/conversations/{cid}/messages", headers=c_headers)
    assert resp.status_code == 403


def test_group_create_and_member_gating(client):
    a_headers, a_id, _ = _register(client, "a6")
    b_headers, b_id, _ = _register(client, "b6")
    c_headers, c_id, _ = _register(client, "c6")
    _make_mutual(client, a_headers, a_id, b_headers, b_id)  # A<->B mutual, C is not

    r = client.post(
        "/api/v1/messaging/conversations/group",
        json={"title": "Study Group", "member_ids": [b_id]}, headers=a_headers,
    )
    assert r.status_code == 201
    grp = r.json()
    assert grp["is_group"] is True

    # Adding C (not a mutual follow of A) is rejected.
    resp = client.post(
        f"/api/v1/messaging/conversations/{grp['id']}/members",
        json={"user_id": c_id}, headers=a_headers,
    )
    assert resp.status_code == 403


def test_websocket_rejects_invalid_token(client):
    # An invalid token must be refused before any conversation is joined.
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/api/v1/messaging/ws", subprotocols=["praxis924.v1", "bearer.not-a-valid-jwt"],
        ) as ws:
            ws.receive_text()


def test_websocket_token_travels_in_subprotocol_never_url(client, monkeypatch):
    """uvicorn logs the WebSocket URL, so a token in the query string is a credential in
    the logs. A valid token must work in the subprotocol and be refused in the URL."""
    from uuid import UUID

    from app.domains.community.api import messaging

    _, user_id, token = _register(client, "ws1")
    # The handler opens its own DB session, which is not the test DB.
    seen = []
    monkeypatch.setattr(messaging, "_authenticate_ws", lambda t: seen.append(t) or (UUID(user_id), 0))
    monkeypatch.setattr(messaging, "_ws_token_is_current", lambda *_: True)

    with client.websocket_connect(
        "/api/v1/messaging/ws", subprotocols=["praxis924.v1", f"bearer.{token}"],
    ) as ws:
        assert ws.accepted_subprotocol == "praxis924.v1", "the token must not be echoed back"
        ws.send_text('{"type": "ping"}')
        assert ws.receive_json() == {"type": "pong"}
    assert seen == [token]

    for url, offered in (
        (f"/api/v1/messaging/ws?token={token}", None),
        (f"/api/v1/messaging/ws?token={token}", ["praxis924.v1"]),
        ("/api/v1/messaging/ws", [f"bearer.{token}"]),
    ):
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect(url, subprotocols=offered) as ws:
                ws.receive_text()
    assert seen == [token], "a refused handshake never reaches authentication"
