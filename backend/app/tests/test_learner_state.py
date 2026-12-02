# Praxis924 — Learning State Model regression suite (ADR 0021, LSM v1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Proves the state components and FREEZES the composite contract (additive-only).

from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.community.models.activity import LessonTimeSpent
from app.domains.identity.models.user import User, UserRole, ExperienceLevel
from app.domains.learning.services import journey_authority, learner_state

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
    """AMENDED by Journey Authority 2.0.1 (2026-08-02).

    This test used to assert `current_lesson is None` for this learner — and `_seed` gives
    them `learning_track="py-lsm"`. It was pinning the assumption runtime later disproved:
    that activity alone determines position. It passed for the whole freeze because the
    fixture and the code shared the same blind spot.

    The reason stays `track_start` (it IS the start of their track); what changed is that
    the product now knows WHERE that start is. The no-track case moved to its own test
    below, because that is the case this one was really meant to cover.
    """
    _, _, _, lessons, user = _seed(db_session)
    r = learner_state.resume(db_session, user.id)
    assert r["resume_reason"] == "track_start"
    assert r["current_lesson"]["lesson"]["id"] == str(lessons[0].id)


def test_resume_has_no_position_when_the_learner_has_no_track(db_session):
    """The floor 2.0.1 did NOT move: told nothing, we recommend nothing and invite instead."""
    *_, user = _seed(db_session)
    user.learning_track = None
    db_session.commit()
    r = learner_state.resume(db_session, user.id)
    assert r["resume_reason"] == "track_start" and r["current_lesson"] is None
    assert r["next_action"]["act"] == journey_authority.START_TRACK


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


def test_legacy_completions_are_never_walked_back_into_practice(db_session):
    """OWNER RULING 2026-08-02, pinned. A learner who finished lessons under the OLD
    rules — a `completed` bit with no acts behind it — must keep reading as caught up.

    The practice rung did not exist when they finished, so surfacing it now would
    retroactively reinterpret a non-event, which both locked principles forbid. This is
    the LEGACY BRIDGE's contract: when it is removed (after historical evidence is
    backfilled), this test is the thing that must be consciously changed rather than
    quietly broken.
    """
    _, _, _, lessons, user = _seed(db_session)
    for l in lessons:
        _complete(db_session, user, l)          # legacy completion: no acts, no attempts
    db_session.commit()

    r = learner_state.resume(db_session, user.id)
    assert r["next_action"]["act"] == journey_authority.ALL_CAUGHT_UP, (
        "a legacy completion must not be walked back into practice; "
        f"got {r['next_action']['act']!r}"
    )
    assert r["current_lesson"] is None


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
    # Deliberate pin update (Journey Authority, 2026-08-20): "current_journey" is ADDITIVE —
    # it names WHICH journey `journey` is ("goal" | "legacy" | "none") and the goal it serves.
    # A surface must not infer "set a goal" from an empty `journey` list, because an empty
    # list is also what a brand-new track looks like.
    # Deliberate pin update (ADR 0031 Am.1): "journey" is an ADDITIVE key — the whole
    # track's paths for the Journey page. Equality is the point: every addition must be
    # a conscious act, never silent contract drift.
    assert set(s) == {"version", "track", "resume", "progress", "xp", "streak",
                      "accuracy_pct", "unlocks", "journey", "current_journey",
                      "recommendations", "generated_at"}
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


# ── Journey Authority regressions (2026-08-02) ─────────────────────────────────
# Both of these shipped green past 20 unit tests and were caught by the browser
# acceptance run. They are pinned HERE, at the integration level, because neither is
# reachable from a pure unit test: the first needs the real ancestry payload, and the
# second is a DISAGREEMENT between two subsystems, which by definition needs both.

def test_global_act_reads_the_ladder_not_just_resume(db_session):
    """REGRESSION — Bug 1. The lesson id lives at `current_lesson.lesson.id`; the
    original extractor guessed a flat key and returned None for every real payload, so
    the global act silently fell through to Resume and the dashboard could never name a
    rung. The hand-written fixtures shared the same wrong shape, so they agreed with the
    bug.

    The learner here has OPENED the lesson but not finished reading it, which is the
    discriminator: the ladder says `finish_reading`, while Resume's coarser fallback can
    only reach `read_lesson`. Two earlier versions of this test did not bite — one
    accepted either answer, and one used `record_reading_finished`, which earns the quiz
    gate on an exercise-free seed lesson and moves Resume on entirely. A regression test
    that does not regress is theatre, so this one was verified by reintroducing the bug
    and watching it fail.
    """
    from app.domains.curriculum.services import lesson_state_service

    _, _, _, lessons, user = _seed(db_session)
    lesson = lessons[0]
    db_session.add(LessonTimeSpent(user_id=user.id, lesson_id=lesson.id,
                                   total_seconds=30, last_heartbeat_at=NOW))
    db_session.commit()
    lesson_state_service.record_open(db_session, user.id, lesson.id)

    r = learner_state.resume(db_session, user.id)
    assert r["current_lesson"] is not None
    # The shape itself — a flatter payload would silently disable the composition again.
    assert r["current_lesson"]["lesson"]["id"] == str(lesson.id)
    # THE discriminator: only a ladder read can produce this.
    assert r["next_action"]["act"] == journey_authority.FINISH_READING, (
        "the global act must come from the ladder; "
        f"got {r['next_action']['act']!r}, which is Resume's fallback answer"
    )


def test_never_says_all_caught_up_while_a_rung_is_still_owed(db_session):
    """REGRESSION — Bug 2, and the audit's own bug in a new place.

    Resume marks a lesson done from the LEGACY `completed` bit, which is set the moment
    the QUIZ gate is earned — while the ladder may still owe practice. The learner then
    fell out of `current_lesson` and was told "all caught up" with work pending. Two
    models of "where the learner is", disagreeing; that is what this whole arc removed.
    """
    _, _, _, lessons, user = _seed(db_session)
    lesson = lessons[0]
    # Legacy-complete every lesson, so Resume genuinely has nothing left to offer...
    for l in lessons:
        _complete(db_session, user, l)
    db_session.add(LessonTimeSpent(user_id=user.id, lesson_id=lesson.id,
                                   total_seconds=30, last_heartbeat_at=NOW))
    db_session.commit()

    r = learner_state.resume(db_session, user.id)
    act = r["next_action"]["act"]
    # ...but the ladder still owes something on the lesson they last touched, so the
    # journey must NOT declare completion. Whatever the rung is, it is not "nothing due".
    assert act != journey_authority.ALL_CAUGHT_UP, (
        "Resume moved past a lesson the ladder has not finished — "
        f"got {act!r} with reason {r['next_action']['reason_code']!r}"
    )


def test_api_ladder_without_heartbeat_keeps_continue_practice(db_session):
    """Dashboard IA Runtime F4 / contract D1 (OQ-1 = Resume composer).

    THE regression the owner named before L2 freeze:

        open → finish-reading → leave (NO heartbeat) → reopen → continue_practice

    Runtime fixture used API-only progress (no LessonTimeSpent). Global Resume used
    to say `all_caught_up` while scoped Authority said `continue_practice`. Composer
    must restore JA D2; Dashboard only renders what Resume says.
    """
    from app.domains.curriculum.models.content import Exercise, ExerciseType
    from app.domains.curriculum.services import lesson_state_service as lsm

    _, _, _, lessons, user = _seed(db_session, n_paths=1, lessons_per_path=1)
    lesson = lessons[0]
    exs = []
    for i in range(2):
        ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
                      question=f"Q{i}?", order_index=i)
        db_session.add(ex); exs.append(ex)
    db_session.commit()
    for ex in exs:
        db_session.refresh(ex)

    # ── open + finish reading (no LessonTimeSpent / heartbeat) ───────────────
    lsm.record_open(db_session, user.id, lesson.id)
    lsm.record_reading_finished(db_session, user.id, lesson.id)
    assert db_session.query(LessonTimeSpent).filter(
        LessonTimeSpent.user_id == user.id).count() == 0, "fixture must not plant a heartbeat"

    # ── leave the browser: wrong quiz + review, still no heartbeat ───────────
    for ex in exs:
        db_session.add(ExerciseAttempt(
            user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
            is_correct=False, created_at=NOW,
        ))
    db_session.commit()
    lsm.sync_legacy_completed(db_session, user.id, lesson.id)
    lsm.record_quiz_reviewed(db_session, user.id, lesson.id)

    scoped = lsm.derive(db_session, user.id, lesson.id)
    assert scoped.state == lsm.REVIEWED
    assert journey_authority.for_lesson(scoped).act == journey_authority.CONTINUE_PRACTICE

    # ── reopen dashboard: Resume is what the Dashboard consumes ─────────────
    r = learner_state.resume(db_session, user.id)
    assert r["next_action"]["act"] == journey_authority.CONTINUE_PRACTICE, (
        "no-heartbeat reopen must still resume mid-ladder practice — "
        f"got {r['next_action']['act']!r}"
    )
    assert r["next_action"]["lesson_id"] == str(lesson.id)
    # Payload consistency: the act names a lesson the object admits.
    assert r["current_lesson"] is not None
    assert r["current_lesson"]["lesson"]["id"] == str(lesson.id)


def test_current_lesson_never_contradicts_the_act(db_session):
    """REGRESSION — the same class, one level up. The act named a lesson while
    `current_lesson` was None on the SAME payload, so every surface that renders from
    `current_lesson` (the dashboard's Continue card) showed nothing while the journey had
    a clear next step. One object may not hold two answers to "where"."""
    _, _, _, lessons, user = _seed(db_session)
    for l in lessons:
        _complete(db_session, user, l)          # legacy-complete everything...
    db_session.add(LessonTimeSpent(user_id=user.id, lesson_id=lessons[0].id,
                                   total_seconds=30, last_heartbeat_at=NOW))
    db_session.commit()

    r = learner_state.resume(db_session, user.id)
    act = r["next_action"]
    if act["lesson_id"]:
        assert r["current_lesson"] is not None, "the act names a lesson the payload denies"
        assert r["current_lesson"]["lesson"]["id"] == act["lesson_id"]


def test_act_and_current_lesson_never_disagree_after_a_quiz_with_wrong_answers(db_session):
    """Pre-Sprint-2 gate finding #2 (2026-08-04), pinned.

    The quiz gate flips legacy `completed`, so `_resume_core` advanced `current_lesson`
    to the NEXT lesson while the ladder still owed `review_answers` on the one just
    quizzed — and the dashboard rendered lesson 2's name and a "Not started" badge over
    a "Review your answers" CTA that belonged to lesson 1. The act is the authority on
    WHERE, and `resume()` now applies that rule when the two DISAGREE, not only when
    `current_lesson` is empty."""
    from app.domains.curriculum.models.content import Exercise, ExerciseType
    from app.domains.learning.repositories.progress_repository import progress_repository
    from app.domains.curriculum.services import lesson_state_service

    _, _, _, lessons, user = _seed(db_session)
    l1 = lessons[0]
    exs = []
    for i in range(3):
        ex = Exercise(lesson_id=l1.id, exercise_type=ExerciseType.mcq, question=f"q{i}",
                      options='["a","b"]', answer="a", order_index=i)
        db_session.add(ex); db_session.flush()
        exs.append(ex)

    # The real ladder, in order: open -> finish reading -> answer everything (one right,
    # two wrong) -> the same legacy-completed sync the attempt endpoint runs.
    lesson_state_service.record_open(db_session, user.id, l1.id)
    lesson_state_service.record_reading_finished(db_session, user.id, l1.id)
    for i, ex in enumerate(exs):
        progress_repository.record_attempt(db_session, user_id=user.id, exercise_id=ex.id,
                                           lesson_id=l1.id, is_correct=(i == 0), answer="x")
    lesson_state_service.sync_legacy_completed(db_session, user.id, l1.id)

    r = learner_state.resume(db_session, user.id)
    assert r["next_action"]["act"] == journey_authority.REVIEW_ANSWERS
    assert r["next_action"]["lesson_id"] == str(l1.id), (
        "the review debt belongs to the lesson that was quizzed"
    )
    assert r["current_lesson"]["lesson"]["id"] == str(l1.id), (
        "current_lesson must follow the act — naming lesson 2 under a 'Review your "
        "answers' CTA is the exact cross-surface contradiction the gate caught"
    )


def test_modern_completion_path_schedules_review_and_records_the_event(db_session):
    """Day-transition gate finding (2026-08-05), pinned.

    The Completion State Machine removed the frontend's legacy setComplete call
    (2026-07-31), and `sync_legacy_completed` — the only completion path real learners
    hit since — flipped `completed` directly, skipping the side-effects that lived
    inline in `set_lesson_complete`: the first spaced-repetition schedule and the
    Mentor OS LESSON_COMPLETED event. Result in production: completed lessons with
    zero review rows and an empty timeline, for everyone. Both flip-paths now share
    `record_completion_side_effects`; this replays the modern ladder end-to-end and
    asserts both facts exist — and that re-syncing does not duplicate them."""
    from app.domains.curriculum.models.content import Exercise, ExerciseType
    from app.domains.learning.models.progress import ReviewSchedule
    from app.domains.learning.repositories.progress_repository import progress_repository
    from app.domains.curriculum.services import lesson_state_service
    from app.domains.mentor.services import mentor_events

    _, _, _, lessons, user = _seed(db_session)
    l1 = lessons[0]
    exs = []
    for i in range(2):
        ex = Exercise(lesson_id=l1.id, exercise_type=ExerciseType.mcq, question=f"q{i}",
                      options='["a","b"]', answer="a", order_index=i)
        db_session.add(ex); db_session.flush()
        exs.append(ex)

    lesson_state_service.record_open(db_session, user.id, l1.id)
    lesson_state_service.record_reading_finished(db_session, user.id, l1.id)
    for ex in exs:
        progress_repository.record_attempt(db_session, user_id=user.id, exercise_id=ex.id,
                                           lesson_id=l1.id, is_correct=True, answer="a")
    lesson_state_service.sync_legacy_completed(db_session, user.id, l1.id)

    schedules = db_session.query(ReviewSchedule).filter(
        ReviewSchedule.user_id == user.id, ReviewSchedule.lesson_id == l1.id).all()
    assert len(schedules) == 1, "the modern path must schedule the first spaced review"
    events = db_session.query(mentor_events.LearnerEvent).filter(
        mentor_events.LearnerEvent.user_id == user.id,
        mentor_events.LearnerEvent.event_type == mentor_events.LESSON_COMPLETED).all()
    assert len(events) == 1, "the modern path must record the completion in the timeline"

    # Monotonic + idempotent: a later re-sync (every subsequent attempt calls it)
    # must not reschedule the review or duplicate the event.
    lesson_state_service.sync_legacy_completed(db_session, user.id, l1.id)
    assert db_session.query(ReviewSchedule).filter(
        ReviewSchedule.user_id == user.id, ReviewSchedule.lesson_id == l1.id).count() == 1
    assert db_session.query(mentor_events.LearnerEvent).filter(
        mentor_events.LearnerEvent.user_id == user.id,
        mentor_events.LearnerEvent.event_type == mentor_events.LESSON_COMPLETED).count() == 1
