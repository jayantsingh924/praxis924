# Praxis924 — admin platform-analytics API (users, content, engagement).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timedelta, date, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import require_admin
from app.domains.identity.models.user import User, UserRole
from app.domains.learning.models.progress import LessonProgress, ExerciseAttempt
from app.domains.community.models.activity import UserSession
from app.domains.curriculum.models.content import Technology, Framework, ContentItem, ContentStatus, GenerationStatus
from app.domains.administration.schemas.active_learners import ActiveLearnersResponse
from app.domains.administration.schemas.learning_kpi_drilldowns import RecentAttemptsResponse, RecentCompletionsResponse
from app.domains.administration.schemas.analytics_trends import TrendsResponse
from app.domains.administration.services import analytics_metrics_service as metrics

router = APIRouter()

TREND_DAYS = 30  # daily series length for the dashboard trend charts
# Widened from 14: the platform has ~30 days of signup and session history, and at 14
# days the charts cut off most of it. 30 daily points still read cleanly as an area
# chart (they did not as 14 fat bars).


def _daily_counts(rows: list[tuple[date, int]], days: int = TREND_DAYS) -> list[dict]:
    """Fill a {date -> count} query result into a dense last-N-days series.
    Normalizes both sides to an ISO date STRING before the lookup — `func.date(...)`
    returns a real `date` object on Postgres but a plain string on SQLite, and
    keying by the raw value silently returned 0 for every day under SQLite (see
    `analytics_metrics_service._dense_day_series`, which this mirrors)."""
    def _iso(d) -> str:
        return d.isoformat() if hasattr(d, "isoformat") else str(d)

    by_day = {_iso(d): c for d, c in rows}
    today = datetime.now(timezone.utc).date()
    return [
        {"date": (iso := (today - timedelta(days=offset)).isoformat()),
         "count": by_day.get(iso, 0)}
        for offset in range(days - 1, -1, -1)
    ]


@router.get("/overview")
def analytics_overview(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Everything the admin analytics dashboard shows, in one round trip:
    user/content headcounts, engagement totals, 14-day signup & activity trends,
    most-completed lessons, and the latest signups."""
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    trend_start = now - timedelta(days=TREND_DAYS)

    # ---- Users ----
    total_users = db.query(func.count(User.id)).scalar() or 0
    active_users = db.query(func.count(User.id)).filter(User.is_active.is_(True)).scalar() or 0
    admins = db.query(func.count(User.id)).filter(User.role == UserRole.admin).scalar() or 0
    new_users_7d = db.query(func.count(User.id)).filter(User.created_at >= week_ago).scalar() or 0

    # ---- Content ----
    technologies = db.query(func.count(Technology.id)).scalar() or 0
    frameworks = db.query(func.count(Framework.id)).scalar() or 0
    lessons = db.query(func.count(ContentItem.id)).scalar() or 0
    published = (
        db.query(func.count(ContentItem.id))
        .filter(ContentItem.status == ContentStatus.published)
        .scalar() or 0
    )
    generated = (
        db.query(func.count(ContentItem.id))
        .filter(ContentItem.generation_status == GenerationStatus.generated)
        .scalar() or 0
    )

    # ---- Engagement ----
    # `completions`/`completions_7d`/`accuracy_pct`/`active_learners_7d` now all read
    # from the canonical analytics_metrics_service (canonical-analytics-events) instead
    # of one-off inline queries — see that module's docstring for why "active learner"
    # changed from exercise-attempts-only to any learning activity (completion,
    # exercise attempt, or challenge submission). `orphaned_attempts` stays inline: it's
    # a content-integrity signal, not a learner metric, and doesn't belong in the
    # canonical metrics service.
    total_completions = metrics.total_completions(db)
    completions_7d = metrics.completions(db, since=week_ago)
    acc = metrics.accuracy(db)
    attempts = acc["attempts"]
    active_learners_7d = metrics.active_learners_count(db, since=week_ago)
    # Attempts whose exercise no longer exists. `exercise_id` is SET NULL rather
    # than CASCADE so regeneration cannot destroy learner history — orphans are
    # therefore expected and harmless. A SUDDEN JUMP is the signal worth acting
    # on: it means content is churning far more than authoring activity explains.
    # There is no metrics backend in this project, so this rides on the analytics
    # endpoint admins already load rather than introducing one.
    orphaned_attempts = (
        db.query(func.count(ExerciseAttempt.id))
        .filter(ExerciseAttempt.exercise_id.is_(None))
        .scalar() or 0
    )

    # ---- Daily trends (dense series; missing days filled with 0) ----
    # signups/attempts now call the SAME canonical, parameterized-by-days functions
    # the new /trends endpoint uses (admin-learning-kpi-drilldowns's successor,
    # admin-analytics-recharts) — one computation, two callers, never duplicated.
    signups_series = metrics.signups_by_day(db, days=TREND_DAYS)
    activity_series = metrics.attempts_by_day(db, days=TREND_DAYS)
    # Logins per day. Added because sessions are by far the densest engagement signal
    # this platform records — hundreds of them where attempts are still in the tens —
    # and the analytics page charted attempts only. The busiest thing learners
    # actually do was invisible, while a flat zero-line took up half the trends row.
    # Kept here (not promoted into the metrics service or the /trends endpoint):
    # admin-analytics-recharts deliberately does not make this one of the four
    # range-controlled headline charts — a bare login is explicitly not learning
    # activity under the canonical active-learner definition, and charting it
    # alongside "active learners" would undo that distinction. Still returned here,
    # unchanged, so nothing that read this field before loses it.
    login_rows = (
        db.query(func.date(UserSession.login_at), func.count(UserSession.id))
        .filter(UserSession.login_at >= trend_start)
        .group_by(func.date(UserSession.login_at))
        .all()
    )

    # ---- Top lessons by completions ----
    top_rows = (
        db.query(ContentItem.id, ContentItem.title, func.count(LessonProgress.id).label("n"))
        .join(LessonProgress, LessonProgress.lesson_id == ContentItem.id)
        .filter(LessonProgress.completed.is_(True))
        .group_by(ContentItem.id, ContentItem.title)
        .order_by(func.count(LessonProgress.id).desc())
        .limit(5)
        .all()
    )

    # ---- Latest signups ----
    recent_users = (
        db.query(User)
        .order_by(User.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "admins": admins,
            "learners": total_users - admins,
            "new_7d": new_users_7d,
        },
        "content": {
            "technologies": technologies,
            "frameworks": frameworks,
            "lessons": lessons,
            "published": published,
            "generated": generated,
        },
        "engagement": {
            "completions": total_completions,
            "completions_7d": completions_7d,
            "attempts": attempts,
            "accuracy_pct": acc["accuracy_pct"],
            "active_learners_7d": active_learners_7d,
            "orphaned_attempts": orphaned_attempts,
        },
        "signups_by_day": signups_series,
        "activity_by_day": activity_series,
        "logins_by_day": _daily_counts(login_rows),
        "top_lessons": [
            {"lesson_id": str(i), "title": t, "completions": n} for i, t, n in top_rows
        ],
        "recent_users": [
            {
                "id": str(u.id),
                "full_name": u.full_name,
                "email": u.email,
                "role": u.role.value if hasattr(u.role, "value") else u.role,
                "created_at": u.created_at,
            }
            for u in recent_users
        ],
    }


@router.get("/active-learners", response_model=ActiveLearnersResponse)
def active_learners(
    days: int = Query(7, ge=1, le=90, description="Window in days for the 'active' definition"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """admin-active-learners-drilldown: the KPI → list workflow for "Active learners" — the
    first drill-down (of the 8 or so metrics on the overview page) to actually let an admin see
    the learners behind the number. Reuses the SAME canonical `active_learner_ids` definition
    the overview endpoint's `active_learners_7d` uses — this list and that count can never
    disagree about who counts."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    return metrics.active_learners_list(db, since=since, limit=limit, offset=offset)


@router.get("/recent-completions", response_model=RecentCompletionsResponse)
def recent_completions_route(
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """admin-learning-kpi-drilldowns: the KPI → list workflow for "Completions" — individual
    lesson-completion events across EVERY learner, newest first. Distinct from the per-learner
    completions list (already built) and from `top_lessons` (a grouped count, not individual
    events)."""
    return metrics.recent_completions(db, limit=limit, offset=offset)


@router.get("/recent-attempts", response_model=RecentAttemptsResponse)
def recent_attempts_route(
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """admin-learning-kpi-drilldowns: the KPI → list workflow for "Exercise accuracy" —
    individual exercise-attempt events across EVERY learner, newest first, with the exact
    question they saw (same `resolve_attempt_content` snapshot semantics as the per-learner
    `/attempts` endpoint)."""
    return metrics.recent_attempts(db, limit=limit, offset=offset)


_ALLOWED_TREND_WINDOWS = {7, 30, 90}


@router.get("/trends", response_model=TrendsResponse)
def trends_route(
    days: int = Query(30, description="Window in days — 7, 30, or 90 only"),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """admin-analytics-recharts (P1.1): the four range-controlled headline trend series —
    daily active learners, lesson completions, exercise attempts, signups — kept separate
    from /overview so flipping the range selector re-runs only these four queries, not the
    whole dashboard's headline computation. `days` is validated against a fixed 3-value set
    (not an open integer range) because those are the only three windows any UI control here
    offers. NOTE: deliberately `int` + a manual membership check, not `Literal[7, 30, 90]` —
    FastAPI/Pydantic here does not coerce the raw query STRING ("7") before checking Literal
    membership, so every valid window 422'd (caught by this change's own endpoint tests)."""
    if days not in _ALLOWED_TREND_WINDOWS:
        raise HTTPException(status_code=422, detail="days must be one of 7, 30, or 90")
    return {
        "days": days,
        "active_learners_by_day": metrics.active_learners_by_day(db, days=days),
        "completions_by_day": metrics.completions_by_day(db, days=days),
        "attempts_by_day": metrics.attempts_by_day(db, days=days),
        "signups_by_day": metrics.signups_by_day(db, days=days),
    }


@router.get("/ai-usage")
def ai_usage(days: int = Query(7, ge=1, le=90), _: User = Depends(require_admin)):
    """AI cost, calls, run time and top prompts for the last `days` days, read from
    Langfuse (cached 5 minutes). `enabled: false` when tracing is not configured, and an
    `error` string, not an HTTP error, when Langfuse does not answer."""
    from app.integrations.observability.usage import ai_usage as read_usage

    return read_usage(days)
