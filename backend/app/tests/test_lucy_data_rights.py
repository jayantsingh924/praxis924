from app.domains.mentor.models.chat import ChatSession, ChatMessage
from app.domains.mentor.models.chat_audit_log import ChatAuditLog


def _register_and_login(client, email):
    payload = {
        "email": email,
        "password": "strongPassword123!",
        "full_name": "Data Rights Tester",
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


def test_export_with_history(client):
    headers = _register_and_login(client, "drexport@domain.com")
    session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    session_id = session_resp.json()["id"]
    client.post(f"/api/v1/chat/sessions/{session_id}/message", json={"content": "hello"}, headers=headers)

    resp = client.get("/api/v1/chat/me/export", headers=headers)
    assert resp.status_code == 200
    assert resp.headers["content-disposition"] == "attachment; filename=lucy_data_export.json"
    body = resp.json()
    assert len(body["chat_sessions"]) == 1
    assert body["chat_sessions"][0]["id"] == session_id
    assert len(body["chat_messages"]) == 2  # user + ai
    assert len(body["chat_audit_log"]) == 1


def test_export_with_no_history_returns_empty_collections(client):
    headers = _register_and_login(client, "drnohistory@domain.com")
    resp = client.get("/api/v1/chat/me/export", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["chat_sessions"] == []
    assert body["chat_messages"] == []
    assert body["chat_audit_log"] == []


def test_delete_removes_only_own_data(client, db_session):
    owner_headers = _register_and_login(client, "drowner@domain.com")
    owner_session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=owner_headers)
    owner_session_id = owner_session_resp.json()["id"]
    client.post(f"/api/v1/chat/sessions/{owner_session_id}/message", json={"content": "hi"}, headers=owner_headers)

    other_headers = _register_and_login(client, "drother@domain.com")
    other_session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=other_headers)
    other_session_id = other_session_resp.json()["id"]
    client.post(f"/api/v1/chat/sessions/{other_session_id}/message", json={"content": "hi"}, headers=other_headers)

    del_resp = client.delete("/api/v1/chat/me/data", headers=owner_headers)
    assert del_resp.status_code == 204

    import uuid as _uuid
    # Owner's data is gone.
    assert db_session.query(ChatSession).filter(ChatSession.id == _uuid.UUID(owner_session_id)).count() == 0
    assert db_session.query(ChatMessage).filter(ChatMessage.session_id == _uuid.UUID(owner_session_id)).count() == 0
    assert db_session.query(ChatAuditLog).filter(ChatAuditLog.session_id == _uuid.UUID(owner_session_id)).count() == 0

    # Other learner's data is untouched (this is also the "doesn't affect other learners" scenario).
    assert db_session.query(ChatSession).filter(ChatSession.id == _uuid.UUID(other_session_id)).count() == 1
    assert db_session.query(ChatMessage).filter(ChatMessage.session_id == _uuid.UUID(other_session_id)).count() == 2
    assert db_session.query(ChatAuditLog).filter(ChatAuditLog.session_id == _uuid.UUID(other_session_id)).count() == 1

    # Post-delete: export for the owner is empty, and their account still works (still authenticated).
    export_resp = client.get("/api/v1/chat/me/export", headers=owner_headers)
    assert export_resp.status_code == 200
    assert export_resp.json()["chat_sessions"] == []


def test_unauthenticated_requests_are_rejected(client):
    export_resp = client.get("/api/v1/chat/me/export")
    assert export_resp.status_code in (401, 403)

    delete_resp = client.delete("/api/v1/chat/me/data")
    assert delete_resp.status_code in (401, 403)


def test_delete_also_deletes_the_learners_langfuse_traces(client, monkeypatch):
    from app.integrations.observability import tracing

    deleted = []
    monkeypatch.setattr(tracing, "delete_user_traces", deleted.append)
    headers = _register_and_login(client, "drtraces@domain.com")
    me = client.get("/api/v1/users/me", headers=headers).json()
    assert client.delete("/api/v1/chat/me/data", headers=headers).status_code == 204
    assert [str(u) for u in deleted] == [me["id"]]
