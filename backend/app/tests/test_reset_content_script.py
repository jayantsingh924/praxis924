# Praxis924 — the reset script's safety contract.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# This script is the only code in the repository that can destroy learner data on
# purpose. Every test here exists because the corresponding mistake would be
# unrecoverable, not merely wrong.

import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import get_password_hash
from app.models.content import (
    ContentItem, ContentStatus, Exercise, ExerciseType, Framework,
    GenerationStatus, Technology,
)
from app.models.progress import ExerciseAttempt, LessonProgress
from app.models.user import ExperienceLevel, User, UserRole
from app.scripts import reset_content


@pytest.fixture
def reset_db(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(reset_content, "SessionLocal", factory)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed(db, *, completed_lessons=4, email="learner@domain.com", role=UserRole.user):
    user = User(
        email=email, password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=role, is_active=True,
    )
    db.add(user)
    tech = Technology(name="Python", slug=f"py-{uuid.uuid4().hex[:8]}")
    db.add(tech)
    db.commit()
    fw = Framework(technology_id=tech.id, name="Basics", slug=f"b-{uuid.uuid4().hex[:8]}")
    db.add(fw)
    db.commit()

    for i in range(completed_lessons + 1):
        lesson = ContentItem(
            framework_id=fw.id, title=f"L{i}", slug=f"l{i}-{uuid.uuid4().hex[:8]}",
            status=ContentStatus.published, generation_status=GenerationStatus.generated,
        )
        db.add(lesson)
        db.commit()
        ex = Exercise(
            lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.00",
            question="q?", answer="a", order_index=0,
        )
        db.add(ex)
        db.commit()
        db.add(ExerciseAttempt(user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
                               is_correct=True, answer="a"))
        # the last lesson is deliberately left incomplete
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id,
                              completed=(i < completed_lessons)))
        db.commit()
    return user


# ── the one that matters most ───────────────────────────────────────────────

def test_dry_run_deletes_absolutely_nothing(reset_db, capsys):
    """If this ever fails, the script has destroyed data an operator was only
    inspecting. There is no recovery from that except the backup."""
    _seed(reset_db)
    before = {
        t: reset_db.execute(text(f"SELECT count(*) FROM {t}")).scalar()
        for t in ("users", "content_items", "exercises", "exercise_attempts", "lesson_progress")
    }
    assert before["exercise_attempts"] > 0, "fixture must have data worth losing"

    rc = reset_content.run(execute=False, operator=None)
    assert rc == 0

    after = {t: reset_db.execute(text(f"SELECT count(*) FROM {t}")).scalar() for t in before}
    assert after == before, f"DRY RUN DELETED DATA: {before} -> {after}"


def test_dry_run_reports_the_counts_it_would_delete(reset_db, capsys):
    """The dry run must report real numbers, not estimates — an operator approves
    the reset on the strength of these. They are real because the same DELETEs
    run and are then rolled back."""
    _seed(reset_db)
    reset_content.run(execute=False, operator=None)
    out = capsys.readouterr().out

    assert "Would delete   : YES" in out
    assert "Actually deleted: NO (dry-run)" in out
    assert "rolled back" in out.lower()
    for table in ("exercise_attempts", "lesson_progress", "exercises", "content_items"):
        assert table in out, f"{table} missing from the report"
    assert "PRESERVED" in out and "users" in out


# ── the destructive path is guarded four ways ───────────────────────────────

@pytest.mark.parametrize("argv,reason", [
    (["--execute"], "no confirmation token"),
    (["--execute", "--confirm", "WRONG"], "wrong token"),
    (["--execute", "--confirm", "RESET_PRODUCTION_CONTENT"], "no operator"),
    (["--execute", "--confirm", "RESET_PRODUCTION_CONTENT", "--operator", "x"], "no backup attestation"),
])
def test_execute_refuses_without_every_guard(reset_db, monkeypatch, argv, reason):
    """Each guard is a separate deliberate act. A flag alone, a token typed into
    the wrong shell, or a forgotten attestation must all fail closed."""
    monkeypatch.setattr("sys.argv", ["reset_content", *argv])

    called = False

    def _spy(**kwargs):
        nonlocal called
        called = True
        return 0

    monkeypatch.setattr(reset_content, "run", _spy)
    rc = reset_content.main()
    assert rc == 2, f"should have refused: {reason}"
    assert not called, f"reached the destructive path with {reason}"


def test_default_invocation_is_a_dry_run(reset_db, monkeypatch):
    """No arguments must never delete. The safe mode is the default, not a flag."""
    monkeypatch.setattr("sys.argv", ["reset_content"])
    seen = {}
    monkeypatch.setattr(reset_content, "run", lambda **kw: seen.update(kw) or 0)
    reset_content.main()
    assert seen["execute"] is False


# ── the founding-tester snapshot ────────────────────────────────────────────

def test_maintainer_is_excluded_by_email_not_role(reset_db):
    """The trap this guards: jayantsingh924@gmail.com has role `user`, not
    `admin`. A role-based filter grants the maintainer a community badge and
    looks entirely correct while doing it."""
    _seed(reset_db, completed_lessons=4, email="jayantsingh924@gmail.com", role=UserRole.user)
    _seed(reset_db, completed_lessons=5, email="realtester@domain.com", role=UserRole.user)

    eligible, excluded = reset_content.snapshot_founding_testers(reset_db)

    assert [r["email"] for r in eligible] == ["realtester@domain.com"]
    assert [r["email"] for r in excluded] == ["jayantsingh924@gmail.com"]
    assert excluded[0]["role"] == "user", (
        "this account's role is 'user' — which is precisely why excluding by role fails"
    )


def test_snapshot_uses_strictly_more_than_the_threshold(reset_db):
    """Exactly 2 completed lessons is not eligible; the spec says more than 2.
    An off-by-one here quietly changes who is recognised."""
    _seed(reset_db, completed_lessons=2, email="two@domain.com")
    _seed(reset_db, completed_lessons=3, email="three@domain.com")

    eligible, _ = reset_content.snapshot_founding_testers(reset_db)
    assert [r["email"] for r in eligible] == ["three@domain.com"]


def test_snapshot_is_taken_before_any_deletion(reset_db, capsys):
    """Ordering is the whole point: after the reset there is no lesson_progress
    left to derive eligibility from, so a snapshot taken afterwards returns
    nobody and the badge silently goes to no one."""
    _seed(reset_db, completed_lessons=4, email="tester@domain.com")
    reset_content.run(execute=False, operator=None)
    out = capsys.readouterr().out

    snapshot_at = out.index("FOUNDING TESTER SNAPSHOT")
    deletion_at = out.index("LEARNER-OWNED DATA")
    assert snapshot_at < deletion_at, "the snapshot must be taken before deletion runs"
    assert "tester@domain.com" in out


# ── preflight refusals ──────────────────────────────────────────────────────

def test_seed_pool_dir_blocks_the_run(reset_db, monkeypatch, tmp_path, capsys):
    """SEED_POOL_DIR re-imports a content pool on every startup, so a reset would
    be silently undone by the next backend restart — the operator would see a
    successful reset and a repopulated database."""
    monkeypatch.setattr(reset_content.settings, "SEED_POOL_DIR", str(tmp_path), raising=False)
    rc = reset_content.run(execute=False, operator=None)
    assert rc == 2
    assert "SEED_POOL_DIR" in capsys.readouterr().out


def test_deletion_order_is_leaf_to_root():
    """Explicit ordering, not cascade. Reported counts must be the counts actually
    deleted, and the cascade is no longer uniform anyway — Stage 1/3 made
    exercise_attempts SET NULL on exercise_id while it still CASCADEs on
    lesson_id, so the same table is reached by two rules with opposite effects."""
    order = reset_content.LEARNER_OWNED + reset_content.CURRICULUM

    def before(a, b):
        return order.index(a) < order.index(b)

    assert before("exercise_attempts", "exercises")
    assert before("exercise_revisions", "exercises")
    assert before("exercises", "content_items")
    assert before("lesson_sections", "content_items")
    assert before("content_items", "frameworks")
    assert before("frameworks", "technologies")
    # learner-owned data is reported and removed first, ahead of curriculum
    assert all(order.index(t) < order.index("exercise_revisions")
               for t in reset_content.LEARNER_OWNED)


def test_users_and_sessions_are_never_in_a_deletion_list():
    """Accounts survive. Nobody re-registers because of this script."""
    deletable = set(reset_content.LEARNER_OWNED + reset_content.CURRICULUM)
    for protected in ("users", "user_sessions", "taxonomy_entries"):
        assert protected not in deletable, f"{protected} must never be deleted by the reset"
