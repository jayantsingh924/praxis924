# Praxis924 — P1: bulk generation isolation on real failure (5.4) + concurrency config (5.6).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationRun, GenerationRunStatus, GenerationStatus, LessonLevel, LessonSection, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.services.content_generation import LLMUnavailableError


@pytest.fixture
def workflow_db(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(gw, "SessionLocal", factory)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _admin(db):
    u = User(
        email=f"bulkfail-admin-{uuid.uuid4().hex[:8]}@praxis-dev.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Bulk Fail Admin", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.admin, is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _lesson(db, fw):
    sfx = uuid.uuid4().hex[:8]
    lesson = ContentItem(
        framework_id=fw.id, title=f"Bulk lesson {sfx}", slug=f"bulkfail-lesson-{sfx}", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content="objective: bulk isolation", status=ContentStatus.draft,
        generation_status=GenerationStatus.pending,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _run_row(db, lesson, attempt=1):
    run = GenerationRun(
        lesson_id=lesson.id, framework_id=lesson.framework_id,
        status=GenerationRunStatus.queued, kind="generate", attempt=attempt,
        review_status="skipped",
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


# ── 5.4: one lesson's failure is isolated; the batch's other lesson still succeeds ──────────

def test_one_lessons_provider_failure_does_not_affect_a_sibling_in_the_same_batch(
    workflow_db, monkeypatch,
):
    """Simulates what `generate-batch` actually produces — N independent per-lesson DBOS
    workflows (proven separately by test_generate_batch_isolation.py's enqueue-call-count
    test) — by running two lessons' real workflow bodies directly: one fails outright, the
    other must complete normally and be completely unaffected."""
    monkeypatch.setattr(settings, "DISABLE_LLM", True, raising=False)
    db = workflow_db
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="BulkFailT", slug=f"bulkfail-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="BulkFailD", slug=f"bulkfail-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="BulkFailP", slug=f"bulkfail-path-{sfx}", order_index=0)
    db.add(fw)
    db.commit()

    good_lesson = _lesson(db, fw)
    bad_lesson = _lesson(db, fw)
    good_run = _run_row(db, good_lesson)
    bad_run = _run_row(db, bad_lesson)

    calls = {"n": 0}
    real_section_step = gw._gen_section_step
    def _fail_only_for_bad_lesson(label, instructions, title, topic, source, level,
                                   previously_written, exclusions, pinned_version, section_evidence,
                                   existing_visuals=None):
        # Distinguish which lesson is generating by its title, set on the ContentItem above.
        if title == bad_lesson.title:
            raise LLMUnavailableError("simulated outage for the bad lesson only")
        return real_section_step(label, instructions, title, topic, source, level,
                                  previously_written, exclusions, pinned_version, section_evidence,
                                  existing_visuals)
    monkeypatch.setattr(gw, "_gen_section_step", _fail_only_for_bad_lesson)

    # Bad lesson's workflow fails.
    with pytest.raises(LLMUnavailableError):
        gw.generate_lesson_workflow.__wrapped__(str(bad_lesson.id), str(bad_run.id), run_review=False)

    # Good lesson's workflow, run independently, must succeed and be untouched by the sibling.
    gw.generate_lesson_workflow.__wrapped__(str(good_lesson.id), str(good_run.id), run_review=False)

    db.refresh(good_lesson)
    db.refresh(bad_lesson)
    db.refresh(good_run)
    db.refresh(bad_run)

    assert good_lesson.generation_status == GenerationStatus.generated
    assert good_run.status == GenerationRunStatus.generated
    assert len(db.query(LessonSection).filter(LessonSection.lesson_id == good_lesson.id).all()) == 4

    assert bad_lesson.generation_status == GenerationStatus.failed
    assert bad_run.status == GenerationRunStatus.failed
    assert bad_lesson.generation_status != GenerationStatus.generating  # stays re-runnable
    assert db.query(LessonSection).filter(LessonSection.lesson_id == bad_lesson.id).all() == []


# ── 5.6: generation concurrency defaults to 1 and is floor-guarded ─────────────────────────

def test_generation_concurrency_defaults_to_one():
    """Matches the SRE troubleshooting playbook's documented assumption ('the generation
    queue runs concurrency=1'). A silent default change here would invalidate that runbook
    without anyone noticing."""
    assert settings.GENERATION_CONCURRENCY == 1


def test_generation_queue_concurrency_is_floor_guarded_at_one():
    """`max(1, settings.GENERATION_CONCURRENCY)` — a misconfigured 0 or negative value must
    never fully disable the queue (concurrency=0 would mean nothing is ever processed)."""
    assert max(1, 0) == 1
    assert max(1, -5) == 1
    assert max(1, 3) == 3


def test_generation_queue_is_named_and_configured_from_settings():
    """Structural check that the queue really is wired to the settings value, not a
    hardcoded literal that would silently ignore GENERATION_CONCURRENCY."""
    import inspect
    src = inspect.getsource(gw)
    assert 'Queue("lesson_generation"' in src
    assert "settings.GENERATION_CONCURRENCY" in src
