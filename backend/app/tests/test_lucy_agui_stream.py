# Praxis924 — Lucy's AG-UI event stream, structured citations, and current-lesson
# inference.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Before this, the stream carried ONE untyped field (`data: {"t": "token"}`) plus
# an ad-hoc trailing metadata object — no event taxonomy, no lifecycle, no
# tool-call or state channel, so nothing interactive could be built on it.

import json

from app.tests._factory import core_domain
from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Framework, LessonSection, SectionType, Technology
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.mentor.services import lucy_service, lucy_usage


def _make_user(db_session, *, email):
    u = User(
        email=email, password_hash=get_password_hash("strongPassword123!"), full_name="U",
        experience_level=ExperienceLevel.fresher, target_role="Python Developer",
        role=UserRole.user, is_active=True,
    )
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    return u


def _register(client, email):
    """Register through the API rather than db_session.add.

    persist_stream_reply calls db.rollback() to clear failed state before writing.
    In production that only touches its own request-scoped session; here the test
    session IS the request session, so a directly-added-and-committed row gets
    rolled out from under the test (ObjectDeletedError). Registering through the
    API is how test_chat.py already avoids this.
    """
    client.post("/api/v1/auth/register", json={
        "email": email, "password": "strongPassword123!", "full_name": "U",
        "experience_level": "1-3_years", "target_role": "Python Developer",
    })
    return _login(client, email)


def _login(client, email):
    r = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _make_lesson(db_session, *, slug="agui", title="Decorators"):
    tech = Technology(name=f"Tech-{slug}", slug=f"tech-{slug}")
    db_session.add(tech)
    db_session.commit()
    fw = Framework(domain_id=core_domain(db_session, tech).id, name=f"FW-{slug}", slug=f"fw-{slug}")
    db_session.add(fw)
    db_session.commit()
    lesson = ContentItem(framework_id=fw.id, title=title, slug=slug, status=ContentStatus.published)
    db_session.add(lesson)
    db_session.commit()
    db_session.add(LessonSection(
        lesson_id=lesson.id, section_type=SectionType.main_explanation,
        content="A decorator wraps a function.", order_index=0,
    ))
    db_session.commit()
    db_session.refresh(lesson)
    return tech, fw, lesson


def _events(raw: str) -> list:
    """Parse the SSE body into AG-UI event dicts."""
    out = []
    for line in raw.splitlines():
        if line.startswith("data: "):
            out.append(json.loads(line[len("data: "):]))
    return out


def _types(evs) -> list:
    return [e["type"] for e in evs]


# ------------------------------ the event stream ------------------------------
def test_stream_emits_a_typed_agui_lifecycle(client, db_session, monkeypatch):
    h = _register(client, "agui1@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=h).json()["id"]
    monkeypatch.setattr(lucy_service, "stream_reply_tokens", lambda m, t=None: iter(["Hel", "lo"]))
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)

    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)
    assert resp.status_code == 200
    evs = _events(resp.text)
    t = _types(evs)
    assert t[0] == "RUN_STARTED"
    assert "TEXT_MESSAGE_START" in t and "TEXT_MESSAGE_END" in t
    assert t[-1] == "RUN_FINISHED"
    # Every event is typed — the whole point.
    assert all(e.get("type") for e in evs)


def test_reply_text_arrives_as_typed_content_deltas(client, db_session, monkeypatch):
    h = _register(client, "agui2@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=h).json()["id"]
    monkeypatch.setattr(lucy_service, "stream_reply_tokens", lambda m, t=None: iter(["Hel", "lo ", "there"]))
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)

    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)
    deltas = [e for e in _events(resp.text) if e["type"] == "TEXT_MESSAGE_CONTENT"]
    assert "".join(d["delta"] for d in deltas) == "Hello there"
    # All deltas belong to one message.
    assert len({d["messageId"] for d in deltas}) == 1


def test_legacy_token_shape_is_gone(client, db_session, monkeypatch):
    h = _register(client, "agui3@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=h).json()["id"]
    monkeypatch.setattr(lucy_service, "stream_reply_tokens", lambda m, t=None: iter(["x"]))
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)

    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)
    assert "[DONE]" not in resp.text          # sentinel retired
    for e in _events(resp.text):
        assert set(e.keys()) != {"t"}         # no bare {"t": ...} frames
    assert '"t":' not in resp.text


def test_style_metadata_still_reaches_the_client(client, db_session, monkeypatch):
    h = _register(client, "agui4@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=h).json()["id"]
    monkeypatch.setattr(lucy_service, "stream_reply_tokens", lambda m, t=None: iter(["x"]))
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)

    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)
    meta = [e for e in _events(resp.text) if e["type"] == "CUSTOM" and e["name"] == "lucy_meta"]
    assert len(meta) == 1
    assert "style" in meta[0]["value"]


def test_mid_stream_provider_failure_becomes_a_typed_error_event(client, db_session, monkeypatch):
    h = _register(client, "agui5@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=h).json()["id"]

    def _boom(_m, _t=None):
        yield "partial"
        raise RuntimeError("provider died")

    monkeypatch.setattr(lucy_service, "stream_reply_tokens", _boom)
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)

    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)
    errs = [e for e in _events(resp.text) if e["type"] == "RUN_ERROR"]
    assert len(errs) == 1
    from app.domains.mentor.api.chat import PROVIDER_ERROR_CODE
    assert errs[0]["code"] == PROVIDER_ERROR_CODE     # distinguishable from a limit refusal
    assert errs[0]["code"] != lucy_usage.LIMIT_ERROR_CODE


def test_partial_reply_still_persists_when_the_stream_breaks(client, db_session, monkeypatch):
    """persist_stream_reply's contract must survive the transport cutover."""
    h = _register(client, "agui6@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=h).json()["id"]

    def _boom(_m, _t=None):
        yield "half an answer"
        raise RuntimeError("provider died")

    monkeypatch.setattr(lucy_service, "stream_reply_tokens", _boom)
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)
    client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)

    # Query the DB directly rather than via the API, as test_chat.py does:
    # persist_stream_reply's rollback expires the session's identity map, so a
    # follow-up authenticated request would re-look-up a user this transaction
    # has already unwound. The persisted row is what's under test here.
    from app.domains.mentor.models.chat import ChatMessage
    ai = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.session_id == UUID(sid), ChatMessage.sender == "ai")
        .first()
    )
    assert ai is not None and "half an answer" in ai.content


# ------------------------------ citations ------------------------------
def test_lesson_scoped_turn_emits_a_navigable_reference(client, db_session, monkeypatch):
    h = _register(client, "agui7@x.com")
    _, _, lesson = _make_lesson(db_session, slug="ref1")
    # Read the id NOW: persist_stream_reply rolls back, which expires this ORM
    # instance, and in the test the rollback also unwinds the row itself.
    lesson_id = str(lesson.id)
    sid = client.post(
        "/api/v1/chat/sessions",
        json={"role": "Python Developer", "lesson_id": lesson_id}, headers=h,
    ).json()["id"]
    monkeypatch.setattr(lucy_service, "stream_reply_tokens", lambda m, t=None: iter(["x"]))
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)

    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)
    refs = [e for e in _events(resp.text) if e["type"] == "CUSTOM" and e["name"] == "curriculum_references"]
    assert len(refs) == 1
    ref = refs[0]["value"][0]
    assert ref["id"] == lesson_id
    assert ref["title"] == "Decorators"
    assert ref["url"] == f"/learn/lessons/{lesson_id}"   # a real learner route
    assert ref["kind"] == "lesson"


def test_references_are_persisted_so_they_survive_the_session_reload(client, db_session, monkeypatch):
    """Caught in a browser, not by a unit test: the client reloads the session
    from the DB right after each turn, so citations that lived only on the event
    stream vanished milliseconds after they appeared — and never survived a page
    refresh. The style badge survived only because style_used is persisted."""
    h = _register(client, "agui13@x.com")
    _, _, lesson = _make_lesson(db_session, slug="persistref")
    lesson_id = str(lesson.id)
    sid = client.post(
        "/api/v1/chat/sessions",
        json={"role": "Python Developer", "lesson_id": lesson_id}, headers=h,
    ).json()["id"]
    monkeypatch.setattr(lucy_service, "stream_reply_tokens", lambda m, t=None: iter(["x"]))
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)
    client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)

    from app.domains.mentor.models.chat import ChatMessage
    ai = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.session_id == UUID(sid), ChatMessage.sender == "ai")
        .first()
    )
    assert ai is not None
    assert ai.references, "citations must be persisted, not stream-only"
    assert ai.references[0]["url"] == f"/learn/lessons/{lesson_id}"


def test_ungrounded_reply_persists_null_references_not_empty_list(client, db_session, monkeypatch):
    h = _register(client, "agui14@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=h).json()["id"]
    monkeypatch.setattr(lucy_service, "stream_reply_tokens", lambda m, t=None: iter(["x"]))
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)
    client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)

    from app.domains.mentor.models.chat import ChatMessage
    ai = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.session_id == UUID(sid), ChatMessage.sender == "ai")
        .first()
    )
    assert ai.references is None


def test_ungrounded_turn_emits_no_references(client, db_session, monkeypatch):
    h = _register(client, "agui8@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=h).json()["id"]
    monkeypatch.setattr(lucy_service, "stream_reply_tokens", lambda m, t=None: iter(["x"]))
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _u: None)

    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=h)
    refs = [e for e in _events(resp.text) if e["type"] == "CUSTOM" and e["name"] == "curriculum_references"]
    assert refs == []


def test_technology_reference_uses_slug_not_id(db_session):
    """/learn/technologies/{slug} — an id there is a dead link."""
    tech, _, _ = _make_lesson(db_session, slug="slugcheck")
    from types import SimpleNamespace
    session = SimpleNamespace(lesson_id=None, framework_id=None, technology_id=tech.id)
    refs = lucy_service.build_curriculum_references(db_session, session)
    assert refs[0]["url"] == f"/learn/technologies/{tech.slug}"
    assert str(tech.id) not in refs[0]["url"]


# ------------------------ current-lesson inference ------------------------
def test_unscoped_turn_infers_the_learners_current_lesson(db_session):
    user = _make_user(db_session, email="agui9@x.com")
    _, _, lesson = _make_lesson(db_session, slug="infer1")
    db_session.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=False))
    db_session.commit()
    assert lucy_service.resolve_current_lesson_id(db_session, user) == lesson.id


def test_inference_picks_the_most_recently_touched_lesson(db_session):
    user = _make_user(db_session, email="agui10@x.com")
    _, _, old = _make_lesson(db_session, slug="old", title="Old")
    _, _, new = _make_lesson(db_session, slug="new", title="New")
    now = datetime.now(timezone.utc)
    db_session.add(LessonProgress(
        user_id=user.id, lesson_id=old.id, completed=True, updated_at=now - timedelta(days=3)))
    db_session.add(LessonProgress(
        user_id=user.id, lesson_id=new.id, completed=False, updated_at=now))
    db_session.commit()
    assert lucy_service.resolve_current_lesson_id(db_session, user) == new.id


def test_no_progress_infers_nothing(db_session):
    user = _make_user(db_session, email="agui11@x.com")
    assert lucy_service.resolve_current_lesson_id(db_session, user) is None


def test_explicit_scope_beats_the_inference(db_session):
    """The client saying "this lesson" must always win over what we guessed."""
    from types import SimpleNamespace
    user = _make_user(db_session, email="agui12@x.com")
    _, _, touched = _make_lesson(db_session, slug="touched", title="Touched")
    _, _, explicit = _make_lesson(db_session, slug="explicit", title="Explicit")
    db_session.add(LessonProgress(user_id=user.id, lesson_id=touched.id, completed=False))
    db_session.commit()

    session = SimpleNamespace(
        lesson_id=explicit.id, framework_id=None, technology_id=None, style_hint=None, role="x",
    )
    _instr, label, _aid, refs = lucy_service._resolve_grounding(
        db_session, session=session, user=user, grounding_override=None, exercise_attempt_id=None,
    )
    assert label == "lesson:Explicit"
    assert refs[0]["id"] == str(explicit.id)
