# Praxis924 — Phase 3: admin generate -> review/edit -> publish Hindi workflow.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Generate never auto-publishes; publish is blocked on a stale draft; an admin
edit reverts a row to draft; option count/order can never drift from English."""
import json
import uuid

from app.core.security import create_access_token, get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, LessonSection, LessonSectionTranslation, SectionType, Technology
from app.domains.identity.models.user import User, UserRole
from app.domains.curriculum.services import translation_service
from app.domains.curriculum.services.content_generation import LLMUnavailableError


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _lesson_with_content(db):
    s = _sfx()
    tech = Technology(name=f"Py-{s}", slug=f"py-{s}")
    db.add(tech)
    db.commit()
    domain = Domain(technology_id=tech.id, name=f"Fund-{s}", slug=f"fund-{s}", kind="specialization")
    db.add(domain)
    db.commit()
    fw = Framework(domain_id=domain.id, name=f"Fundamentals-{s}", slug=f"fundamentals-{s}")
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Dependency Injection", slug=f"di-{s}",
        topic="Dependency Injection", status=ContentStatus.published, version=1,
    )
    db.add(lesson)
    db.commit()
    section = LessonSection(
        lesson_id=lesson.id, section_type=SectionType.main_explanation,
        content="Dependency Injection lets a class receive its dependencies from outside.",
        rounds=0, order_index=0,
    )
    db.add(section)
    exercise = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.00",
        question="What does DI let a class do?",
        options=json.dumps(["Receive dependencies from outside", "Create its own dependencies"]),
        answer="Receive dependencies from outside", solution="DI decouples creation from use.",
        order_index=0,
    )
    db.add(exercise)
    db.commit()
    return lesson, section, exercise


def _admin(db) -> User:
    u = User(
        email=f"admin-{_sfx()}@ex.com", password_hash=get_password_hash("Str0ngPassw0rd!"),
        full_name="Admin", target_role="Admin", role=UserRole.admin,
    )
    db.add(u)
    db.commit()
    return u


def _auth_headers(user):
    token = create_access_token(subject=str(user.id), token_version=user.token_version)
    return {"Authorization": f"Bearer {token}"}


def _stub_translate(monkeypatch, *, section_text="HI SECTION", exercise=None):
    """Stand in for the LLM boundary so tests never depend on a real provider."""
    from app.integrations.ai import llm_service as llm_module

    monkeypatch.setattr(llm_module.llm_service, "translate_section", lambda **kw: section_text)
    monkeypatch.setattr(
        llm_module.llm_service, "translate_exercise",
        lambda **kw: exercise or {"question": "HI Q", "options": kw["options"], "solution": "HI SOL"},
    )


# --------------------------- generate never auto-publishes ---------------------------

def test_upsert_section_translation_survives_a_lost_race(db_session, monkeypatch):
    """Real bug found during the Python-curriculum bulk rollout: a request
    whose client had already moved on (killed/retried) kept running server-side
    and inserted a row LATE, colliding with a fresh retry's own INSERT attempt
    for the same (section_id, language) — an unhandled 500 (`UniqueViolation`
    on `uq_section_translation_lang`). Reproduce the exact race: the row
    genuinely exists, but the SELECT that checks for it is forced to return a
    stale "not found" (as a concurrent transaction's read would, mid-race) —
    so the code takes the INSERT branch and must recover from the resulting
    IntegrityError by updating instead of crashing."""
    from app.domains.curriculum.services import translation_service

    lesson, section, _exercise = _lesson_with_content(db_session)
    db_session.add(LessonSectionTranslation(
        section_id=section.id, language="hi", status="draft",
        content="ALREADY THERE (the racing request)", source_version=lesson.version,
    ))
    db_session.commit()

    real_query = db_session.query
    call_count = {"n": 0}

    def stale_read_once(model):
        q = real_query(model)
        if model is LessonSectionTranslation and call_count["n"] == 0:
            call_count["n"] += 1
            # Force the "no row found yet" branch even though one exists —
            # simulates the stale read that causes the real race.
            class _EmptyQuery:
                def filter(self, *a, **kw):
                    return self
                def first(self):
                    return None
            return _EmptyQuery()
        return q

    monkeypatch.setattr(db_session, "query", stale_read_once)
    translation_service._upsert_section_translation(
        db_session, section.id, "hi", "UPDATED VIA RACE-RECOVERY", lesson.version,
    )

    monkeypatch.undo()
    row = db_session.query(LessonSectionTranslation).filter(
        LessonSectionTranslation.section_id == section.id, LessonSectionTranslation.language == "hi",
    ).one()
    assert row.content == "UPDATED VIA RACE-RECOVERY"  # recovered, not a duplicate-row crash


def test_generate_never_auto_publishes(client, db_session, monkeypatch):
    lesson, section, exercise = _lesson_with_content(db_session)
    admin = _admin(db_session)
    headers = _auth_headers(admin)
    _stub_translate(monkeypatch)

    resp = client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["translated_sections"] == 1
    assert body["translated_exercises"] == 1
    assert body["failed"] == []

    review = client.get(f"/api/v1/admin/content/{lesson.id}/translations/hi", headers=headers).json()
    assert review["sections"][0]["status"] == "draft"
    assert review["exercises"][0]["status"] == "draft"
    assert review["sections"][0]["content"] == "HI SECTION"
    assert review["sections"][0]["stale"] is False

    # a draft is NEVER served to a learner — GET /content/items must still be English.
    from app.domains.curriculum.services import content_localization
    out = content_localization.localize_learner_content(db_session, lesson, "hi")
    assert out.sections[0].content == section.content  # unchanged, still English


def test_llm_unavailable_returns_503_and_writes_nothing(client, db_session, monkeypatch):
    lesson, section, exercise = _lesson_with_content(db_session)
    admin = _admin(db_session)
    headers = _auth_headers(admin)
    from app.integrations.ai import llm_service as llm_module
    monkeypatch.setattr(llm_module.llm_service, "translate_section", lambda **kw: None)
    monkeypatch.setattr(llm_module.llm_service, "translate_exercise", lambda **kw: None)

    resp = client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)
    assert resp.status_code == 503

    review = client.get(f"/api/v1/admin/content/{lesson.id}/translations/hi", headers=headers).json()
    assert review["sections"][0]["status"] is None  # no row written


# --------------------------- admin review / edit ---------------------------

def test_admin_can_edit_draft_before_publishing(client, db_session, monkeypatch):
    lesson, section, exercise = _lesson_with_content(db_session)
    admin = _admin(db_session)
    headers = _auth_headers(admin)
    _stub_translate(monkeypatch)
    client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)

    resp = client.patch(
        f"/api/v1/admin/content/translations/sections/{section.id}?language=hi",
        json={"content": "EDITED HI TEXT"}, headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["content"] == "EDITED HI TEXT"
    assert resp.json()["status"] == "draft"

    review = client.get(f"/api/v1/admin/content/{lesson.id}/translations/hi", headers=headers).json()
    assert review["sections"][0]["content"] == "EDITED HI TEXT"


def test_exercise_translation_option_count_must_match_english(client, db_session, monkeypatch):
    lesson, section, exercise = _lesson_with_content(db_session)
    admin = _admin(db_session)
    headers = _auth_headers(admin)
    _stub_translate(monkeypatch)
    client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)

    # dropping an option must be rejected -- option count/order IS grading identity.
    resp = client.patch(
        f"/api/v1/admin/content/translations/exercises/{exercise.id}?language=hi",
        json={"options": ["only one option"]}, headers=headers,
    )
    assert resp.status_code >= 400


def test_generate_with_malformed_option_reply_is_reported_as_failed_not_persisted(client, db_session, monkeypatch):
    lesson, section, exercise = _lesson_with_content(db_session)
    admin = _admin(db_session)
    headers = _auth_headers(admin)
    # AI drops an option -- must be discarded, not silently corrupt the exercise.
    _stub_translate(monkeypatch, exercise={"question": "HI Q", "options": ["only one"], "solution": "x"})

    resp = client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)
    body = resp.json()
    assert body["translated_exercises"] == 0
    assert f"exercise:{exercise.id}" in body["failed"]

    review = client.get(f"/api/v1/admin/content/{lesson.id}/translations/hi", headers=headers).json()
    assert review["exercises"][0]["status"] is None  # nothing written


# --------------------------- publish + staleness gate ---------------------------

def test_publish_makes_translation_live_and_matches_answer_identity(client, db_session, monkeypatch):
    lesson, section, exercise = _lesson_with_content(db_session)
    admin = _admin(db_session)
    headers = _auth_headers(admin)
    _stub_translate(monkeypatch)
    client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)

    resp = client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/publish", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["published_sections"] == 1
    assert body["published_exercises"] == 1
    assert body["blocked_sections"] == []

    from app.domains.curriculum.services import content_localization
    out = content_localization.localize_learner_content(db_session, lesson, "hi")
    assert out.sections[0].content == "HI SECTION"
    assert out.exercises[0].answer == exercise.answer  # untouched regardless of language
    assert out.translation_stale is False


def test_stale_draft_is_blocked_from_publishing(client, db_session, monkeypatch):
    """A draft translated against an OLDER lesson version must never be publishable
    as if it matched current English — it has to be regenerated first."""
    lesson, section, exercise = _lesson_with_content(db_session)
    admin = _admin(db_session)
    headers = _auth_headers(admin)
    _stub_translate(monkeypatch)
    client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)

    # English content changes -- exactly what any admin edit/regenerate does.
    lesson.version = 2
    db_session.commit()

    resp = client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/publish", headers=headers)
    body = resp.json()
    assert body["published_sections"] == 0
    assert str(section.id) in body["blocked_sections"]
    assert body["published_exercises"] == 0
    assert str(exercise.id) in body["blocked_exercises"]

    # regenerating against the NEW version un-blocks it.
    client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)
    resp2 = client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/publish", headers=headers)
    body2 = resp2.json()
    assert body2["published_sections"] == 1
    assert body2["published_exercises"] == 1


def test_regenerating_a_published_translation_takes_it_offline_until_republished(client, db_session, monkeypatch):
    """Regenerate must never overwrite a still-published row's text while it's
    live — it goes to draft (falls back to English for learners) until re-reviewed
    and explicitly re-published."""
    lesson, section, exercise = _lesson_with_content(db_session)
    admin = _admin(db_session)
    headers = _auth_headers(admin)
    _stub_translate(monkeypatch, section_text="HI V1")
    client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)
    client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/publish", headers=headers)

    from app.domains.curriculum.services import content_localization
    out = content_localization.localize_learner_content(db_session, lesson, "hi")
    assert out.sections[0].content == "HI V1"  # live

    # English changes, admin regenerates.
    lesson.version = 2
    db_session.commit()
    _stub_translate(monkeypatch, section_text="HI V2 DRAFT")
    client.post(f"/api/v1/admin/content/{lesson.id}/translations/hi/generate", headers=headers)

    out2 = content_localization.localize_learner_content(db_session, lesson, "hi")
    # the new draft text is NOT live -- falls back to English, never serves the
    # unreviewed draft and never keeps serving the old (now-orphaned) published text.
    assert out2.sections[0].content == section.content

    review = client.get(f"/api/v1/admin/content/{lesson.id}/translations/hi", headers=headers).json()
    assert review["sections"][0]["status"] == "draft"
    assert review["sections"][0]["content"] == "HI V2 DRAFT"
