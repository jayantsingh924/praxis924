# Praxis924 — tests for D3 (harden-generation-review-publish-ux): cooperative,
# between-step cancellation of generation — deliberately NOT via DBOS.cancel_workflow().
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Investigated against the real vendored dbos==2.23.0 source: DBOS.cancel_workflow() only
# preempts ASYNC preemptible=True steps, and every step in generation_workflow.py is a plain
# synchronous @DBOS.step(). So cancellation here is a plain cooperative DB-flag check
# (`_check_cancelled`) called BETWEEN existing step boundaries — same `.__wrapped__` direct-call
# technique as test_generation_provider_outage_rerunnable.py.

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationRun, GenerationRunStatus, GenerationStatus, LessonLevel, LessonSection, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.curriculum.workflows import generation_workflow as gw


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


def _seed_lesson(db) -> ContentItem:
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="Cancel", slug=f"cancel-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="CancelD", slug=f"cancel-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="CancelP", slug=f"cancel-path-{sfx}", order_index=0)
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Cancel lesson", slug=f"cancel-lesson-{sfx}", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content="objective: survive a cancellation request",
        status=ContentStatus.draft, generation_status=GenerationStatus.pending,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _enqueue_run_row(db, lesson) -> GenerationRun:
    run = GenerationRun(
        lesson_id=lesson.id, framework_id=lesson.framework_id,
        status=GenerationRunStatus.queued, kind="generate", attempt=1,
        review_status="skipped",
    )
    db.add(run)
    lesson.generation_status = GenerationStatus.generating
    lesson.generation_error = None
    db.add(lesson)
    db.commit()
    db.refresh(run)
    return run


def _admin(db):
    u = User(
        email=f"cancel-admin-{uuid.uuid4().hex[:8]}@praxis-dev.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Cancel Admin", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.admin, is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _headers(client, user) -> dict:
    r = client.post("/api/v1/auth/token",
                    json={"email": user.email, "password": "strongPassword123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _call_workflow(lesson, run, **kw):
    return gw.generate_lesson_workflow.__wrapped__(str(lesson.id), str(run.id), **kw)


# ── 1. Cancel requested before grounding even starts ────────────────────────────────────────

def test_cancel_requested_before_grounding_stops_before_any_section_is_written(workflow_db):
    db = workflow_db
    lesson = _seed_lesson(db)
    run = _enqueue_run_row(db, lesson)
    run.cancel_requested = True
    db.add(run)
    db.commit()

    with pytest.raises(gw.GenerationCancelledError):
        _call_workflow(lesson, run, run_review=False)

    db.refresh(run)
    db.refresh(lesson)
    assert run.status == GenerationRunStatus.failed
    assert run.was_cancelled is True
    assert lesson.generation_status == GenerationStatus.failed
    assert (
        db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).count() == 0
    ), "cancelling before grounding must leave zero sections persisted"


# ── 2. Cancel requested after sections persist but before exercises ────────────────────────

def test_cancel_requested_after_sections_keeps_the_persisted_sections(workflow_db, monkeypatch):
    """Mirrors an admin clicking Cancel WHILE sections are being written: by the time the
    workflow's own cooperative check runs (right after `_persist_sections_step`), the request
    has landed. Partial output must survive exactly like any other failure — no new deletion
    path (design D3 point 5)."""
    db = workflow_db
    lesson = _seed_lesson(db)
    run = _enqueue_run_row(db, lesson)

    real_persist = gw._persist_sections_step

    def _persist_then_request_cancel(content_id, sections):
        real_persist(content_id, sections)
        # Simulate the admin's cancel request landing exactly at this point.
        db.query(GenerationRun).filter(GenerationRun.id == run.id).update(
            {GenerationRun.cancel_requested: True}
        )
        db.commit()

    monkeypatch.setattr(gw, "_persist_sections_step", _persist_then_request_cancel)

    with pytest.raises(gw.GenerationCancelledError):
        _call_workflow(lesson, run, run_review=False)

    db.refresh(run)
    assert run.status == GenerationRunStatus.failed
    assert run.was_cancelled is True
    section_count = db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).count()
    assert section_count == 4, (
        "sections persisted before the cancel was noticed must be left exactly where the "
        "existing persistence step put them — cancellation does not delete anything"
    )


# ── 3. An ordinary failure is NOT mislabeled as a cancellation ─────────────────────────────

def test_ordinary_failure_is_not_mislabeled_as_cancelled(workflow_db, monkeypatch):
    from app.domains.curriculum.services.content_generation import LLMUnavailableError

    db = workflow_db
    lesson = _seed_lesson(db)
    run = _enqueue_run_row(db, lesson)
    monkeypatch.setattr(
        gw, "_gen_section_step",
        lambda *a, **kw: (_ for _ in ()).throw(LLMUnavailableError("simulated outage")),
    )

    with pytest.raises(LLMUnavailableError):
        _call_workflow(lesson, run, run_review=False)

    db.refresh(run)
    assert run.status == GenerationRunStatus.failed
    assert run.was_cancelled is False, (
        "an unrelated provider failure must never be reported to the UI as a cancellation"
    )


# ── 4. The cancel endpoint itself: accepted, and refused when nothing to cancel ────────────

def test_cancel_endpoint_sets_cancel_requested_on_the_generating_run(client, db_session):
    admin = _admin(db_session)
    lesson = _seed_lesson(db_session)
    run = _enqueue_run_row(db_session, lesson)

    r = client.post(
        f"/api/v1/admin/content/{lesson.id}/generation/cancel",
        headers=_headers(client, admin),
    )
    assert r.status_code == 200, r.text
    assert r.json()["id"] == str(run.id)

    db_session.refresh(run)
    assert run.cancel_requested is True


def test_cancel_endpoint_refuses_with_409_when_nothing_is_generating(client, db_session):
    admin = _admin(db_session)
    lesson = _seed_lesson(db_session)
    # No GenerationRun row at all — nothing to cancel.

    r = client.post(
        f"/api/v1/admin/content/{lesson.id}/generation/cancel",
        headers=_headers(client, admin),
    )
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "NO_ACTIVE_GENERATION"
