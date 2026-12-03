import pytest
from app.domains.mentor.services.lucy_service import select_style
from app.domains.mentor.models.chat import ChatSession, ChatMessage
from app.domains.identity.models.user import User


def _register_and_login(client, email, experience_level="1-3_years"):
    payload = {
        "email": email,
        "password": "strongPassword123!",
        "full_name": "Style Tester",
        "experience_level": experience_level,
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


# --- Unit tests for select_style() — pure function, per specs/lucy-personality/spec.md ---

def test_select_style_experienced_learner_gets_tech_grad():
    assert select_style("3-5_years", False, "how does asyncio work?") == "tech_grad"
    assert select_style("senior", False, "how does asyncio work?") == "tech_grad"


def test_select_style_early_career_learner_gets_default():
    assert select_style("fresher", False, "how does asyncio work?") == "default"
    assert select_style("1-3_years", False, "how does asyncio work?") == "default"


def test_select_style_topper_opt_in_overrides_experience():
    assert select_style("senior", True, "how does asyncio work?") == "topper_socratic"


def test_select_style_stress_overrides_everything():
    # Even a senior + topper opt-in learner gets `motivator` when stressed —
    # stress detection is the highest-priority signal.
    assert select_style("senior", True, "I'm so frustrated, this makes no sense!!") == "motivator"


def test_select_style_unrecognized_level_defaults():
    assert select_style("not_a_real_level", False, "hello") == "default"
    assert select_style(None, False, "hello") == "default"


def test_select_style_hint_override_takes_precedence_over_experience():
    assert select_style("fresher", False, "hello", style_hint="tech_grad") == "tech_grad"


def test_select_style_invalid_hint_ignored():
    assert select_style("fresher", False, "hello", style_hint="not_a_style") == "default"


# --- Integration tests: style_used persisted on the AI message ---

def test_experienced_learner_gets_tech_grad_persisted(client):
    headers = _register_and_login(client, "styletechgrad@domain.com", experience_level="senior")
    session_id = _create_session(client, headers)
    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Explain decorators"},
        headers=headers
    )
    assert resp.status_code == 200
    assert resp.json()["style_used"] == "tech_grad"


def test_early_career_learner_gets_default_persisted(client):
    headers = _register_and_login(client, "styledefault@domain.com", experience_level="fresher")
    session_id = _create_session(client, headers)
    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Explain decorators"},
        headers=headers
    )
    assert resp.status_code == 200
    assert resp.json()["style_used"] == "default"


def test_stressed_message_gets_motivator_persisted_regardless_of_level(client):
    headers = _register_and_login(client, "stylestress@domain.com", experience_level="senior")
    session_id = _create_session(client, headers)
    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "I'm so frustrated, nothing is working!!"},
        headers=headers
    )
    assert resp.status_code == 200
    assert resp.json()["style_used"] == "motivator"


def test_topper_opt_in_gets_topper_socratic_persisted(client, db_session):
    headers = _register_and_login(client, "styletopper@domain.com", experience_level="senior")
    session_id = _create_session(client, headers)

    user = db_session.query(User).filter(User.email == "styletopper@domain.com").first()
    user.topper_socratic_opt_in = True
    db_session.commit()

    resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "Explain decorators"},
        headers=headers
    )
    assert resp.status_code == 200
    assert resp.json()["style_used"] == "topper_socratic"
