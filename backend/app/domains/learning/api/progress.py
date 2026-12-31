# Praxis924 — learner progress API (lesson completion, exercise attempts, summary).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AuthorizationError, ResourceNotFoundError
from app.api.deps import get_current_user
from app.domains.identity.models.user import User
from app.domains.curriculum.models.content import ContentItem, Exercise
from app.domains.learning.repositories.challenge_repository import challenge_repository
from app.domains.learning.repositories.progress_repository import progress_repository
from app.domains.learning.schemas.achievement import AchievementOut

import logging

logger = logging.getLogger("Praxis924.Progress")


def _send_framework_completion_email(
    user_id: UUID,
    to: str,
    full_name: str,
    *,
    framework_name: str,
    technology_name: str,
) -> None:
    try:
        from app.integrations.email.email_service import send_framework_completed_email

        send_framework_completed_email(
            to,
            full_name,
            framework_name=framework_name,
            technology_name=technology_name,
        )
    except Exception:  # noqa: BLE001 - notification, never the action
        logger.exception("framework-completed email failed for %s — completion persisted", user_id)


def _require_lesson(db: Session, lesson_id: UUID) -> None:
    """FK guard: writing progress rows against a nonexistent lesson would
    IntegrityError at commit (500) instead of a clean 404."""
    if not db.query(ContentItem.id).filter(
        ContentItem.id == lesson_id, ContentItem.deleted_at.is_(None)
    ).first():
        raise ResourceNotFoundError("Lesson not found")
from app.domains.learning.schemas.progress import LessonProgressOut, CompleteRequest, AttemptRequest, ProgressSummaryOut, ReviewItemOut, ReviewRequest, ReviewResultOut, LessonStateOut, LessonAttemptsOut, ExerciseAttemptOut, LessonResultOut, NextActionOut

router = APIRouter()


# ── Completion State Machine (contract 2026-07-31, RATIFIED) ──────────────────
# The canonical per-lesson learner state — derived on read, never stored (D2).
# Every surface consumes THIS; no client re-derives completion truth.


def _with_action(db: Session, user_id, lesson_id: UUID, s) -> LessonStateOut:
    """Serialize a derived state and attach the Journey Authority's scoped act (D7).

    Resume is fetched ONLY when the act is `next_lesson`, i.e. only when the answer
    needs a target outside this lesson. Every other rung happens right here, so paying
    for Resume's queries on every state read would be waste. Calling the Authority twice
    is safe by its own contract: `resume` supplies the target and never changes WHICH
    act is chosen.
    """
    from app.domains.learning.services import journey_authority as ja
    from app.engine import get_engine

    a = ja.for_lesson(s)
    if a.act == ja.NEXT_LESSON:
        a = ja.for_lesson(s, get_engine().learner.resume(db, user_id))
    return LessonStateOut(
        lesson_id=lesson_id, state=s.state, confidence=s.confidence,
        challenge_proven=s.challenge_proven, facts=s.facts,
        next_action=NextActionOut(
            act=a.act, lesson_id=a.lesson_id, reason_code=a.reason_code,
            certainty=a.certainty,
        ),
    )


@router.get("/lessons/{lesson_id}/state", response_model=LessonStateOut)
def get_lesson_state(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.domains.curriculum.services import lesson_state_service

    _require_lesson(db, lesson_id)
    s = lesson_state_service.derive(db, user.id, lesson_id)
    return _with_action(db, user.id, lesson_id, s)


@router.post("/lessons/{lesson_id}/open", response_model=LessonStateOut)
def open_lesson(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """First-open act: unread → reading. Idempotent."""
    from app.domains.curriculum.services import lesson_state_service

    _require_lesson(db, lesson_id)
    lesson_state_service.record_open(db, user.id, lesson_id)
    s = lesson_state_service.derive(db, user.id, lesson_id)
    return _with_action(db, user.id, lesson_id, s)


@router.post("/lessons/{lesson_id}/finish-reading", response_model=LessonStateOut)
def finish_reading(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The explicit learner act "I finished this lesson" (contract D4). Never
    inferred from scroll or time (C5). Idempotent."""
    from app.domains.curriculum.services import lesson_state_service

    _require_lesson(db, lesson_id)
    lesson_state_service.record_reading_finished(db, user.id, lesson_id)
    s = lesson_state_service.derive(db, user.id, lesson_id)
    return _with_action(db, user.id, lesson_id, s)


@router.get("/lessons/{lesson_id}/attempts", response_model=LessonAttemptsOut)
def lesson_attempts(
    lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """THE READ PATH the platform never had (Step 2, contract D5).

    The learner's own latest attempt per exercise in this lesson, so a revisited
    quiz shows what they answered instead of a blank slate — the audit's C1
    trust-breaker. One query for attempts + one for revisions; no N+1.

    Two correctness rules baked in:
    * `exercise_attempts.exercise_id` is nullable (ADR 0010) — orphaned attempts
      match no current exercise and are simply absent here; they remain history.
    * an attempt whose revision differs from the exercise's current revision is
      marked `stale`: the question changed, so its answer must never be painted
      onto today's content (same rule as resolve_attempt_content).
    """
    from app.domains.learning.models.progress import ExerciseAttempt
    from app.domains.curriculum.services.exercise_revisions import current_revision_id

    _require_lesson(db, lesson_id)
    exercise_ids = [eid for (eid,) in db.query(Exercise.id).filter(Exercise.lesson_id == lesson_id).all()]
    if not exercise_ids:
        return LessonAttemptsOut(lesson_id=lesson_id, attempts=[])

    rows = (
        db.query(ExerciseAttempt)
        .filter(ExerciseAttempt.user_id == user.id, ExerciseAttempt.exercise_id.in_(exercise_ids),
                ExerciseAttempt.studied())   # a skill-check answer is not a quiz answer
        .order_by(ExerciseAttempt.created_at.asc())
        .all()
    )

    def latest_of(attempts: list) -> list:
        latest: dict = {}
        counts: dict = {}
        for a in attempts:
            latest[a.exercise_id] = a          # ascending → last write wins
            counts[a.exercise_id] = counts.get(a.exercise_id, 0) + 1
        out = []
        for eid, a in latest.items():
            # No snapshot (pre-Stage-3 attempt) or a newer revision ⇒ stale.
            stale = a.exercise_revision_id is None or a.exercise_revision_id != current_revision_id(db, eid)
            out.append(ExerciseAttemptOut(
                exercise_id=eid, attempt_id=a.id, is_correct=a.is_correct, answer=a.answer,
                created_at=a.created_at, attempts=counts[eid], stale=stale,
            ))
        return out

    return LessonAttemptsOut(
        lesson_id=lesson_id,
        attempts=latest_of([a for a in rows if a.source != "recall"]),
        recall=latest_of([a for a in rows if a.source == "recall"]),
    )


@router.get("/lessons/{lesson_id}/result", response_model=LessonResultOut)
def lesson_result(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The learner's score for this lesson. Reports only; what to do next is on `/state`."""
    from app.domains.learning.services import lesson_result_service

    _require_lesson(db, lesson_id)
    return LessonResultOut(lesson_id=lesson_id, quiz=lesson_result_service.quiz_result(db, user.id, lesson_id))


@router.get("/frameworks/{framework_id}/lesson-states", response_model=list[LessonStateOut])
def framework_lesson_states(
    framework_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """BULK canonical states for every published lesson in a framework — ONE call
    for the chapter rail and course views (owner ruling: never N per-lesson GETs).
    Same derivation as the single-lesson endpoint, verbatim."""
    from app.domains.curriculum.models.content import ContentStatus
    from app.domains.curriculum.services import lesson_state_service

    lesson_ids = [
        lid for (lid,) in db.query(ContentItem.id)
        .filter(
            ContentItem.framework_id == framework_id,
            ContentItem.status == ContentStatus.published,
            ContentItem.deleted_at.is_(None),
        )
        .all()
    ]
    out = []
    for lid in lesson_ids:
        s = lesson_state_service.derive(db, user.id, lid)
        # Deliberately NO next_action here. This read paints checkmarks on a rail;
        # asking "what next?" for every lesson in a framework would be N Authority
        # calls to answer a question nobody asked, and the ones whose act is
        # `next_lesson` would each fetch Resume. The field is Optional for exactly
        # this case — a bulk read that has no use for it says nothing, rather than
        # inventing a null-shaped act.
        out.append(LessonStateOut(
            lesson_id=lid, state=s.state, confidence=s.confidence,
            challenge_proven=s.challenge_proven, facts=s.facts,
        ))
    return out


@router.post("/lessons/{lesson_id}/quiz-review-complete", response_model=LessonStateOut)
def quiz_review_complete(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The wrong-answer review act (Amendment 1 / OQ-1 — NOT spaced repetition,
    which keeps its own /review endpoints below). Idempotent."""
    from app.domains.curriculum.services import lesson_state_service

    _require_lesson(db, lesson_id)
    lesson_state_service.record_quiz_reviewed(db, user.id, lesson_id)
    s = lesson_state_service.derive(db, user.id, lesson_id)
    return _with_action(db, user.id, lesson_id, s)


@router.get("/summary", response_model=ProgressSummaryOut)
def get_summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return progress_repository.summary(db, user.id)


@router.get("/lessons/completed", response_model=list[str])
def completed_lessons(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return progress_repository.completed_lesson_ids(db, user.id)


@router.get("/lessons/{lesson_id}", response_model=LessonProgressOut)
def get_lesson_progress(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = progress_repository.get_lesson(db, user.id, lesson_id)
    if row:
        return row
    return LessonProgressOut(lesson_id=lesson_id, completed=False, challenge_passed=False)


@router.post("/lessons/{lesson_id}/complete", response_model=LessonProgressOut)
def set_complete(
    lesson_id: UUID,
    payload: CompleteRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from app.domains.learning.services import achievement_service

    _require_lesson(db, lesson_id)
    lesson = db.query(ContentItem).filter(ContentItem.id == lesson_id).first()
    existing_progress = progress_repository.get_lesson(db, user.id, lesson_id)
    was_completed_before = bool(existing_progress and existing_progress.completed)

    row = progress_repository.set_lesson_complete(db, user.id, lesson_id, payload.completed)
    achievement_service.sync_achievements_and_notify(db, user.id)

    if payload.completed and not was_completed_before:
        for fw in progress_repository.framework_progress(db, user.id):
            if fw["framework_id"] == lesson.framework_id and fw["completion_pct"] == 100:
                background_tasks.add_task(
                    _send_framework_completion_email,
                    user.id,
                    user.email,
                    user.full_name,
                    framework_name=fw["framework_name"],
                    technology_name=fw["technology_name"],
                )
                break
    return row


@router.post("/lessons/{lesson_id}/challenge-passed", response_model=LessonProgressOut)
def set_challenge_passed(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Idempotently (re)assert the lesson's challenge-passed flag — ONLY when the server
    already holds a passing graded Submit for it. The flag feeds the leaderboard,
    achievements and learner reports, so a bare client claim must never set it; the
    authoritative path is `challenge_service.grade_attempt`, which sets it itself."""
    _require_lesson(db, lesson_id)
    if not challenge_repository.has_passed_submit_for_lesson(db, user.id, lesson_id):
        raise AuthorizationError("No passing graded submission for this lesson's challenge.")
    return progress_repository.set_challenge_passed(db, user.id, lesson_id)


@router.post("/exercises/{exercise_id}/attempt")
def record_attempt(
    exercise_id: UUID,
    payload: AttemptRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from app.domains.learning.services import achievement_service, answer_marking

    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if exercise is None:
        raise ResourceNotFoundError("Exercise not found")
    if payload.lesson_id:
        _require_lesson(db, payload.lesson_id)
    shown = answer_marking.question_as_shown(db, exercise, payload.content_version)
    attempt = progress_repository.record_attempt(
        db, user_id=user.id, exercise_id=exercise_id, lesson_id=payload.lesson_id,
        is_correct=answer_marking.is_correct(shown, payload.answer, payload.option_index), answer=payload.answer,
        revision_id=None if shown is exercise else shown.id,
        source="recall" if payload.recall else "practice",
    )
    # State machine D7 bridge: an attempt may have just earned the quiz gate —
    # materialize legacy `completed` for the aggregate pipeline (summary, resume,
    # achievements), server-side. The frontend no longer writes completion.
    if payload.lesson_id:
        from app.domains.curriculum.services import lesson_state_service
        # Answering is opening. A direct quiz link whose open call was lost used to leave a
        # fully answered lesson `unread`.
        lesson_state_service.record_open(db, user.id, payload.lesson_id)
        lesson_state_service.sync_legacy_completed(db, user.id, payload.lesson_id)
    achievement_service.sync_achievements_and_notify(db, user.id)
    # attempt_id: lets the frontend offer "Ask Lucy about this" pre-scoped to
    # this specific attempt (see lucy-error-correction) — additive field.
    return {"ok": True, "attempt_id": str(attempt.id), "is_correct": attempt.is_correct}


# ── Achievements (gamification) ───────────────────────────────────────────────

@router.get("/achievements", response_model=list[AchievementOut])
def get_my_achievements(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Full catalog annotated with unlocked state + timestamp for the current user."""
    from app.domains.learning.services import achievement_service

    return achievement_service.list_achievements(db, user.id)


# ── Spaced-repetition review queue ────────────────────────────────────────────

@router.get("/review-queue", response_model=list[ReviewItemOut])
def get_review_queue(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Lessons due for review today (or overdue), ordered by due date. Deliberately
    CROSS-TRACK (audit G1): the journey act only surfaces in-track reviews (JA 2.0.2),
    so this queue is where other-track reviews remain visible — each item carries its
    technology so the client can label them."""
    from app.domains.curriculum.models.content import Domain, Framework, Technology

    rows = progress_repository.get_review_queue(db, user.id)
    lesson_ids = [item.id for _sched, item in rows]
    tech_by_lesson = dict()
    if lesson_ids:
        tech_rows = (
            db.query(ContentItem.id, Technology.slug, Technology.name)
            .join(Framework, Framework.id == ContentItem.framework_id)
            .join(Domain, Domain.id == Framework.domain_id)
            .join(Technology, Technology.id == Domain.technology_id)
            .filter(ContentItem.id.in_(lesson_ids))
            .all()
        )
        tech_by_lesson = {lid: (slug, name) for lid, slug, name in tech_rows}
    return [
        ReviewItemOut(
            lesson_id=sched.lesson_id,
            lesson_title=item.title,
            lesson_slug=item.slug,
            next_review_date=sched.next_review_date,
            interval_index=sched.interval_index,
            last_reviewed_at=sched.last_reviewed_at,
            technology_slug=tech_by_lesson.get(item.id, ("", ""))[0],
            technology_name=tech_by_lesson.get(item.id, ("", ""))[1],
        )
        for sched, item in rows
    ]


@router.post("/lessons/{lesson_id}/review", response_model=ReviewResultOut)
def mark_reviewed(
    lesson_id: UUID,
    payload: ReviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Mark a lesson as reviewed. Pass remembered=true to advance the interval,
    false to reset to day-1 (forgot it)."""
    _require_lesson(db, lesson_id)
    row = progress_repository.mark_reviewed(db, user.id, lesson_id, payload.remembered)
    return ReviewResultOut(
        lesson_id=row.lesson_id,
        interval_index=row.interval_index,
        next_review_date=row.next_review_date,
        last_reviewed_at=row.last_reviewed_at,
    )


# ── Learning Calendar (LJX Phase D) ───────────────────────────────────────────

@router.get("/calendar")
def get_learning_calendar(
    month: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """The learner's rhythm for one month — an EVIDENCE VIEWER, never an action
    surface (owner rule, 2026-08-06): three canonical markers only, all recorded
    facts, no acts/CTAs/streak copy.

    ● completed  — LessonProgress.completed_at bucketed by UTC day (all tracks:
                   history is evidence and is never filtered, only guidance is).
    ▲ reviews_due — ReviewSchedule.next_review_date, IN-TRACK per JA 2.0.2's lesson
                   set (guidance-flavored; the cross-track queue stays on the
                   review-queue endpoint, audit G1).
    ★ milestones — MASTERY_MILESTONE events by their real occurred_at.

    Days with nothing recorded are ABSENT from the payload — absence is silence.
    """
    import re
    from datetime import date as _date, datetime as _dt, timedelta, timezone as _tz

    from app.domains.learning.models.progress import LessonProgress, ReviewSchedule
    from app.domains.learning.services import learner_state
    from app.domains.mentor.services import mentor_events

    now = _dt.now(_tz.utc)
    if month is None:
        month = now.strftime("%Y-%m")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise ResourceNotFoundError("Invalid month")
    y, m = int(month[:4]), int(month[5:7])
    start = _date(y, m, 1)
    end = _date(y + (1 if m == 12 else 0), 1 if m == 12 else m + 1, 1)
    start_dt = _dt(y, m, 1, tzinfo=_tz.utc)
    end_dt = _dt(end.year, end.month, 1, tzinfo=_tz.utc)

    def _aware(dt):
        # SQLite returns naive datetimes despite DateTime(timezone=True) — normalize
        # before bucketing (the /activity/heartbeat TypeError class).
        return dt.replace(tzinfo=_tz.utc) if dt is not None and dt.tzinfo is None else dt

    days: dict = {}

    def _day(d: _date) -> dict:
        return days.setdefault(d.isoformat(), {
            "date": d.isoformat(), "completed": 0, "completed_titles": [],
            "reviews_due": 0, "review_titles": [], "milestones": 0,
        })

    # ● completions (titles capped — the popover names a few, the count says the rest)
    comp_rows = (
        db.query(LessonProgress.completed_at, ContentItem.title)
        .join(ContentItem, ContentItem.id == LessonProgress.lesson_id)
        .filter(LessonProgress.user_id == user.id,
                LessonProgress.completed.is_(True),
                LessonProgress.completed_at.isnot(None))
        .all()
    )
    for completed_at, title in comp_rows:
        d = _aware(completed_at)
        if d is None or not (start_dt <= d < end_dt):
            continue
        bucket = _day(d.date())
        bucket["completed"] += 1
        if len(bucket["completed_titles"]) < 5:
            bucket["completed_titles"].append(title)

    # ▲ reviews due — in-track (2.0.2 lesson set); unresolvable track ⇒ unscoped
    lesson_ids = learner_state._track_lesson_ids(db, (user.learning_track or ""))
    rev_rows = (
        db.query(ReviewSchedule.next_review_date, ReviewSchedule.lesson_id, ContentItem.title)
        .join(ContentItem, ContentItem.id == ReviewSchedule.lesson_id)
        .filter(ReviewSchedule.user_id == user.id,
                ReviewSchedule.next_review_date >= start,
                ReviewSchedule.next_review_date < end)
        .all()
    )
    for due, lid, title in rev_rows:
        if lesson_ids is not None and lid not in lesson_ids:
            continue
        bucket = _day(due)
        bucket["reviews_due"] += 1
        if len(bucket["review_titles"]) < 5:
            bucket["review_titles"].append(title)

    # ★ milestones — by real occurred_at
    ms_rows = (
        db.query(mentor_events.LearnerEvent.occurred_at)
        .filter(mentor_events.LearnerEvent.user_id == user.id,
                mentor_events.LearnerEvent.event_type == mentor_events.MASTERY_MILESTONE)
        .all()
    )
    for (occurred_at,) in ms_rows:
        d = _aware(occurred_at)
        if d is None or not (start_dt <= d < end_dt):
            continue
        _day(d.date())["milestones"] += 1

    return {"month": month, "days": sorted(days.values(), key=lambda x: x["date"])}
