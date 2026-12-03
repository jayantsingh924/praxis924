# Praxis924 — the attempts read path (Step 2, contract D5).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The platform never had a way to read back what a learner answered — quizzes
visibly reset on every revisit (journey audit C1). These pin the endpoint's two
correctness rules: orphaned attempts (ADR 0010) never break the read, and an
attempt against a REGENERATED question is marked stale so its answer is never
painted onto content the learner never saw."""
import uuid

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.curriculum.services.exercise_revisions import get_or_create_revision


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _user(db) -> User:
    u = User(email=f"a-{_sfx()}@praxis-dev.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _lesson(db, n=2):
    tech = Technology(name=f"T-{_sfx()}", slug=f"t-{_sfx()}")
    db.add(tech); db.commit()
    d = Domain(technology_id=tech.id, name="Core", slug=f"core-{_sfx()}", kind="core")
    db.add(d); db.commit()
    fw = Framework(domain_id=d.id, name="B", slug=f"b-{_sfx()}")
    db.add(fw); db.commit()
    lesson = ContentItem(framework_id=fw.id, title=f"L-{_sfx()}", slug=f"l-{_sfx()}", status=ContentStatus.published)
    db.add(lesson); db.commit(); db.refresh(lesson)
    exs = []
    for i in range(n):
        # No `options`: it's JSONB and the read path doesn't touch it (the SQLite
        # test engine can't bind a list to that column).
        ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question=f"Q{i}?",
                      answer="a", order_index=i)
        db.add(ex); exs.append(ex)
    db.commit()
    for e in exs:
        db.refresh(e)
    return lesson, exs


def _attempt(db, user, lesson, ex, *, correct, answer, revision_id=None):
    a = ExerciseAttempt(user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
                        is_correct=correct, answer=answer, exercise_revision_id=revision_id)
    db.add(a); db.commit(); db.refresh(a)
    return a


def _get(client, db, user, lesson):
    from app.api.deps import get_current_user
    from app.main import app
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        r = client.get(f"/api/v1/progress/lessons/{lesson.id}/attempts")
        assert r.status_code == 200, r.text
        return r.json()["attempts"]
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_latest_answer_is_returned_with_attempt_count(client, db_session):
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    rev = get_or_create_revision(db_session, exs[0]); db_session.commit()
    _attempt(db_session, user, lesson, exs[0], correct=False, answer="b", revision_id=rev.id)
    _attempt(db_session, user, lesson, exs[0], correct=True, answer="a", revision_id=rev.id)

    rows = {r["exercise_id"]: r for r in _get(client, db_session, user, lesson)}
    row = rows[str(exs[0].id)]
    assert row["answer"] == "a"        # LATEST wins, not the first
    assert row["is_correct"] is True
    assert row["attempts"] == 2        # history is counted, not collapsed
    assert row["stale"] is False
    assert str(exs[1].id) not in rows  # unanswered questions are simply absent


def test_attempt_against_a_regenerated_question_is_stale(db_session, client):
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    rev = get_or_create_revision(db_session, exs[0]); db_session.commit()
    _attempt(db_session, user, lesson, exs[0], correct=True, answer="a", revision_id=rev.id)

    # Regeneration rewrites the question -> a new revision -> the old answer
    # belongs to content the learner can no longer see.
    exs[0].question = "A completely different question?"
    db_session.commit()

    row = {r["exercise_id"]: r for r in _get(client, db_session, user, lesson)}[str(exs[0].id)]
    assert row["stale"] is True


def test_pre_snapshot_attempt_is_stale_not_an_error(db_session, client):
    # Attempts recorded before revisions existed carry no snapshot. NULL is a real,
    # expected state — it must read as "can't restore", never as a crash.
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    _attempt(db_session, user, lesson, exs[0], correct=True, answer="a", revision_id=None)
    row = {r["exercise_id"]: r for r in _get(client, db_session, user, lesson)}[str(exs[0].id)]
    assert row["stale"] is True


def test_orphaned_attempts_never_break_the_read(db_session, client):
    # ADR 0010: exercise_id is nullable + SET NULL, so regeneration leaves orphans.
    # They are history, not current answers — the read must tolerate them.
    user, (lesson, exs) = _user(db_session), _lesson(db_session)
    orphan = ExerciseAttempt(user_id=user.id, exercise_id=None, lesson_id=lesson.id,
                             is_correct=True, answer="ghost")
    db_session.add(orphan); db_session.commit()
    rev = get_or_create_revision(db_session, exs[0]); db_session.commit()
    _attempt(db_session, user, lesson, exs[0], correct=True, answer="a", revision_id=rev.id)

    rows = _get(client, db_session, user, lesson)
    assert len(rows) == 1
    assert rows[0]["answer"] == "a"


def test_a_learner_never_sees_another_learners_attempts(db_session, client):
    mine, other = _user(db_session), _user(db_session)
    lesson, exs = _lesson(db_session)
    rev = get_or_create_revision(db_session, exs[0]); db_session.commit()
    _attempt(db_session, other, lesson, exs[0], correct=True, answer="theirs", revision_id=rev.id)
    assert _get(client, db_session, mine, lesson) == []
