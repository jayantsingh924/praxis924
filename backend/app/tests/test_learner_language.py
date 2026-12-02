# Praxis924 — learner language preference + localized content (EN/HI feature).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Vertical slice: one lesson, one exercise, English + Hindi.

Proves the contract from CLAUDE.md's "English + Hindi Learning Language
Feature" note:
  - default/persist/switch of `User.preferred_language`
  - localize_learner_content overlays translated text but never the answer
  - switching EN -> HI -> EN never touches progress/mastery identity
"""
import json
import uuid

from app.core.security import create_access_token, get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseTranslation, ExerciseType, Framework, LessonSection, LessonSectionTranslation, SectionType, Technology
from app.domains.identity.models.user import User
from app.domains.curriculum.services import content_localization


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _published_lesson_with_exercise(db):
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
        topic="Dependency Injection", status=ContentStatus.published,
    )
    db.add(lesson)
    db.commit()
    section = LessonSection(
        lesson_id=lesson.id, section_type=SectionType.main_explanation,
        content="Dependency Injection allows a class to receive its dependencies from outside.",
        rounds=0, order_index=0,
    )
    db.add(section)
    exercise = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.01",
        question="What does Dependency Injection let a class do?",
        options=json.dumps(["Receive dependencies from outside", "Create its own dependencies",
                            "Ignore its dependencies", "Delete its dependencies"]),
        answer="Receive dependencies from outside",
        solution="DI decouples object creation from use.",
        order_index=0,
    )
    db.add(exercise)
    db.commit()
    return lesson, section, exercise


def _learner(db, language=None) -> User:
    kwargs = dict(
        email=f"lang-{_sfx()}@ex.com", password_hash=get_password_hash("Str0ngPassw0rd!"),
        full_name="L", target_role="Backend Engineer",
    )
    if language is not None:
        kwargs["preferred_language"] = language
    u = User(**kwargs)
    db.add(u)
    db.commit()
    return u


def _auth_headers(user):
    token = create_access_token(subject=str(user.id), token_version=user.token_version)
    return {"Authorization": f"Bearer {token}"}


# --------------------------- language preference ---------------------------

def test_default_language_is_english(db_session):
    user = _learner(db_session)
    assert user.preferred_language == "en"


def test_switch_language_persists_via_profile_patch(client, db_session):
    user = _learner(db_session)
    headers = _auth_headers(user)

    resp = client.patch("/api/v1/users/me", json={"preferred_language": "hi"}, headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["preferred_language"] == "hi"

    db_session.refresh(user)
    assert user.preferred_language == "hi"

    # switch back
    resp = client.patch("/api/v1/users/me", json={"preferred_language": "en"}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["preferred_language"] == "en"


# --------------------------- content localization ---------------------------

def test_localize_falls_back_to_english_with_no_translation(db_session):
    lesson, section, exercise = _published_lesson_with_exercise(db_session)
    out = content_localization.localize_learner_content(db_session, lesson, "hi")
    assert out.sections[0].content == section.content
    assert out.exercises[0].question == exercise.question


def test_localize_overlays_published_hindi_translation(db_session):
    lesson, section, exercise = _published_lesson_with_exercise(db_session)

    db_session.add(LessonSectionTranslation(
        section_id=section.id, language="hi", status="published",
        content="Dependency Injection ka simple matlab hai ki class apni dependencies "
                "khud create nahi karti, balki unhe bahar se receive karti hai.",
    ))
    db_session.add(ExerciseTranslation(
        exercise_id=exercise.id, language="hi", status="published",
        question="Dependency Injection se class kya kar paati hai?",
        options=json.dumps(["Bahar se dependencies receive karna", "Apni dependencies khud banana",
                            "Dependencies ko ignore karna", "Dependencies delete karna"]),
        solution="DI object creation ko use se alag kar deta hai.",
    ))
    db_session.commit()

    out_en = content_localization.localize_learner_content(db_session, lesson, "en")
    out_hi = content_localization.localize_learner_content(db_session, lesson, "hi")

    # Same underlying identity (ids) regardless of language.
    assert out_en.id == out_hi.id
    assert out_en.sections[0].id == out_hi.sections[0].id
    assert out_en.exercises[0].id == out_hi.exercises[0].id

    # Presentation text differs...
    assert out_en.sections[0].content != out_hi.sections[0].content
    assert out_en.exercises[0].question != out_hi.exercises[0].question

    # ...but the answer (scoring identity) is never overlaid.
    assert out_en.exercises[0].answer == out_hi.exercises[0].answer == "Receive dependencies from outside"

    # translated against the lesson's current version -> not stale.
    assert out_hi.translation_stale is False
    # English is never "translated", so the flag has nothing to say about it.
    assert out_en.translation_stale is None


def test_stale_translation_is_flagged_when_english_source_moves_on(db_session):
    """The staleness signal reuses `ContentItem.version` — the SAME counter every
    regeneration/section-edit/exercise-edit path already bumps (content_generation.py,
    generation_workflow.py) — rather than inventing a parallel versioning scheme."""
    lesson, section, exercise = _published_lesson_with_exercise(db_session)
    assert lesson.version == 1

    db_session.add(LessonSectionTranslation(
        section_id=section.id, language="hi", status="published",
        content="Hindi text, translated against v1.", source_version=1,
    ))
    db_session.commit()

    # English content changes -> exactly what every regeneration/edit path does.
    lesson.version = 2
    db_session.commit()

    out = content_localization.localize_learner_content(db_session, lesson, "hi")
    assert out.sections[0].content == "Hindi text, translated against v1."  # still served...
    assert out.translation_stale is True  # ...but flagged as outdated, never silently equivalent.


def test_unpublished_translation_is_never_served(db_session):
    lesson, section, _exercise = _published_lesson_with_exercise(db_session)
    db_session.add(LessonSectionTranslation(
        section_id=section.id, language="hi", status="draft", content="DRAFT HINDI TEXT",
    ))
    db_session.commit()

    out = content_localization.localize_learner_content(db_session, lesson, "hi")
    assert out.sections[0].content == section.content
    assert out.sections[0].content != "DRAFT HINDI TEXT"


def test_resolve_language_prefers_explicit_over_stored_preference():
    assert content_localization.resolve_language("en", "hi") == "en"
    assert content_localization.resolve_language(None, "hi") == "hi"
    assert content_localization.resolve_language(None, None) == "en"
    assert content_localization.resolve_language("fr", "hi") == "hi"  # unsupported explicit falls through
    assert content_localization.resolve_language(None, "fr") == "en"  # unsupported stored -> en


# --------------------------- endpoint + Lucy language plumbing ---------------------------

def test_get_item_endpoint_serves_hindi_for_learner_preference(client, db_session):
    lesson, section, exercise = _published_lesson_with_exercise(db_session)
    db_session.add(LessonSectionTranslation(
        section_id=section.id, language="hi", status="published", content="HINDI SECTION TEXT",
    ))
    db_session.commit()

    hi_learner = _learner(db_session, language="hi")
    headers = _auth_headers(hi_learner)

    resp = client.get(f"/api/v1/content/items/{lesson.id}", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["sections"][0]["content"] == "HINDI SECTION TEXT"

    # explicit ?lang=en overrides the stored "hi" preference
    resp_en = client.get(f"/api/v1/content/items/{lesson.id}?lang=en", headers=headers)
    assert resp_en.json()["sections"][0]["content"] == section.content


def test_correct_option_index_grades_by_position_not_localized_text(db_session):
    """Phase 2 finding, real production lesson ("Request Bodies with Pydantic"):
    grading an MCQ by comparing the picked option's DISPLAYED text against
    `answer` breaks the moment `options` is localized — a Hindi learner who
    picks the (translated) correct option would be graded wrong, because
    `answer` stays English. `correct_option_index` must be computed from the
    CANONICAL English options/answer and hold regardless of which language is
    displayed, in TWO cases: an option that IS translated (prose), and one
    that ISN'T (a code/identifier option some MCQs correctly leave in English —
    the real lesson had both, and the code-only ones coincidentally still
    matched under the old buggy text-comparison, masking the bug on those
    specific questions)."""
    lesson, section, _ = _published_lesson_with_exercise(db_session)

    prose_ex = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.10",
        question="What does DI let a class do?",
        options=json.dumps(["Receive dependencies from outside", "Create its own dependencies"]),
        answer="Receive dependencies from outside", order_index=1,
    )
    code_ex = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.11",
        question="Which attribute has a default of False?",
        options=json.dumps(["title", "completed"]),
        answer="completed", order_index=2,
    )
    db_session.add_all([prose_ex, code_ex])
    db_session.commit()

    db_session.add(ExerciseTranslation(
        exercise_id=prose_ex.id, language="hi", status="published",
        question="DI se class kya kar paati hai?",
        options=json.dumps(["Bahar se dependencies receive karna", "Apni dependencies khud banana"]),
    ))
    db_session.add(ExerciseTranslation(
        exercise_id=code_ex.id, language="hi", status="published",
        question="Kaunsa attribute default False rakhta hai?",
        # Correctly left untranslated — it's a code identifier, not prose.
        options=json.dumps(["title", "completed"]),
    ))
    db_session.commit()

    out = content_localization.localize_learner_content(db_session, lesson, "hi")
    prose_out = next(e for e in out.exercises if e.id == prose_ex.id)
    code_out = next(e for e in out.exercises if e.id == code_ex.id)

    # The prose case: the OLD bug. Text comparison against the untouched
    # English `answer` would find no match at all among the Hindi options.
    assert prose_out.answer not in prose_out.options
    # The index-based fix still finds it correctly.
    assert prose_out.correct_option_index == 0
    assert prose_out.options[prose_out.correct_option_index] == "Bahar se dependencies receive karna"

    # The code case: happens to still work under old text comparison (masks
    # the bug on THIS question specifically) — the index fix agrees either way.
    assert code_out.answer in code_out.options
    assert code_out.correct_option_index == 1
    assert code_out.options[code_out.correct_option_index] == "completed"


def test_switching_language_never_touches_progress_fields(db_session):
    """EN -> HI -> EN must not alter any learning-state column. `preferred_language`
    is the ONLY column this test writes; everything else stays untouched, which is
    the whole point of it being presentation-only."""
    user = _learner(db_session)
    before = (user.learning_track, user.goal, user.experience_level, user.onboarding_completed)

    user.preferred_language = "hi"
    db_session.commit()
    user.preferred_language = "en"
    db_session.commit()
    db_session.refresh(user)

    after = (user.learning_track, user.goal, user.experience_level, user.onboarding_completed)
    assert before == after
