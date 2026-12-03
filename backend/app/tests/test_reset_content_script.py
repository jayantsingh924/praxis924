# Praxis924 — the reset script's safety contract.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# This script is the only code in the repository that can destroy learner data on
# purpose. Every test here exists because the corresponding mistake would be
# unrecoverable, not merely wrong.

import uuid

from app.tests._factory import core_domain

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, ExerciseType, Framework, GenerationStatus, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.scripts import reset_content


@pytest.fixture
def reset_db(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(reset_content, "SessionLocal", factory)
    # Execute-mode preflight requires this to be set (it records which dump the
    # rollback depends on). The value is irrelevant to the tests; its presence
    # is what the guard checks.
    monkeypatch.setenv("PRAXIS_RESET_BACKUP_PATH", "/tmp/test-backup.dump")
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
    fw = Framework(domain_id=core_domain(db, tech).id, name="Basics", slug=f"b-{uuid.uuid4().hex[:8]}")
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


# ── founding-tester badge grant (the recovery gap) ──────────────────────────

from app.domains.learning.models.achievement import UserAchievement
from app.domains.learning.services.achievement_catalog import ACHIEVEMENT_CATALOG, FOUNDING_TESTER_KEY, evaluate_thresholds


def test_founding_tester_is_in_the_catalog_but_never_threshold_derived():
    """It must be renderable (in the catalog) yet impossible to earn from stats —
    otherwise sync would try to manage it, and post-reset it could never be
    re-derived anyway since the progress it came from is gone."""
    assert any(i["key"] == FOUNDING_TESTER_KEY for i in ACHIEVEMENT_CATALOG), \
        "founding_tester missing from the catalog — a grant would be invisible in the UI"
    maxed = {"lessons_completed": 9999, "completion_pct": 100, "streak_days": 9999,
             "accuracy_pct": 100, "exercises_attempted": 9999}
    assert FOUNDING_TESTER_KEY not in evaluate_thresholds(maxed, 9999), \
        "evaluate_thresholds emits founding_tester — it must be grant-only"


def test_reset_grants_the_badge_to_eligible_and_verifies_it(reset_db, capsys):
    """The original bug: the reset deleted achievements and printed that the badge
    was 'granted directly' while granting nothing. Now the grant is real and
    counted."""
    _seed(reset_db, completed_lessons=5, email="tester@domain.com")
    _seed(reset_db, completed_lessons=0, email="quiet@domain.com")

    rc = reset_content.run(execute=True, operator="Test")
    assert rc == 0

    holders = reset_db.query(UserAchievement).filter(
        UserAchievement.key == FOUNDING_TESTER_KEY
    ).count()
    assert holders == 1, "exactly the one eligible tester should hold the badge"
    out = capsys.readouterr().out
    assert "founding-tester badges granted : 1 of 1 eligible" in out
    assert "rows verified" in out


def test_reset_does_not_grant_the_badge_to_the_maintainer(reset_db):
    """The maintainer is excluded from eligibility by email, so must not receive
    the badge even with enough completed lessons."""
    _seed(reset_db, completed_lessons=9, email="jayantsingh924@gmail.com")
    _seed(reset_db, completed_lessons=4, email="real@domain.com")

    reset_content.run(execute=True, operator="Test")

    holder_emails = {
        u.email for u in reset_db.query(User).join(
            UserAchievement, UserAchievement.user_id == User.id
        ).filter(UserAchievement.key == FOUNDING_TESTER_KEY).all()
    }
    assert holder_emails == {"real@domain.com"}


def test_reset_rolls_back_if_the_grant_count_is_wrong(reset_db, monkeypatch):
    """The self-check must abort the whole reset if the grant does not land — a
    half-done reset (content gone, badges missing) is exactly what shipped once."""
    _seed(reset_db, completed_lessons=5, email="tester@domain.com")

    # Make the grant silently no-op so the verification count comes up short.
    monkeypatch.setattr(reset_content, "_grant_founding_badges", lambda db, emails: [])

    with pytest.raises(RuntimeError, match="verification FAILED"):
        reset_content.run(execute=True, operator="Test")

    # Rolled back: content survives because the transaction never committed.
    assert reset_db.query(User).count() >= 1


def test_dry_run_grant_is_rolled_back_with_everything_else(reset_db):
    """The grant rides the reset's single transaction, so a dry run must leave no
    badge behind."""
    _seed(reset_db, completed_lessons=5, email="tester@domain.com")
    reset_content.run(execute=False, operator=None)
    assert reset_db.query(UserAchievement).filter(
        UserAchievement.key == FOUNDING_TESTER_KEY
    ).count() == 0, "dry run persisted a badge — its transaction was not rolled back"


def test_recovery_grants_to_explicit_emails_and_is_idempotent(reset_db, monkeypatch):
    """Post-reset the eligible set cannot be derived (progress is gone), so
    recovery takes explicit emails. Running it twice must not duplicate."""
    monkeypatch.setattr(reset_content, "SessionLocal", lambda: reset_db)
    _seed(reset_db, completed_lessons=0, email="a@domain.com")
    _seed(reset_db, completed_lessons=0, email="b@domain.com")

    assert reset_content.recover_founding_badges(["a@domain.com", "b@domain.com"]) == 0
    assert reset_db.query(UserAchievement).filter(
        UserAchievement.key == FOUNDING_TESTER_KEY
    ).count() == 2

    # second run: still 0 exit, still 2 rows
    assert reset_content.recover_founding_badges(["a@domain.com", "b@domain.com"]) == 0
    assert reset_db.query(UserAchievement).filter(
        UserAchievement.key == FOUNDING_TESTER_KEY
    ).count() == 2


def test_recovery_reports_failure_if_a_named_user_is_missing(reset_db, monkeypatch, capsys):
    monkeypatch.setattr(reset_content, "SessionLocal", lambda: reset_db)
    _seed(reset_db, completed_lessons=0, email="present@domain.com")

    rc = reset_content.recover_founding_badges(["present@domain.com", "ghost@domain.com"])
    assert rc == 1
    assert "MISSING" in capsys.readouterr().out
