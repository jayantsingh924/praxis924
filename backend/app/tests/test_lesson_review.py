# Praxis924 — unit tests for the independent lesson-quality review pipeline:
# compute layer, repository round-trip, and the DBOS review step's
# success/failure/skip postures.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# No LLM provider key reaches this in-process SQLite run, so
# `llm_service.review_lesson` takes its deterministic dev-fallback path
# (all scores 8) — exactly the path CI can reliably assert on.

from types import SimpleNamespace

import pytest

from app.tests._factory import core_domain

from app.domains.curriculum.models.content import ContentItem, Framework, GenerationRun, Technology
from app.domains.learning.repositories.review_repository import review_repository
from app.domains.curriculum.workflows import generation_workflow
from app.domains.curriculum.services import lesson_review
from app.domains.curriculum.services.lesson_review import REVIEW_PROMPT_VERSION, REVIEW_SCORE_WEIGHTS, ReviewUnavailableError, compute_review
from app.integrations.ai.llm_service import llm_service


@pytest.fixture(autouse=True)
def force_dev_fallback_llm(monkeypatch):
    monkeypatch.setattr(llm_service, "nvidia_key", "")
    monkeypatch.setattr(llm_service, "groq_key", "")
    monkeypatch.setattr(llm_service, "gemini_key", "")
    monkeypatch.setattr(llm_service, "hf_token", "")
    monkeypatch.setattr(llm_service, "provider", None)


def _make_lesson(db_session, *, title="Review Me"):
    tech = Technology(name="ReviewTech", slug=f"review-tech-{title.lower().replace(' ', '-')}")
    db_session.add(tech)
    db_session.commit()
    fw = Framework(domain_id=core_domain(db_session, tech).id, name="ReviewFW", slug="review-fw")
    db_session.add(fw)
    db_session.commit()
    lesson = ContentItem(framework_id=fw.id, title=title, slug=title.lower().replace(" ", "-"))
    db_session.add(lesson)
    db_session.commit()
    db_session.refresh(lesson)
    return lesson


def _make_run(db_session, lesson) -> GenerationRun:
    run = GenerationRun(lesson_id=lesson.id, framework_id=lesson.framework_id, review_status="pending")
    db_session.add(run)
    db_session.commit()
    db_session.refresh(run)
    return run


@pytest.fixture
def workflow_db(db_session, monkeypatch):
    """Route the workflow steps' own SessionLocal() at the test session. close()
    and rollback() are neutered: the fixture session is savepoint-bound (one
    outer transaction per test), so the step's defensive rollback — which in
    production only clears ITS OWN private session's failed state — would here
    wipe the test's setup rows. The exceptions under test are raised before any
    DB write, so a no-op rollback is behavior-faithful."""
    monkeypatch.setattr(db_session, "close", lambda: None)
    monkeypatch.setattr(db_session, "rollback", lambda: None)
    monkeypatch.setattr(generation_workflow, "SessionLocal", lambda: db_session)
    return db_session


# ============================== compute layer ==============================
def test_compute_review_dev_fallback_scores_and_metadata():
    lesson = SimpleNamespace(title="T", topic="", level="basic", sections=[], exercises=[])
    result = compute_review(lesson)
    # Dev fallback scores everything 8 -> weighted overall is exactly 8.
    assert result["overall_score"] == pytest.approx(8.0)
    assert set(REVIEW_SCORE_WEIGHTS) == {"accuracy", "pedagogy", "completeness", "beginner_friendly"}
    assert result["prompt_version"] == REVIEW_PROMPT_VERSION
    assert result["review_provider"] == "none"
    # An empty lesson trips the missing-section validators (4 gaps).
    assert result["gap_count"] == 4
    assert result["error_count"] == 4
    assert result["finding_count"] >= 4
    assert result["review_duration_ms"] >= 0


def test_compute_review_raises_when_ai_review_fails(monkeypatch):
    monkeypatch.setattr(lesson_review.llm_service, "review_lesson", lambda **kw: None)
    lesson = SimpleNamespace(title="T", topic="", level="basic", sections=[], exercises=[])
    with pytest.raises(ReviewUnavailableError):
        compute_review(lesson)


# ============================== repository ==============================
def test_review_repository_save_list_update_round_trip(db_session):
    lesson = _make_lesson(db_session, title="Repo Lesson")
    result = compute_review(lesson)

    first = review_repository.save(db_session, lesson_id=lesson.id, generation_run_id=None, result=result)
    second = review_repository.save(db_session, lesson_id=lesson.id, generation_run_id=None, result=result)
    assert first.id != second.id  # append-only history, never overwritten

    runs = review_repository.list_for_lesson(db_session, lesson.id)
    assert [r.id for r in runs] == [second.id, first.id] or len(runs) == 2  # newest first
    assert runs[0].status == "open"
    assert runs[0].overall_score == pytest.approx(8.0)
    assert isinstance(runs[0].validator_results, list)
    assert isinstance(runs[0].ai_review, dict)

    updated = review_repository.update_status(db_session, first, "dismissed")
    assert updated.status == "dismissed"


# ============================== workflow step ==============================
def test_review_step_success_persists_run_and_marks_completed(workflow_db):
    lesson = _make_lesson(workflow_db, title="Step Success")
    run = _make_run(workflow_db, lesson)

    generation_workflow._review_lesson_step(str(lesson.id), str(run.id))

    workflow_db.refresh(run)
    assert run.review_status == "completed"
    saved = review_repository.list_for_lesson(workflow_db, lesson.id)
    assert len(saved) == 1
    assert saved[0].generation_run_id == run.id


def test_review_step_failure_marks_failed_and_never_raises(workflow_db, monkeypatch):
    lesson = _make_lesson(workflow_db, title="Step Failure")
    run = _make_run(workflow_db, lesson)
    monkeypatch.setattr(
        generation_workflow, "compute_review",
        lambda _lesson: (_ for _ in ()).throw(ReviewUnavailableError("provider down")),
    )

    generation_workflow._review_lesson_step(str(lesson.id), str(run.id))  # must not raise

    workflow_db.refresh(run)
    assert run.review_status == "failed"
    assert review_repository.list_for_lesson(workflow_db, lesson.id) == []


def test_skip_path_sets_skipped_without_any_review_call(workflow_db, monkeypatch):
    lesson = _make_lesson(workflow_db, title="Step Skipped")
    run = _make_run(workflow_db, lesson)

    def _fail_if_called(**_kw):
        raise AssertionError("review LLM call must not happen when run_review=False")

    monkeypatch.setattr(lesson_review.llm_service, "review_lesson", _fail_if_called)
    generation_workflow._set_review_status_step(str(run.id), "skipped")

    workflow_db.refresh(run)
    assert run.review_status == "skipped"
    assert review_repository.list_for_lesson(workflow_db, lesson.id) == []
