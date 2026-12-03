import uuid

from app.tests._factory import core_domain
from app.domains.curriculum.models.content import Technology, Framework, ContentItem, LessonSection, SectionType, ContentStatus


def _register_and_login(client, email="grounder@domain.com"):
    payload = {
        "email": email,
        "password": "strongPassword123!",
        "full_name": "Grounding Tester",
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


def _make_lesson(db_session, *, title="Understanding Decorators", section_content="Decorators wrap a function to extend its behavior."):
    tech = Technology(name="Python", slug=f"python-{uuid.uuid4().hex[:8]}")
    db_session.add(tech)
    db_session.flush()

    fw = Framework(domain_id=core_domain(db_session, tech).id, name="Core Language", slug=f"core-{uuid.uuid4().hex[:8]}")
    db_session.add(fw)
    db_session.flush()

    lesson = ContentItem(
        framework_id=fw.id, title=title, slug=f"lesson-{uuid.uuid4().hex[:8]}",
        status=ContentStatus.published,
    )
    db_session.add(lesson)
    db_session.flush()

    section = LessonSection(
        lesson_id=lesson.id, section_type=SectionType.main_explanation,
        content=section_content, order_index=0,
    )
    db_session.add(section)
    db_session.commit()
    return tech, fw, lesson


def test_session_scoped_to_lesson_grounds_replies(client, db_session):
    headers = _register_and_login(client, "groundlesson@domain.com")
    _, _, lesson = _make_lesson(db_session, title="Understanding Decorators")

    session_resp = client.post(
        "/api/v1/chat/sessions",
        json={"role": "Python Developer", "lesson_id": str(lesson.id)},
        headers=headers
    )
    assert session_resp.status_code == 201
    session_id = session_resp.json()["id"]
    assert session_resp.json()["lesson_id"] == str(lesson.id)

    msg_resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "What are decorators?"},
        headers=headers
    )
    assert msg_resp.status_code == 200
    assert msg_resp.json()["grounding_source"] == "lesson:Understanding Decorators"


def test_unscoped_session_has_no_grounding_regression_check(client):
    # Explicit regression check per specs/chat/spec.md: a session with no
    # curriculum reference behaves exactly as before — no grounding_source.
    headers = _register_and_login(client, "groundnone@domain.com")
    session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    assert session_resp.status_code == 201
    assert session_resp.json()["lesson_id"] is None
    session_id = session_resp.json()["id"]

    msg_resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "What are decorators?"},
        headers=headers
    )
    assert msg_resp.status_code == 200
    assert msg_resp.json()["grounding_source"] is None


def test_per_message_override_grounds_without_persisting_session_scope(client, db_session):
    headers = _register_and_login(client, "groundoverride@domain.com")
    _, _, lesson = _make_lesson(db_session, title="Generators Explained")

    session_resp = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers)
    session_id = session_resp.json()["id"]
    assert session_resp.json()["lesson_id"] is None

    msg_resp = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "What are generators?", "lesson_id": str(lesson.id)},
        headers=headers
    )
    assert msg_resp.status_code == 200
    assert msg_resp.json()["grounding_source"] == "lesson:Generators Explained"

    # The session itself was never scoped — only this one message's turn was.
    get_resp = client.get(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert get_resp.json()["lesson_id"] is None
