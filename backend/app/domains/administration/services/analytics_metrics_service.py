# Praxis924 — canonical platform-analytics metrics (canonical-analytics-events).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""ONE definition of "active learner", reused by the admin analytics overview endpoint and by
every future drill-down surface — see openspec/changes/canonical-analytics-events/design.md for
why this exists: three independent, disagreeing definitions of "active"/"at risk" existed in this
codebase before this module (admin_analytics.py's exercise-attempts-only count,
progress_repository.list_users_with_streak_at_risk's streak-lapse cohort, and
learner-report-card-v2's per-learner engagement grade).

**Active learner = LEARNING activity** (a lesson completion, an exercise attempt, or a challenge
submission) in the window — a bare login/session does NOT count. This is the same
account-activity-vs-learning-activity split `learner-report-card-v2` already established
per-learner, applied here platform-wide.

These functions read the EXISTING tables (`LessonProgress`, `ExerciseAttempt`, `ChallengeAttempt`)
directly, NOT the new `analytics_events` log — that log has no historical backfill (by design; see
the OpenSpec change's Non-Goals) and would undercount for weeks after deploy. The event log exists
to back a FUTURE per-learner timeline/drill-down page, not today's aggregate counts, which the
existing tables already answer completely and correctly.

`list_users_with_streak_at_risk` (a different, narrower streak-lapse cohort used only by the
push-reminder cron) and the `learner-report-card-v2` engagement grade are DELIBERATELY untouched
by this module — different features, different thresholds, must stay independent.
"""
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Set, Tuple
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.community.models.activity import LessonTimeSpent
from app.domains.learning.models.challenge import ChallengeAttempt
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import User


def active_learner_ids(db: Session, *, since: datetime) -> Set[UUID]:
    """Distinct learner ids with at least one learning-activity event since `since`.
    Union of lesson completions, exercise attempts, and challenge submissions — a
    login/session is NOT learning activity and is deliberately excluded."""
    completed = db.query(LessonProgress.user_id).filter(
        LessonProgress.completed.is_(True), LessonProgress.completed_at >= since,
    )
    attempted = db.query(ExerciseAttempt.user_id).filter(ExerciseAttempt.created_at >= since)
    submitted = db.query(ChallengeAttempt.user_id).filter(
        ChallengeAttempt.is_submit.is_(True), ChallengeAttempt.created_at >= since,
    )
    ids: Set[UUID] = set()
    ids.update(r[0] for r in completed.all())
    ids.update(r[0] for r in attempted.all())
    ids.update(r[0] for r in submitted.all())
    return ids


def active_learners_count(db: Session, *, since: datetime) -> int:
    """The count form of `active_learner_ids` — what most callers actually want."""
    return len(active_learner_ids(db, since=since))


def daily_active_learners(db: Session, day: date) -> int:
    """DAU for one calendar day (UTC), counting learning activity only."""
    start = _combine_utc_midnight(day)
    end = start + timedelta(days=1)
    return len(_active_learner_ids_in_range(db, start=start, end=end))


def weekly_active_learners(db: Session, week_start: date) -> int:
    """WAU for the 7-day window starting `week_start` (UTC), counting learning activity only."""
    start = _combine_utc_midnight(week_start)
    end = start + timedelta(days=7)
    return len(_active_learner_ids_in_range(db, start=start, end=end))


def _combine_utc_midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc)


def _active_learner_ids_in_range(db: Session, *, start: datetime, end: datetime) -> Set[UUID]:
    completed = db.query(LessonProgress.user_id).filter(
        LessonProgress.completed.is_(True),
        LessonProgress.completed_at >= start, LessonProgress.completed_at < end,
    )
    attempted = db.query(ExerciseAttempt.user_id).filter(
        ExerciseAttempt.created_at >= start, ExerciseAttempt.created_at < end,
    )
    submitted = db.query(ChallengeAttempt.user_id).filter(
        ChallengeAttempt.is_submit.is_(True),
        ChallengeAttempt.created_at >= start, ChallengeAttempt.created_at < end,
    )
    ids: Set[UUID] = set()
    ids.update(r[0] for r in completed.all())
    ids.update(r[0] for r in attempted.all())
    ids.update(r[0] for r in submitted.all())
    return ids


def completions(db: Session, *, since: datetime) -> int:
    """Lesson completions since `since` — same math as admin_analytics.py's prior
    `completions_7d` inline query, just named and reusable."""
    return (
        db.query(func.count(LessonProgress.id))
        .filter(LessonProgress.completed.is_(True), LessonProgress.completed_at >= since)
        .scalar()
    ) or 0


def total_completions(db: Session) -> int:
    """All-time lesson completions — same math as admin_analytics.py's prior `completions`."""
    return (
        db.query(func.count(LessonProgress.id)).filter(LessonProgress.completed.is_(True)).scalar()
    ) or 0


def accuracy(db: Session, *, since: datetime = None) -> dict:
    """`{attempts, correct, accuracy_pct}` — all-time if `since` is None, else since that
    timestamp. Same math as admin_analytics.py's prior inline `attempts`/`correct`/
    `accuracy_pct` computation, just named and reusable."""
    q = db.query(ExerciseAttempt)
    if since is not None:
        q = q.filter(ExerciseAttempt.created_at >= since)
    total_attempts = q.with_entities(func.count(ExerciseAttempt.id)).scalar() or 0
    correct = (
        q.with_entities(func.count(ExerciseAttempt.id)).filter(ExerciseAttempt.is_correct.is_(True)).scalar()
    ) or 0
    return {
        "attempts": total_attempts,
        "correct": correct,
        "accuracy_pct": round(100 * correct / total_attempts) if total_attempts else 0,
    }


# ── admin-active-learners-drilldown ─────────────────────────────────────────
# The batched "who is currently active, and what are they working on" layer
# behind GET /admin/analytics/active-learners AND the per-learner LearnerReport
# (learner-report-card-v2) — one shared "current lesson" signal, never two.

def current_lesson_for_users(db: Session, user_ids: List[UUID]) -> Dict[UUID, dict]:
    """The single most recently time-tracked, NOT-YET-COMPLETED lesson per user —
    an admin summary signal ("what are they probably working on"), deliberately
    looser than `learner_state.resume()`'s full learner-facing logic (see
    openspec/changes/admin-active-learners-drilldown/design.md §2 Non-Goals).
    One windowed query, fixed cost regardless of len(user_ids). Used by BOTH
    the active-learners list and build_learner_report — never re-derived a
    third time. A user with no in-progress, time-tracked lesson is simply
    absent from the returned dict (not a fabricated guess)."""
    if not user_ids:
        return {}
    ranked = (
        db.query(
            LessonTimeSpent.user_id.label("user_id"),
            LessonTimeSpent.lesson_id.label("lesson_id"),
            func.row_number().over(
                partition_by=LessonTimeSpent.user_id,
                order_by=LessonTimeSpent.last_heartbeat_at.desc(),
            ).label("rn"),
        )
        .join(
            LessonProgress,
            (LessonProgress.user_id == LessonTimeSpent.user_id)
            & (LessonProgress.lesson_id == LessonTimeSpent.lesson_id),
        )
        .filter(LessonTimeSpent.user_id.in_(user_ids), LessonProgress.completed.is_(False))
        .subquery()
    )
    rows = (
        db.query(
            ranked.c.user_id, ContentItem.id, ContentItem.title, Technology.name,
            Domain.name, Framework.name,
        )
        .join(ContentItem, ContentItem.id == ranked.c.lesson_id)
        .join(Framework, ContentItem.framework_id == Framework.id)
        .join(Domain, Framework.domain_id == Domain.id)
        .join(Technology, Domain.technology_id == Technology.id)
        .filter(ranked.c.rn == 1)
        .all()
    )
    # Domain/Framework ("path") were already joined above to reach Technology —
    # admin-learning-kpi-drilldowns just SELECTs their names too, same query,
    # no new join, no new cost.
    return {
        uid: {
            "lesson_id": str(lesson_id), "title": title, "technology": tech,
            "domain": domain, "framework": framework,
        }
        for uid, lesson_id, title, tech, domain, framework in rows
    }


def active_learners_list(
    db: Session, *, since: datetime, limit: int = 50, offset: int = 0,
) -> dict:
    """The batched (never one-query-per-learner) drill-down list behind
    `GET /admin/analytics/active-learners`. Reuses `active_learner_ids` for
    "who counts" — never re-derives that definition — then assembles
    completion/accuracy/last-activity/current-lesson via a fixed number of
    queries regardless of how many learners are active, mirroring
    `progress_repository.leaderboard_summaries`'s proven batching shape.
    Sorted by last learning activity (most recent first) and paginated in
    Python (see design.md §5 — the active-learner set is expected to be small
    enough that this is simpler than dynamic SQL-side sort+pagination)."""
    ids = list(active_learner_ids(db, since=since))
    if not ids:
        return {"items": [], "total": 0}

    users = {u.id: u for u in db.query(User).filter(User.id.in_(ids)).all()}

    total_lessons = (
        db.query(func.count(ContentItem.id))
        .filter(ContentItem.status == ContentStatus.published)
        .scalar()
    ) or 0
    completed_counts = dict(
        db.query(LessonProgress.user_id, func.count(LessonProgress.id))
        .filter(LessonProgress.user_id.in_(ids), LessonProgress.completed.is_(True))
        .group_by(LessonProgress.user_id)
        .all()
    )
    attempt_counts = dict(
        db.query(ExerciseAttempt.user_id, func.count(ExerciseAttempt.id))
        .filter(ExerciseAttempt.user_id.in_(ids))
        .group_by(ExerciseAttempt.user_id)
        .all()
    )
    correct_counts = dict(
        db.query(ExerciseAttempt.user_id, func.count(ExerciseAttempt.id))
        .filter(ExerciseAttempt.user_id.in_(ids), ExerciseAttempt.is_correct.is_(True))
        .group_by(ExerciseAttempt.user_id)
        .all()
    )
    last_completion = dict(
        db.query(LessonProgress.user_id, func.max(LessonProgress.completed_at))
        .filter(LessonProgress.user_id.in_(ids), LessonProgress.completed.is_(True))
        .group_by(LessonProgress.user_id)
        .all()
    )
    last_attempt = dict(
        db.query(ExerciseAttempt.user_id, func.max(ExerciseAttempt.created_at))
        .filter(ExerciseAttempt.user_id.in_(ids))
        .group_by(ExerciseAttempt.user_id)
        .all()
    )
    last_challenge = dict(
        db.query(ChallengeAttempt.user_id, func.max(ChallengeAttempt.created_at))
        .filter(ChallengeAttempt.user_id.in_(ids), ChallengeAttempt.is_submit.is_(True))
        .group_by(ChallengeAttempt.user_id)
        .all()
    )
    current_lessons = current_lesson_for_users(db, ids)

    items = []
    for uid in ids:
        user = users.get(uid)
        if not user:
            continue
        attempts = attempt_counts.get(uid, 0)
        correct = correct_counts.get(uid, 0)
        completed = completed_counts.get(uid, 0)
        last_dates = [
            d for d in (last_completion.get(uid), last_attempt.get(uid), last_challenge.get(uid))
            if d is not None
        ]
        items.append({
            "user_id": uid,
            "full_name": user.full_name,
            "email": user.email,
            "avatar_url": user.avatar_url,
            "completion_pct": round(100 * completed / total_lessons) if total_lessons else 0,
            "accuracy_pct": round(100 * correct / attempts) if attempts else 0,
            "last_learning_activity": max(last_dates) if last_dates else None,
            "current_lesson": current_lessons.get(uid),
        })

    items.sort(
        key=lambda row: row["last_learning_activity"] or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    total = len(items)
    return {"items": items[offset:offset + limit], "total": total}


# ── admin-learning-kpi-drilldowns ───────────────────────────────────────────
# Platform-wide (across ALL learners) individual-event feeds — backing the
# "Completions" and "Exercise accuracy" KPI drill-downs. Distinct from
# `active_learners_list` (a per-learner SUMMARY row each) and from
# `top_lessons`-style grouped counts (admin_analytics.py) — these are raw,
# individual events, newest first.

def recent_completions(db: Session, *, limit: int = 30, offset: int = 0) -> dict:
    """Individual lesson-completion events across every learner — no grouping,
    no per-learner scoping. A single join, no N+1."""
    q = (
        db.query(LessonProgress, User.id, User.full_name, User.email, ContentItem.id, ContentItem.title)
        .join(User, LessonProgress.user_id == User.id)
        .join(ContentItem, LessonProgress.lesson_id == ContentItem.id)
        .filter(LessonProgress.completed.is_(True))
    )
    total = q.count()
    rows = q.order_by(LessonProgress.completed_at.desc()).limit(limit).offset(offset).all()
    items = [
        {
            "user_id": user_id, "full_name": full_name, "email": email,
            "lesson_id": str(lesson_id), "lesson_title": lesson_title,
            "completed_at": progress.completed_at,
        }
        for progress, user_id, full_name, email, lesson_id, lesson_title in rows
    ]
    return {"items": items, "total": total}


def recent_attempts(db: Session, *, limit: int = 30, offset: int = 0) -> dict:
    """Individual exercise-attempt events across every learner. Same shape and
    same per-row `resolve_attempt_content` cost as
    `admin_users.py::user_attempts` (the accepted per-learner precedent) minus
    the `user_id` filter, plus a `User` join for learner attribution. Imported
    lazily to avoid a circular import (exercise_revisions -> ... -> here is
    not a cycle today, but this keeps the module's import graph shallow)."""
    from app.domains.curriculum.services.exercise_revisions import UNAVAILABLE_QUESTION, resolve_attempt_content

    q = (
        db.query(ExerciseAttempt, User.id, User.full_name, User.email, ContentItem.title)
        .join(User, ExerciseAttempt.user_id == User.id)
        .outerjoin(ContentItem, ExerciseAttempt.lesson_id == ContentItem.id)
    )
    total = q.count()
    rows = q.order_by(ExerciseAttempt.created_at.desc()).limit(limit).offset(offset).all()

    items = []
    for attempt, learner_id, full_name, email, lesson_title in rows:
        snapshot = resolve_attempt_content(db, attempt)
        items.append({
            "attempt_id": str(attempt.id),
            "learner_id": learner_id, "learner_name": full_name, "learner_email": email,
            "lesson_id": str(attempt.lesson_id) if attempt.lesson_id else None,
            "lesson_title": lesson_title,
            "exercise_id": str(attempt.exercise_id) if attempt.exercise_id else None,
            "is_correct": attempt.is_correct,
            "answer": attempt.answer,
            "duration_ms": attempt.duration_ms,
            "hint_count": attempt.hint_count,
            "created_at": attempt.created_at,
            "snapshot_available": snapshot is not None,
            "question": snapshot["question"] if snapshot else UNAVAILABLE_QUESTION,
            "options": snapshot["options"] if snapshot else None,
            "correct_answer": snapshot["answer"] if snapshot else None,
            "solution": snapshot["solution"] if snapshot else None,
            "objective": snapshot["objective"] if snapshot else None,
        })
    return {"items": items, "total": total}


# ── admin-analytics-recharts (P1.1) ─────────────────────────────────────────
# The four daily trend series behind the range-controlled Recharts dashboard.
# `active_learners_by_day`/`completions_by_day` are genuinely new AGGREGATIONS,
# not new DEFINITIONS — they reuse the exact same signal tables/filters as
# `active_learner_ids`/`total_completions` above, just grouped by calendar day.
# `attempts_by_day`/`signups_by_day` are MOVED (not rewritten) out of
# admin_analytics.py's previously-inline, fixed-30-day queries, so `/overview`
# and the new `/trends` endpoint share one computation each — never two.

def _dense_day_series(rows: List[Tuple, int], days: int) -> List[dict]:
    """Fill a {date -> count} query result into a dense last-N-days series, so a
    chart never has a gap for a day with zero activity. Moved from
    admin_analytics.py's `_daily_counts`, with one real fix: `func.date(...)`
    returns a Python `date` object on Postgres (psycopg2 converts DATE-typed
    results) but a plain string on SQLite — comparing/keying by the raw value
    silently returned 0 for every day under SQLite (caught by this change's own
    tests; production likely never noticed because Postgres masked it). Both
    sides are now normalized to an ISO date STRING before the lookup, so the
    fill works identically regardless of dialect."""
    def _iso(d) -> str:
        return d.isoformat() if hasattr(d, "isoformat") else str(d)

    by_day = {_iso(d): c for d, c in rows}
    today = datetime.now(timezone.utc).date()
    return [
        {"date": (iso := (today - timedelta(days=offset)).isoformat()),
         "count": by_day.get(iso, 0)}
        for offset in range(days - 1, -1, -1)
    ]


def active_learners_by_day(db: Session, *, days: int) -> List[dict]:
    """Daily active-learner counts for the last `days` days. The SAME three signal
    queries `active_learner_ids` runs (lesson completion, exercise attempt, challenge
    submission — never a bare login), UNIONed and grouped by calendar day with a
    distinct-user count, instead of counted once over a single window. Any future
    change to what counts as "active" must change these three filters AND the ones
    in `active_learner_ids`/`_active_learner_ids_in_range` together — they are the
    same definition expressed in the two aggregation shapes those callers need."""
    start = datetime.now(timezone.utc) - timedelta(days=days)
    completed = db.query(
        LessonProgress.user_id.label("user_id"),
        func.date(LessonProgress.completed_at).label("day"),
    ).filter(LessonProgress.completed.is_(True), LessonProgress.completed_at >= start)
    attempted = db.query(
        ExerciseAttempt.user_id.label("user_id"),
        func.date(ExerciseAttempt.created_at).label("day"),
    ).filter(ExerciseAttempt.created_at >= start)
    submitted = db.query(
        ChallengeAttempt.user_id.label("user_id"),
        func.date(ChallengeAttempt.created_at).label("day"),
    ).filter(ChallengeAttempt.is_submit.is_(True), ChallengeAttempt.created_at >= start)
    union_sub = completed.union(attempted, submitted).subquery()
    rows = (
        db.query(union_sub.c.day, func.count(func.distinct(union_sub.c.user_id)))
        .group_by(union_sub.c.day)
        .all()
    )
    return _dense_day_series(rows, days)


def completions_by_day(db: Session, *, days: int) -> List[dict]:
    """Daily lesson-completion counts. Same filter as `total_completions`
    (`completed.is_(True)`), grouped by calendar day instead of summed once."""
    start = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db.query(func.date(LessonProgress.completed_at), func.count(LessonProgress.id))
        .filter(LessonProgress.completed.is_(True), LessonProgress.completed_at >= start)
        .group_by(func.date(LessonProgress.completed_at))
        .all()
    )
    return _dense_day_series(rows, days)


def attempts_by_day(db: Session, *, days: int) -> List[dict]:
    """Daily exercise-attempt counts. Moved from admin_analytics.py's previously-inline
    `activity_rows` query, parameterized by `days` instead of the fixed `TREND_DAYS`
    module constant — same query, same numbers, now callable from two endpoints."""
    start = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db.query(func.date(ExerciseAttempt.created_at), func.count(ExerciseAttempt.id))
        .filter(ExerciseAttempt.created_at >= start)
        .group_by(func.date(ExerciseAttempt.created_at))
        .all()
    )
    return _dense_day_series(rows, days)


def signups_by_day(db: Session, *, days: int) -> List[dict]:
    """Daily signup counts. Moved from admin_analytics.py's previously-inline
    `signup_rows` query, parameterized by `days` — same query, same numbers."""
    start = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db.query(func.date(User.created_at), func.count(User.id))
        .filter(User.created_at >= start)
        .group_by(func.date(User.created_at))
        .all()
    )
    return _dense_day_series(rows, days)
