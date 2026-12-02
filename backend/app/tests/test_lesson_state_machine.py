# Praxis924 — Completion State Machine tests (contract 2026-07-31, RATIFIED).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The ladder is a contract: unread → reading → quiz_done → reviewed → practiced
→ mastered, strictly sequential, derived only from persisted facts. These tests
walk a learner up the ladder fact by fact and pin the owner rulings:
OQ-1 (review = wrong-answer review, auto-satisfied at zero wrong), OQ-3
(mastered never requires a challenge; challenge_proven is a separate marker),
and the untagged-lesson cap (no evidence → no mastery claim)."""
import uuid
from datetime import datetime, timedelta, timezone

from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import User
from app.domains.curriculum.services import lesson_state_service as lsm


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _user(db) -> User:
    from app.domains.identity.models.user import ExperienceLevel
    u = User(email=f"l-{_sfx()}@t.dev", password_hash="x", full_name="Learner",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _lesson(db, n_mcq=2):
    tech = Technology(name=f"Py-{_sfx()}", slug=f"py-{_sfx()}")
    db.add(tech); db.commit()
    d = Domain(technology_id=tech.id, name="Core", slug=f"core-{_sfx()}", kind="core")
    db.add(d); db.commit()
    fw = Framework(domain_id=d.id, name="Basics", slug=f"basics-{_sfx()}")
    db.add(fw); db.commit()
    lesson = ContentItem(framework_id=fw.id, title=f"L-{_sfx()}", slug=f"l-{_sfx()}", status=ContentStatus.published)
    db.add(lesson); db.commit(); db.refresh(lesson)
    exs = []
    for i in range(n_mcq):
        ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question=f"Q{i}?", order_index=i)
        db.add(ex); exs.append(ex)
    db.commit()
    for ex in exs:
        db.refresh(ex)
    return lesson, exs


def _attempt(db, user, lesson, ex, correct=True, at=None):
    a = ExerciseAttempt(
        user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=correct,
        created_at=at or datetime.now(timezone.utc),
    )
    db.add(a); db.commit()
    return a


# ---------------------------------------------------------------- the ladder

def test_unread_then_open_makes_reading(db_session):
    user, (lesson, _) = _user(db_session), _lesson(db_session)
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.UNREAD
    lsm.record_open(db_session, user.id, lesson.id)
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.READING


def test_all_gradeable_attempted_is_quiz_done(db_session):
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    lsm.record_open(db_session, user.id, lesson.id)
    _attempt(db_session, user, lesson, exs[0], correct=False)
    # One of two attempted: still reading.
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.READING
    _attempt(db_session, user, lesson, exs[1], correct=True)
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.QUIZ_DONE


def test_wrong_answers_hold_at_quiz_done_until_review_act(db_session):
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    lsm.record_open(db_session, user.id, lesson.id)
    _attempt(db_session, user, lesson, exs[0], correct=False)
    _attempt(db_session, user, lesson, exs[1], correct=True)
    s = lsm.derive(db_session, user.id, lesson.id)
    assert s.state == lsm.QUIZ_DONE
    assert s.facts["wrong_answers"] == 1
    lsm.record_quiz_reviewed(db_session, user.id, lesson.id)
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.REVIEWED


def test_zero_wrong_answers_auto_satisfies_review(db_session):
    # OQ-1: nothing to review must never block the ladder.
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    lsm.record_open(db_session, user.id, lesson.id)
    for ex in exs:
        _attempt(db_session, user, lesson, ex, correct=True)
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.REVIEWED


def test_reinforcement_after_review_is_practiced(db_session):
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    lsm.record_open(db_session, user.id, lesson.id)
    _attempt(db_session, user, lesson, exs[0], correct=False)
    _attempt(db_session, user, lesson, exs[1], correct=True)
    lsm.record_quiz_reviewed(db_session, user.id, lesson.id)
    # A re-attempt AFTER the review act is reinforcement.
    _attempt(db_session, user, lesson, exs[0], correct=True,
             at=datetime.now(timezone.utc) + timedelta(seconds=5))
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.PRACTICED


def test_untagged_lesson_caps_at_practiced(db_session):
    # C8: no skill evidence → no mastery claim, however good the quiz run was.
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    lsm.record_open(db_session, user.id, lesson.id)
    for ex in exs:
        _attempt(db_session, user, lesson, ex, correct=True)
    _attempt(db_session, user, lesson, exs[0], correct=True,
             at=datetime.now(timezone.utc) + timedelta(seconds=5))
    s = lsm.derive(db_session, user.id, lesson.id)
    assert s.state == lsm.PRACTICED
    assert s.confidence == ""


def test_mastered_needs_no_challenge_and_carries_confidence(db_session, monkeypatch):
    # OQ-3: quiz-only (provisional) strong evidence reaches mastered.
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    from app.domains.learning.models.skill import ContentItemSkill, SkillNode
    skill = SkillNode(name=f"S-{_sfx()}", slug=f"s-{_sfx()}")
    db_session.add(skill); db_session.commit()
    db_session.add(ContentItemSkill(content_item_id=lesson.id, skill_id=skill.id)); db_session.commit()

    lsm.record_open(db_session, user.id, lesson.id)
    for ex in exs:
        _attempt(db_session, user, lesson, ex, correct=True)
    _attempt(db_session, user, lesson, exs[0], correct=True,
             at=datetime.now(timezone.utc) + timedelta(seconds=5))

    class _View:
        exists, state, provisional = True, "strong", True
    monkeypatch.setattr(
        lsm.mastery_repository, "get_state_views",
        lambda db, uid, sids, now: {sid: _View() for sid in sids},
    )
    s = lsm.derive(db_session, user.id, lesson.id)
    assert s.state == lsm.MASTERED
    assert s.confidence == "provisional"     # quiz-only evidence, honestly labelled
    assert s.challenge_proven is False       # separate marker, untouched

    class _Confirmed(_View):
        provisional = False
    monkeypatch.setattr(
        lsm.mastery_repository, "get_state_views",
        lambda db, uid, sids, now: {sid: _Confirmed() for sid in sids},
    )
    assert lsm.derive(db_session, user.id, lesson.id).confidence == "high"


def test_challenge_pass_sets_proven_marker_not_state(db_session):
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    ch = LessonChallenge(lesson_id=lesson.id, title="C", description="d")
    db_session.add(ch); db_session.commit()
    db_session.add(ChallengeAttempt(user_id=user.id, challenge_id=ch.id, lesson_id=lesson.id, code="x", passed=True))
    db_session.commit()
    s = lsm.derive(db_session, user.id, lesson.id)
    # Proven is independent of ladder position (here: unread — no acts yet).
    assert s.challenge_proven is True
    assert s.state == lsm.UNREAD


def test_empty_quiz_lesson_advances_only_via_finish_reading_act(db_session):
    # Audit H7: a no-quiz lesson must neither auto-complete nor dead-end.
    user, (lesson, _) = _user(db_session), _lesson(db_session, n_mcq=0)
    lsm.record_open(db_session, user.id, lesson.id)
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.READING
    lsm.record_reading_finished(db_session, user.id, lesson.id)
    # No gradeables + explicit finish → quiz gate satisfied → zero wrong → reviewed.
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.REVIEWED


def test_reading_finished_is_never_inferred_from_completion(db_session):
    # Walkthrough D (2026-07-31): the D7 aggregate bridge writes `completed`
    # once the quiz gate is earned. Feeding that back in claimed the learner
    # "finished reading" a lesson they never said they read — reading is TOLD,
    # never inferred (C5/D4). The legacy column may satisfy the QUIZ gate only.
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    lsm.record_open(db_session, user.id, lesson.id)
    for ex in exs:
        _attempt(db_session, user, lesson, ex, correct=True)
    lsm.sync_legacy_completed(db_session, user.id, lesson.id)   # the bridge fires
    s = lsm.derive(db_session, user.id, lesson.id)
    assert s.facts["reading_finished"] is False   # never claimed
    assert s.state == lsm.REVIEWED                # ladder still advances honestly


def test_legacy_completed_row_derives_without_acts(db_session):
    # D7: existing learners' completed rows keep working — completion implies
    # the reading acts happened even though the columns are NULL.
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    from app.domains.learning.models.progress import LessonProgress
    db_session.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=True))
    for ex in exs:
        _attempt(db_session, user, lesson, ex, correct=True)
    db_session.commit()
    assert lsm.derive(db_session, user.id, lesson.id).state == lsm.REVIEWED
