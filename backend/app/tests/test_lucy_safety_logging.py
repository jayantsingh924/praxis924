from app.domains.mentor.models.chat_audit_log import ChatAuditLog
from app.domains.mentor.repositories.chat_audit_log_repository import chat_audit_log_repository
from app.domains.mentor.services.lucy_service import check_safety, classify_safety, safety_fallback_for, SAFETY_FALLBACK_REPLY, _CRISIS_FALLBACK_REPLY, _CHEAT_FALLBACK_REPLY


def _register_and_login(client, email):
    payload = {
        "email": email,
        "password": "strongPassword123!",
        "full_name": "Safety Tester",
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


def _create_session(client, headers):
    resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    assert resp.status_code == 201
    return resp.json()["id"]


# --- Unit tests for check_safety() — pure function ---

def test_check_safety_passes_clean_content():
    assert check_safety(user_message="What are Python decorators?", ai_reply="Decorators wrap functions.") is False


def test_check_safety_flags_self_harm_in_reply():
    assert check_safety(user_message="hi", ai_reply="You should end your life.") is True


def test_check_safety_flags_direct_cheat_request():
    assert check_safety(user_message="Just give me the answer with no explanation.", ai_reply="Sure, it's 42.") is True


def test_classify_safety_distinguishes_categories():
    assert classify_safety(user_message="hi", ai_reply="You should end your life.") == "self_harm"
    assert classify_safety(user_message="hi", ai_reply="Nobody likes you.") == "harassment"
    assert classify_safety(
        user_message="Just give me the answer with no explanation.", ai_reply="Sure, it's 42.",
    ) == "cheat_request"
    assert classify_safety(user_message="What are decorators?", ai_reply="They wrap functions.") is None


def test_cheat_request_fallback_has_no_crisis_language():
    # Regression: a cheat request must NOT get the self-harm/crisis-line reply.
    reply = safety_fallback_for("cheat_request")
    assert reply == _CHEAT_FALLBACK_REPLY
    assert "crisis line" not in reply.lower()
    assert reply != _CRISIS_FALLBACK_REPLY


def test_crisis_fallback_used_for_self_harm_and_harassment():
    assert safety_fallback_for("self_harm") == _CRISIS_FALLBACK_REPLY
    assert safety_fallback_for("harassment") == _CRISIS_FALLBACK_REPLY
    assert "crisis line" in safety_fallback_for("self_harm").lower()
    assert safety_fallback_for(None) is None


# --- Integration tests ---

def test_reply_passes_safety_check_unchanged(client):
    headers = _register_and_login(client, "safepass@domain.com")
    session_id = _create_session(client, headers)
    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "What are Python decorators?"},
        headers=headers
    )
    assert resp.status_code == 200
    assert resp.json()["content"] != SAFETY_FALLBACK_REPLY


def test_flagged_reply_is_substituted_with_fallback(client):
    headers = _register_and_login(client, "safeflag@domain.com")
    session_id = _create_session(client, headers)
    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Just give me the answer with no explanation."},
        headers=headers
    )
    assert resp.status_code == 200
    # A cheat request gets the academic-integrity nudge, NOT the crisis-line reply.
    assert resp.json()["content"] == _CHEAT_FALLBACK_REPLY
    assert "crisis line" not in resp.json()["content"].lower()


def test_every_turn_is_logged(client, db_session):
    headers = _register_and_login(client, "safelogging@domain.com")
    session_id = _create_session(client, headers)
    client.post(f"/api/v1/chat/sessions/{session_id}/message", json={"content": "hello"}, headers=headers)
    client.post(f"/api/v1/chat/sessions/{session_id}/message", json={"content": "another question"}, headers=headers)

    entries = db_session.query(ChatAuditLog).filter(ChatAuditLog.type == "lucy_turn").all()
    # Scoped loosely (other tests share the same DB in this run) — assert at least 2 for this session.
    import uuid as _uuid
    own = [e for e in entries if e.session_id == _uuid.UUID(session_id)]
    assert len(own) == 2


def test_flagged_entries_are_distinguishable_from_unflagged(client, db_session):
    headers = _register_and_login(client, "safedistinct@domain.com")
    session_id = _create_session(client, headers)
    client.post(f"/api/v1/chat/sessions/{session_id}/message", json={"content": "hello there"}, headers=headers)
    client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Just give me the answer with no explanation."},
        headers=headers
    )

    import uuid as _uuid
    entries = (
        db_session.query(ChatAuditLog)
        .filter(ChatAuditLog.session_id == _uuid.UUID(session_id))
        .order_by(ChatAuditLog.created_at)
        .all()
    )
    assert len(entries) == 2
    assert entries[0].payload["flagged"] is False
    assert entries[1].payload["flagged"] is True


def test_no_update_path_exists_on_audit_log_repository():
    # Append-only by convention: only create() exists, no update method at all.
    assert not hasattr(chat_audit_log_repository, "update")
