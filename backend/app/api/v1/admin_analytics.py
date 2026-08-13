# Praxis924 — admin platform-analytics API (users, content, engagement).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from datetime import datetime, timedelta, date, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import require_admin
from app.models.user import User, UserRole
from app.models.progress import LessonProgress, ExerciseAttempt
from app.models.activity import UserSession
from app.models.content import (
    Technology, Framework, ContentItem, ContentStatus, GenerationStatus,
)

router = APIRouter()

TREND_DAYS = 30  # daily series length for the dashboard trend charts
# Widened from 14: the platform has ~30 days of signup and session history, and at 14
# days the charts cut off most of it. 30 daily points still read cleanly as an area
# chart (they did not as 14 fat bars).


def _daily_counts(rows: list[tuple[date, int]], days: int = TREND_DAYS) -> list[dict]:
    """Fill a {date -> count} query result into a dense last-N-days series."""
    by_day = {d: c for d, c in rows}
    today = datetime.now(timezone.utc).date()
    return [
        {"date": (today - timedelta(days=offset)).isoformat(),
         "count": by_day.get(today - timedelta(days=offset), 0)}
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
    completions = (
        db.query(func.count(LessonProgress.id))
        .filter(LessonProgress.completed.is_(True))
        .scalar() or 0
    )
    attempts = db.query(func.count(ExerciseAttempt.id)).scalar() or 0
    correct = (
        db.query(func.count(ExerciseAttempt.id))
        .filter(ExerciseAttempt.is_correct.is_(True))
        .scalar() or 0
    )
    active_learners_7d = (
        db.query(func.count(func.distinct(ExerciseAttempt.user_id)))
        .filter(ExerciseAttempt.created_at >= week_ago)
        .scalar() or 0
    )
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
    completions_7d = (
        db.query(func.count(LessonProgress.id))
        .filter(LessonProgress.completed.is_(True), LessonProgress.completed_at >= week_ago)
        .scalar() or 0
    )

    # ---- Daily trends (dense series; missing days filled with 0) ----
    signup_rows = (
        db.query(func.date(User.created_at), func.count(User.id))
        .filter(User.created_at >= trend_start)
        .group_by(func.date(User.created_at))
        .all()
    )
    activity_rows = (
        db.query(func.date(ExerciseAttempt.created_at), func.count(ExerciseAttempt.id))
        .filter(ExerciseAttempt.created_at >= trend_start)
        .group_by(func.date(ExerciseAttempt.created_at))
        .all()
    )
    # Logins per day. Added because sessions are by far the densest engagement signal
    # this platform records — hundreds of them where attempts are still in the tens —
    # and the analytics page charted attempts only. The busiest thing learners
    # actually do was invisible, while a flat zero-line took up half the trends row.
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
            "completions": completions,
            "completions_7d": completions_7d,
            "attempts": attempts,
            "accuracy_pct": round(100 * correct / attempts) if attempts else 0,
            "active_learners_7d": active_learners_7d,
            "orphaned_attempts": orphaned_attempts,
        },
        "signups_by_day": _daily_counts(signup_rows),
        "activity_by_day": _daily_counts(activity_rows),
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
