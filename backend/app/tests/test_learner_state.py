# Praxis924 — Learning State Model regression suite (ADR 0021, LSM v1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Proves the state components and FREEZES the composite contract (additive-only).

from datetime import datetime, timezone

from app.models.content import (
    ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology,
)
from app.models.progress import ExerciseAttempt, LessonProgress
from app.models.activity import LessonTimeSpent
from app.models.user import User, UserRole, ExperienceLevel
from app.services import journey_authority, learner_state

NOW = datetime.now(timezone.utc)


def _seed(db, n_paths=2, lessons_per_path=2):
    tech = Technology(name="Py", slug="py-lsm")
    db.add(tech); db.flush()
    branch = Domain(technology_id=tech.id, name="Web", slug="web", kind="specialization")
    db.add(branch); db.flush()
    leaf = Domain(technology_id=tech.id, parent_domain_id=branch.id, name="Fast", slug="fast",
                  kind="framework")
    db.add(leaf); db.flush()
    paths, lessons = [], []
    for pi in range(n_paths):
        fw = Framework(domain_id=leaf.id, name=f"P{pi+1}", slug=f"p{pi+1}-lsm", order_index=pi)
        db.add(fw); db.flush()
        paths.append(fw)
        for li in range(lessons_per_path):
            item = ContentItem(framework_id=fw.id, title=f"L{pi+1}.{li+1}", slug=f"l{pi+1}-{li+1}",
                               topic="t", level=LessonLevel.basic, order_index=li,
                               content_format="text", raw_content="path: x",
                               status=ContentStatus.published,
                               generation_status=GenerationStatus.generated)
            db.add(item); db.flush()
            lessons.append(item)
    user = User(email="lsm@t.dev", password_hash="x", full_name="L",
                role=UserRole.user, experience_level=ExperienceLevel.fresher,
                learning_track="py-lsm", target_role="Backend Developer")
    db.add(user); db.commit()
    return tech, leaf, paths, lessons, user


def _complete(db, user, lesson):
    db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=True, completed_at=NOW))
    db.commit()


def test_resume_track_start_for_new_learner(db_session):
    *_, user = _seed(db_session)
    r = learner_state.resume(db_session, user.id)
    assert r["resume_reason"] == "track_start" and r["current_lesson"] is None


def test_resume_continue_lesson_when_opened_incomplete(db_session):
    _, _, _, lessons, user = _seed(db_session)
    db_session.add(LessonTimeSpent(user_id=user.id, lesson_id=lessons[0].id,
                                   total_seconds=60, last_heartbeat_at=NOW))
    db_session.commit()
    r = learner_state.resume(db_session, user.id)
    assert r["resume_reason"] == "continue_lesson"
    assert r["current_lesson"]["lesson"]["slug"] == "l1-1"
    assert r["last_opened"] is not None and r["last_activity"] is not None


def test_resume_next_in_path_then_next_path(db_session):
    _, _, _, lessons, user = _seed(db_session)
    _complete(db_session, user, lessons[0])              # P1 L1 done -> next in path
    r = learner_state.resume(db_session, user.id)
    assert r["resume_reason"] == "next_in_path" and r["current_lesson"]["lesson"]["slug"] == "l1-2"
    _complete(db_session, user, lessons[1])              # P1 done -> next path
    r = learner_state.resume(db_session, user.id)
    assert r["resume_reason"] == "next_path" and r["current_lesson"]["path"]["slug"] == "p2-lsm"


def test_progress_is_always_scoped_and_track_primary(db_session):
    _, _, _, lessons, user = _seed(db_session)
    _complete(db_session, user, lessons[0])
    scopes = learner_state.progress_scopes(db_session, user.id, lessons[0])
    kinds = [s["scope"] for s in scopes]
    assert kinds == ["path", "framework", "technology", "platform"]   # platform LAST, never primary
    path_scope = scopes[0]
    assert path_scope["completed"] == 1 and path_scope["total"] == 2 and path_scope["pct"] == 50


def test_xp_is_server_computed(db_session):
    _, _, _, lessons, user = _seed(db_session)
    _complete(db_session, user, lessons[0])
    db_session.add(ExerciseAttempt(user_id=user.id, lesson_id=lessons[0].id, is_correct=True))
    db_session.commit()
    x = learner_state.xp(db_session, user.id)
    assert x["xp"] == 125 and x["level"] == 1 and x["formula_version"] == 1


def test_unlocks_sequential_by_path_completion(db_session):
    _, _, paths, lessons, user = _seed(db_session)
    u = learner_state.unlocks(db_session, user.id, lessons[0])
    assert u[0]["unlocked"] is True and u[1]["unlocked"] is False    # P2 locked
    _complete(db_session, user, lessons[0]); _complete(db_session, user, lessons[1])
    u = learner_state.unlocks(db_session, user.id, lessons[0])
    assert u[0]["completed"] is True and u[1]["unlocked"] is True    # completed_path -> unlock next


def test_unlocks_prune_empty_paths(db_session):
    """A path with zero published lessons is not a real destination — it must never appear as an
    unlocked next step (same published-pruning invariant as the projection)."""
    _, leaf, paths, lessons, user = _seed(db_session)
    empty = Framework(domain_id=leaf.id, name="Empty", slug="empty-path-lsm", order_index=99)
    db_session.add(empty); db_session.commit()
    slugs = [u["path"] for u in learner_state.unlocks(db_session, user.id, lessons[0])]
    assert "empty-path-lsm" not in slugs


def test_caught_up_learner_stays_track_scoped(db_session):
    """The defect the walkthrough caught: a learner who finished everything has no navigation
    Position, but their progress must STILL be track-scoped — never a demotivating platform-global
    % as the primary (ADR 0021: platform is never primary)."""
    _, _, paths, lessons, user = _seed(db_session)
    for l in lessons:
        _complete(db_session, user, l)
    s = learner_state.state(db_session, user)
    assert s["resume"]["resume_reason"] == "all_caught_up"
    assert s["resume"]["current_lesson"] is None            # nowhere to continue — correct
    assert s["track"]["position"] is None                   # navigation Position empty, as it should be
    assert s["progress"][0]["scope"] == "path"              # but SCOPE survives: primary is NOT platform
    assert s["progress"][0]["pct"] == 100
    assert s["progress"][-1]["scope"] == "platform"         # platform present, but last
    assert all(u["completed"] for u in s["unlocks"])        # every path done


def test_recommendations_flow_only_from_state(db_session):
    _, _, _, lessons, user = _seed(db_session)
    db_session.add(LessonTimeSpent(user_id=user.id, lesson_id=lessons[0].id,
                                   total_seconds=30, last_heartbeat_at=NOW))
    db_session.commit()
    r = learner_state.resume(db_session, user.id)
    cards = learner_state.recommendations(db_session, user.id, r)
    assert cards and cards[0]["kind"] == "continue" and cards[0]["reason"] == "continue_lesson"


def test_state_contract_is_frozen(db_session):
    """Composite contract (ADR 0021): additive-only. Renaming/removing a key fails on purpose."""
    _, _, _, lessons, user = _seed(db_session)
    _complete(db_session, user, lessons[0])
    s = learner_state.state(db_session, user)
    assert set(s) == {"version", "track", "resume", "progress", "xp", "streak",
                      "accuracy_pct", "unlocks", "recommendations", "generated_at"}
    # `next_action` added 2026-08-02 (Journey Authority, D7) — an ADDITIVE change, which
    # is what this contract permits. `resume_reason` stays for compatibility but is
    # LEGACY (A1): `next_action.reason_code` is the single reason vocabulary, and no new
    # surface may read the old key.
    assert set(s["resume"]) == {"last_opened", "last_completed", "current_lesson",
                                "last_activity", "resume_reason", "next_action"}
    assert s["resume"]["resume_reason"] in learner_state.RESUME_REASONS
    assert set(s["resume"]["next_action"]) == {"act", "lesson_id", "reason_code", "certainty"}
    assert s["resume"]["next_action"]["act"] in journey_authority.ACTS
    assert s["resume"]["next_action"]["reason_code"] in journey_authority.REASON_CODES
    assert s["resume"]["next_action"]["certainty"] in journey_authority.CERTAINTIES
    assert {sc["scope"] for sc in s["progress"]} >= {"path", "platform"}
    assert set(s["xp"]) == {"xp", "level", "title", "next_level_at", "in_level", "level_pct", "formula_version"}
    assert s["version"] == 1
