# Praxis924 — canonical learner report: the ONE place engagement/risk is computed.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Before this, the admin dashboard showed raw tiles with no grade at all, and the
# downloadable PDF independently derived its own grade from the same raw data —
# blending `progress.last_active` (learning only) with `activity.totals.last_login_at`
# (login) into one "days since activity" figure that fed both the score AND the
# "No activity in N days" copy. That is why a learner with one login and zero
# lesson history could read as `Last active: never` on the dashboard while the
# SAME account's PDF said `No activity in 20 days` right next to `Logged in
# 7/25/2026` — self-contradictory, from two different computations of the same
# thing. See openspec/changes/learner-report-card-v2/design.md.
#
# This module is the only place that formula runs now. Every consumer (admin
# dashboard, PDF, any future consumer) reads the result from
# GET /admin/users/{user_id}/report — nobody recomputes it themselves.

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from app.models.user import User
from app.schemas.learner_report import (
    AccountStatus,
    ActivityEvent,
    Consistency,
    Engagement,
    LearnerInfo,
    LearnerReport,
    LearningProgress,
    Practice,
    Presence,
    Recommendation,
    RecentActivity,
    Sessions,
    TopLesson,
)

# Small, fixed caps — same reasoning as the PDF's old TOP_LIST_ROWS/FEED_ROWS:
# the report's size must not grow with account age.
_RECENT_LIMIT = 5
_TOP_LESSONS_LIMIT = 5

# A learner who studied within this many days is NOT "gone quiet", whatever the
# engagement score says — see `_recommendation`.
_RECENT_LEARNING_DAYS = 3

_LEARNING_EVENT_TYPES = {"lesson_completed", "exercise_attempt"}
_ACCOUNT_EVENT_TYPES = {"login", "logout"}


def _as_aware_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """SQLite (test DB) doesn't preserve tzinfo on `DateTime(timezone=True)`
    columns the way Postgres (prod) does, so a value round-tripped through it
    comes back naive even though it started aware. Comparing a naive and an
    aware datetime raises TypeError, so every timestamp entering the recency
    math is normalized here rather than trusting its source to be consistent."""
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


@dataclass
class EngagementResult:
    grade: str
    score: Optional[int]
    headline: str
    verdict: str


def compute_engagement(
    *,
    lessons_completed: int,
    exercises_attempted: int,
    session_count: int,
    completion_pct: int,
    accuracy_pct: int,
    streak_days: int,
    joined_at: datetime,
    last_learning_activity: Optional[datetime],
    last_account_activity: Optional[datetime],
    now: Optional[datetime] = None,
) -> EngagementResult:
    """Ports the frontend's former `computeRating()` verbatim — same weights and
    thresholds (completion 40% / accuracy 30% / recency 20% / streak 10%;
    A>=85 / B>=70 / C>=50 / D<50) — this is a relocation, not a re-tuning.

    The one deliberate BEHAVIOR change: the verdict text is built from
    `last_learning_activity` alone when describing an activity gap, never a
    value blended with login activity. `daysSince`/`recency_score` (which drive
    the numeric SCORE) still consider whichever of the two signals is more
    recent, exactly as before — only the sentence a human reads is now
    unambiguous about which kind of "activity" it means, so it can never be
    contradicted by a more-recent login shown elsewhere in the same report.
    """
    now = _as_aware_utc(now) or datetime.now(timezone.utc)
    joined_at = _as_aware_utc(joined_at)
    last_learning_activity = _as_aware_utc(last_learning_activity)
    last_account_activity = _as_aware_utc(last_account_activity)
    has_any_activity = lessons_completed > 0 or exercises_attempted > 0 or session_count > 0

    if not has_any_activity:
        return EngagementResult(
            grade="NEW", score=None, headline="New learner",
            verdict="No activity yet — hasn't started their first lesson.",
        )

    days_since_join = (now - joined_at).days
    if days_since_join <= 3:
        day_label = "Joined today" if days_since_join <= 0 else f"Day {days_since_join + 1} on the platform"
        return EngagementResult(
            grade="S", score=None, headline="Getting Started",
            verdict=f"{day_label} — {completion_pct}% of the curriculum completed so far.",
        )

    candidates = [t for t in (last_learning_activity, last_account_activity) if t is not None]
    days_since = (now - max(candidates)).days if candidates else None
    recency_score = (
        10 if days_since is None
        else 100 if days_since <= 1
        else 85 if days_since <= 3
        else 65 if days_since <= 7
        else 40 if days_since <= 14
        else 20 if days_since <= 30
        else 5
    )
    # Neutral 70 for "no attempts yet" — don't punish a learner who simply
    # hasn't reached a graded exercise.
    accuracy = accuracy_pct if exercises_attempted > 0 else 70
    score = round(
        completion_pct * 0.4 + accuracy * 0.3 + recency_score * 0.2 + min(streak_days * 8, 100) * 0.1
    )

    if score >= 85:
        grade, headline = "A", "Excellent"
    elif score >= 70:
        grade, headline = "B", "Good"
    elif score >= 50:
        grade, headline = "C", "Needs Improvement"
    else:
        grade, headline = "D", "At Risk"

    if days_since is not None and days_since > 14:
        if last_learning_activity is None:
            verdict = "No learning activity recorded yet — re-engagement recommended."
        else:
            days_since_learning = (now - last_learning_activity).days
            verdict = f"No learning activity in {days_since_learning} days — re-engagement recommended."
    elif score >= 85:
        verdict = "Actively progressing with strong accuracy and consistency."
    elif score >= 70:
        verdict = "Following the curriculum consistently — on track."
    else:
        verdict = "Engagement has slowed — accuracy or activity is below target."

    return EngagementResult(grade=grade, score=score, headline=headline, verdict=verdict)


def _learning_status(lessons_completed: int, exercises_attempted: int) -> str:
    """The one place "has this learner started at all?" is decided — reused by
    both `learning_progress.status` and `_recommendation` so they can never
    disagree about it."""
    return "not_started" if lessons_completed == 0 and exercises_attempted == 0 else "in_progress"


def _recommendation(
    learning_status: str,
    engagement: EngagementResult,
    days_since_learning: Optional[int] = None,
) -> Recommendation:
    """`not_started` takes priority over the engagement grade, deliberately.
    A learner who joined more than 3 days ago, logged in once, and never
    opened a lesson CAN score low enough on the engagement formula to land on
    grade "D" (accuracy defaults to a neutral 70 with no attempts, but
    completion is 0) — that would read as "At Risk", implying they were
    engaging and then dropped off, which is a different, worse-sounding claim
    than the true one: they simply never started. `not_started` is the
    factual, unambiguous case and always wins.

    `days_since_learning` guards the SAME class of false claim at the other
    end. Grade "D" is not evidence of going quiet: completion carries 40% of
    the score against the whole published curriculum, so an early learner is
    dominated by that term no matter what else they do. Measured on a real
    prod account (2026-08-28): 9/152 lessons = 6% completion contributed 2.4
    of 40 points and pinned the score at 44, i.e. grade "D" — while the
    recency term scored a FULL 20/20 because they had studied the previous
    night. "Send a come-back email" to someone who studied yesterday is
    simply false, so recent learning vetoes `re_engage` outright rather than
    being weighed against the score. Ceiling for reference: at 6% completion
    even a perfect learner (100% accuracy, active today, 12-day streak) tops
    out at 62 — grade "C" — so "D" and "C" are the normal early-learner
    grades here, not a signal that anyone lapsed.

    NB the veto is deliberately scoped to the RECOMMENDATION (the actionable
    claim), not to `engagement.grade`/`verdict` — those still relocate the
    frontend's old `computeRating()` verbatim, and re-tuning the weights is a
    separate, conscious decision. So an early learner can still read as
    "At Risk" on the score card; they just no longer get an email nudge that
    contradicts the activity timestamp shown next to it."""
    if learning_status == "not_started":
        return Recommendation(
            action="encourage_start",
            reason="No learning activity has been recorded yet. Encourage the learner to start their first lesson.",
        )
    if days_since_learning is not None and days_since_learning <= _RECENT_LEARNING_DAYS:
        return Recommendation(action="none", reason=None)
    if engagement.grade == "D":
        return Recommendation(
            action="re_engage",
            reason="Engagement has dropped off. Consider sending a re-engagement email to bring the learner back.",
        )
    return Recommendation(action="none", reason=None)


def build_learner_report(
    user: User, progress_data: dict, activity_data: dict,
    current_lesson: Optional[dict] = None,
) -> LearnerReport:
    """Assembles the canonical report from the SAME data `/progress` and
    `/activity` already compute (see admin_users.py's `_build_progress_data`/
    `_build_activity_data` helpers) — no duplicated queries, no second source
    of truth for any of these numbers.

    `current_lesson` (admin-active-learners-drilldown) is fetched by the CALLER
    via `analytics_metrics_service.current_lesson_for_users` — this function
    stays a pure assembler over pre-fetched data (matching `progress_data`/
    `activity_data`'s existing shape) rather than reaching into the DB itself,
    so the same shared "what are they working on" query backs both this report
    and the active-learners list, never a third re-derivation."""
    summary = progress_data["summary"]
    totals = activity_data["totals"]
    timeline = activity_data["timeline"]

    last_learning_activity = progress_data["last_active"]
    last_account_activity = totals["last_login_at"]

    engagement = compute_engagement(
        lessons_completed=summary["lessons_completed"],
        exercises_attempted=summary["exercises_attempted"],
        session_count=totals["session_count"],
        completion_pct=summary["completion_pct"],
        accuracy_pct=summary["accuracy_pct"],
        streak_days=summary["streak_days"],
        joined_at=user.created_at,
        last_learning_activity=last_learning_activity,
        last_account_activity=last_account_activity,
    )

    learning_events = [
        ActivityEvent(type=e["type"], label=e["label"], at=e["at"])
        for e in timeline if e["type"] in _LEARNING_EVENT_TYPES
    ][:_RECENT_LIMIT]
    account_events = [
        ActivityEvent(type=e["type"], label=e["label"], at=e["at"])
        for e in timeline if e["type"] in _ACCOUNT_EVENT_TYPES
    ][:_RECENT_LIMIT]

    top_lessons = [
        TopLesson(
            lesson_id=lt["lesson_id"], title=lt["title"],
            total_seconds=lt["total_seconds"], last_viewed_at=lt["last_heartbeat_at"],
        )
        for lt in activity_data["lesson_time"][:_TOP_LESSONS_LIMIT]
    ]

    is_online = any(s["is_online"] for s in activity_data["sessions"])
    login_count = totals["session_count"]
    learning_status = _learning_status(summary["lessons_completed"], summary["exercises_attempted"])
    # Learning activity ONLY — never blended with login activity. A login is not
    # studying, and this figure gates the "has gone quiet" claim (see the module
    # header for the contradiction that blending the two once produced).
    _last_learning = _as_aware_utc(last_learning_activity)
    days_since_learning = (
        (datetime.now(timezone.utc) - _last_learning).days if _last_learning else None
    )

    return LearnerReport(
        learner=LearnerInfo(
            id=user.id, full_name=user.full_name, email=user.email, role=user.role.value,
            avatar_url=user.avatar_url, joined_at=user.created_at,
        ),
        account=AccountStatus(status="active" if user.is_active else "deactivated"),
        presence=Presence(is_online=is_online),
        engagement=Engagement(
            grade=engagement.grade, score=engagement.score,
            headline=engagement.headline, verdict=engagement.verdict,
        ),
        learning_progress=LearningProgress(
            lessons_completed=summary["lessons_completed"],
            lessons_total=summary["lessons_total"],
            completion_pct=summary["completion_pct"],
            status=learning_status,
        ),
        practice=Practice(
            exercises_attempted=summary["exercises_attempted"],
            exercises_correct=summary["exercises_correct"],
            accuracy_pct=summary["accuracy_pct"],
        ),
        consistency=Consistency(streak_days=summary["streak_days"], active_days=summary["active_days"]),
        sessions=Sessions(
            login_count=login_count,
            total_time_seconds=totals["total_login_seconds"] if login_count > 0 else None,
            avg_session_seconds=totals["avg_session_seconds"] if login_count > 0 else None,
            last_login_at=last_account_activity,
        ),
        recent_activity=RecentActivity(learning=learning_events, account=account_events),
        top_lessons=top_lessons,
        recommendation=_recommendation(learning_status, engagement, days_since_learning),
        current_lesson=current_lesson,
    )
