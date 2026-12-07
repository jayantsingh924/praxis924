import json
import uuid
import pytest
from app.domains.mentor.models.chat import ChatSession, ChatMessage
from app.domains.mentor.services import lucy_service
from app.integrations.ai.llm_service import llm_service


def _register_and_login(client, email="chatuser@domain.com"):
    payload = {
        "email": email,
        "password": "strongPassword123!",
        "full_name": "Chat Owner",
        "experience_level": "1-3_years",
        "target_role": "Python Developer"
    }
    client.post("/api/v1/auth/register", json=payload)
    login_response = client.post("/api/v1/auth/token", json={
        "email": email,
        "password": "strongPassword123!"
    })
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_session(client, headers, role="Python Developer"):
    resp = client.post("/api/v1/chat/sessions", json={"role": role}, headers=headers)
    assert resp.status_code == 201
    return resp.json()["id"]


def test_chat_interaction_flow(client):
    headers = _register_and_login(client)
    session_id = _create_session(client, headers)

    msg_response = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "What are Python metaclasses?"},
        headers=headers
    )
    assert msg_response.status_code == 200
    assert msg_response.json()["sender"] == "ai"
    assert "metaclasses" in msg_response.json()["content"] or "Simulated" in msg_response.json()["content"]


def test_list_sessions_includes_history(client):
    headers = _register_and_login(client, "chatlist@domain.com")
    session_id = _create_session(client, headers)
    client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "hello"},
        headers=headers
    )

    resp = client.get("/api/v1/chat/sessions", headers=headers)
    assert resp.status_code == 200
    sessions = resp.json()
    assert len(sessions) == 1
    assert len(sessions[0]["messages"]) == 2
    assert [m["sender"] for m in sessions[0]["messages"]] == ["user", "ai"]


def test_get_session_returns_ordered_history(client):
    headers = _register_and_login(client, "chatget@domain.com")
    session_id = _create_session(client, headers)
    client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "first"},
        headers=headers
    )

    resp = client.get(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == session_id
    assert [m["sender"] for m in body["messages"]] == ["user", "ai"]


def test_get_session_orders_multiple_exchanges_by_creation_time(client):
    # Regression for Step 2: ChatSession.messages had no order_by, so eager
    # (selectinload) and lazy relationship access weren't guaranteed to return
    # creation-time order — only chat_repository.list_messages (used for LLM
    # history) explicitly ordered. This exercises the serialization path.
    headers = _register_and_login(client, "chatordermulti@domain.com")
    session_id = _create_session(client, headers)
    for content in ["first", "second", "third"]:
        resp = client.post(
            f"/api/v1/chat/sessions/{session_id}/message",
            json={"content": content},
            headers=headers
        )
        assert resp.status_code == 200

    resp = client.get(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert resp.status_code == 200
    contents = [m["content"] for m in resp.json()["messages"] if m["sender"] == "user"]
    assert contents == ["first", "second", "third"]

    list_resp = client.get("/api/v1/chat/sessions", headers=headers)
    assert list_resp.status_code == 200
    listed_contents = [m["content"] for m in list_resp.json()[0]["messages"] if m["sender"] == "user"]
    assert listed_contents == ["first", "second", "third"]


def test_get_session_not_found_for_other_user(client):
    owner_headers = _register_and_login(client, "chatowner@domain.com")
    session_id = _create_session(client, owner_headers)

    other_headers = _register_and_login(client, "chatother@domain.com")
    resp = client.get(f"/api/v1/chat/sessions/{session_id}", headers=other_headers)
    assert resp.status_code == 404


def test_delete_session_removes_session_and_messages(client, db_session):
    headers = _register_and_login(client, "chatdelete@domain.com")
    session_id = _create_session(client, headers)
    client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "hello"},
        headers=headers
    )

    resp = client.delete(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert resp.status_code == 204

    get_resp = client.get(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert get_resp.status_code == 404
    assert db_session.query(ChatMessage).filter(ChatMessage.session_id == uuid.UUID(session_id)).count() == 0


def test_send_message_rolls_back_on_llm_failure(client, db_session, monkeypatch):
    headers = _register_and_login(client, "chatfail@domain.com")
    session_id = _create_session(client, headers)

    def _boom(*args, **kwargs):
        raise RuntimeError("provider down")

    # The turn goes through the graph now (phase 3), not llm_service.chat_response.
    # The behaviour under test is unchanged: a failed LLM call must roll the whole
    # turn back, leaving no orphaned user message for a retry to duplicate.
    from app.engine import get_engine

    monkeypatch.setattr(get_engine().tutor, "run_turn", _boom)

    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "this will fail"},
        headers=headers
    )
    assert resp.status_code == 503
    assert db_session.query(ChatMessage).filter(ChatMessage.session_id == uuid.UUID(session_id)).count() == 0


def test_stream_message_persists_partial_reply_on_mid_stream_error(client, db_session, monkeypatch):
    headers = _register_and_login(client, "chatstream@domain.com")
    session_id = _create_session(client, headers)

    def _flaky_stream(*args, **kwargs):
        yield "partial "
        yield "reply"
        raise RuntimeError("provider dropped mid-stream")

    monkeypatch.setattr(llm_service, "stream_chat", _flaky_stream)

    # Contract change with the AG-UI cutover: a mid-stream provider error used to
    # propagate out of the ASGI stack (the connection simply broke, like an abort).
    # It is now caught and delivered as a typed RUN_ERROR event, so the client can
    # tell a provider failure from a quota refusal instead of guessing. What this
    # test has always really asserted — that the `finally` persists the partial
    # reply — is unchanged.
    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message/stream",
        json={"content": "stream this"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert '"type":"RUN_ERROR"' in resp.text

    ai_msg = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.session_id == uuid.UUID(session_id), ChatMessage.sender == "ai")
        .first()
    )
    assert ai_msg is not None
    assert ai_msg.content == "partial reply"


def test_stream_message_persists_sentinel_when_no_tokens_yielded(client, db_session, monkeypatch):
    headers = _register_and_login(client, "chatstreamempty@domain.com")
    session_id = _create_session(client, headers)

    def _empty_stream(*args, **kwargs):
        raise RuntimeError("provider failed before any token")
        yield  # pragma: no cover - unreachable, keeps this a generator

    monkeypatch.setattr(llm_service, "stream_chat", _empty_stream)

    # As above: the failure is now a typed RUN_ERROR event rather than a broken
    # connection. The sentinel-persistence assertion is what this test is for.
    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message/stream",
        json={"content": "stream this"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert '"type":"RUN_ERROR"' in resp.text

    ai_msg = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.session_id == uuid.UUID(session_id), ChatMessage.sender == "ai")
        .first()
    )
    assert ai_msg is not None
    assert ai_msg.content == "(no response)"
