# Praxis924 — admin user-management API (list / create / edit / delete accounts).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timezone
from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.api.deps import require_admin
from app.domains.identity.models.user import User, UserRole
from app.domains.learning.models.progress import LessonProgress, ExerciseAttempt
from app.domains.curriculum.models.content import ContentItem
from app.domains.community.models.activity import UserSession, LessonTimeSpent, ONLINE_WINDOW_SECONDS
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.learning.repositories.progress_repository import progress_repository
from app.domains.curriculum.services.exercise_revisions import UNAVAILABLE_QUESTION, resolve_attempt_content
from app.domains.learning.services.learner_report_service import build_learner_report
from app.domains.administration.services.analytics_metrics_service import current_lesson_for_users
from app.domains.identity.schemas.user import AdminUserCreate, AdminUserUpdate, AdminUserOut, UserListResponse, UserStats
from app.domains.learning.schemas.learner_report import LearnerReport
from app.integrations.email.email_service import send_reengagement_email
from app.integrations.observability import tracing

router = APIRouter()


@router.get("", response_model=UserListResponse)
def list_users(
    q: Optional[str] = Query(None, description="Search email or full name"),
    role: Optional[UserRole] = Query(None),
    is_active: Optional[bool] = Query(None),
    is_online: Optional[bool] = Query(None, description="Filter by current online status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Paginated, filterable list of all registered users (newest first)."""
    items, total = user_repository.list_users(
        db, q=q, role=role, is_active=is_active, is_online=is_online, skip=skip, limit=limit
    )
    return {"items": items, "total": total}


@router.get("/stats", response_model=UserStats)
def user_stats(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Headline counts for the user-management dashboard.

    `online_now` reuses the same UserSession/ONLINE_WINDOW_SECONDS signal as this
    page's "Online only" list filter, on purpose: `active` is an account-enabled
    flag that equals `total` for any install that has never deactivated anyone
    (a rare admin action), so it told an admin nothing a Total tile didn't
    already say. Online-right-now genuinely varies moment to moment instead.
    """
    _, total = user_repository.list_users(db, limit=1)
    _, active_total = user_repository.list_users(db, is_active=True, limit=1)
    _, online_total = user_repository.list_users(db, is_online=True, limit=1)
    admins = user_repository.count_by_role(db, UserRole.admin)
    return {
        "total": total,
        "admins": admins,
        "learners": total - admins,
        "active": active_total,
        "inactive": total - active_total,
        "online_now": online_total,
    }


@router.post("", response_model=AdminUserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminUserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a new account (learner or admin)."""
    if user_repository.get_by_email(db, payload.email):
        raise ValidationError("A user with this email already exists")
    data = payload.model_dump()
    return user_repository.create_user(db, user_in=data)


@router.get("/{user_id}", response_model=AdminUserOut)
def get_user(user_id: UUID, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    user = user_repository.get(db, user_id)
    if not user:
        raise ResourceNotFoundError("User not found")
    return user


@router.patch("/{user_id}", response_model=AdminUserOut)
def update_user(
    user_id: UUID,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Update an account. Guards prevent an admin from locking themselves out or
    removing the last remaining admin."""
    user = user_repository.get(db, user_id)
    if not user:
        raise ResourceNotFoundError("User not found")

    # exclude_none: an explicit JSON null for a NOT NULL column (full_name, role,
    # is_active) would otherwise hit the DB and 500 with an IntegrityError.
    data = payload.model_dump(exclude_unset=True, exclude_none=True)
    is_self = user.id == admin.id

    # Prevent losing the last admin (via demotion or deactivation).
    demoting = data.get("role") == UserRole.user and user.role == UserRole.admin
    deactivating = data.get("is_active") is False and user.is_active
    if (demoting or deactivating) and user.role == UserRole.admin:
        remaining = user_repository.count_by_role(db, UserRole.admin, active_only=True)
        if remaining <= 1:
            raise ValidationError("Cannot remove the last active admin")

    # Don't let an admin demote or deactivate their own account.
    if is_self and demoting:
        raise ValidationError("You cannot remove your own admin role")
    if is_self and deactivating:
        raise ValidationError("You cannot deactivate your own account")

    return user_repository.update_user(db, user, data)


def _build_progress_data(db: Session, user_id: UUID) -> dict:
    """Shared by `/progress` and `/report` (`learner-report-card-v2`) so both
    read the exact same summary/last-active computation instead of two
    independent ones that could drift — the defect this change exists to fix."""
    summary = progress_repository.summary(db, user_id)

    recent = (
        db.query(LessonProgress, ContentItem.title)
        .join(ContentItem, LessonProgress.lesson_id == ContentItem.id)
        .filter(LessonProgress.user_id == user_id, LessonProgress.completed.is_(True))
        .order_by(LessonProgress.completed_at.desc())
        .limit(10)
        .all()
    )
    recent_completions = [
        {
            "lesson_id": str(lp.lesson_id),
            "title": title,
            "completed_at": lp.completed_at,
            "challenge_passed": lp.challenge_passed,
        }
        for lp, title in recent
    ]

    last_attempt = (
        db.query(ExerciseAttempt.created_at)
        .filter(ExerciseAttempt.user_id == user_id)
        .order_by(ExerciseAttempt.created_at.desc())
        .limit(1)
        .scalar()
    )
    last_completion = recent[0][0].completed_at if recent else None
    # NB: exercise attempts and lesson completions only — a login is NOT
    # learning activity. This is `last_learning_activity` for the canonical
    # report; never blend a login timestamp into this field (see
    # learner_report_service.compute_engagement's docstring for why).
    last_active = max(filter(None, [last_attempt, last_completion]), default=None)

    return {
        "summary": summary,
        "recent_completions": recent_completions,
        "last_active": last_active,
    }


@router.get("/{user_id}/progress")
def user_progress(
    user_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Learning-progress snapshot for one user: the same summary the learner sees
    (completion %, accuracy, streak) plus their recent lesson completions and
    last-activity timestamp."""
    user = user_repository.get(db, user_id)
    if not user:
        raise ResourceNotFoundError("User not found")
    return _build_progress_data(db, user_id)


def _build_activity_data(db: Session, user_id: UUID) -> dict:
    """Shared by `/activity` and `/report` (`learner-report-card-v2`) — the
    canonical report's `sessions`, `presence.is_online`, and
    `recent_activity` are all sliced from this SAME computation, never a
    second independent query. `/activity`'s own response shape is unchanged."""
    now = datetime.now(timezone.utc)

    def _is_online(s: UserSession) -> bool:
        # Postgres (prod) preserves tzinfo on a DateTime(timezone=True) column;
        # SQLite (tests) does not, and returns a naive datetime on read even
        # though it was written as aware — comparing naive vs. aware raises
        # TypeError. Normalize defensively rather than trust the round trip.
        last_seen = s.last_seen_at
        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=timezone.utc)
        return s.ended_at is None and (now - last_seen).total_seconds() < ONLINE_WINDOW_SECONDS

    # Full session history (unbounded) so totals are correct however old the
    # account is; the display list below is capped separately.
    all_sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user_id)
        .order_by(UserSession.login_at.desc())
        .all()
    )
    # duration_seconds comes from active_seconds (accumulated heartbeat-by-
    # heartbeat, capped per step) rather than (last_seen_at - login_at) — the
    # latter silently counts idle/backgrounded-tab gaps as active time the
    # moment a later heartbeat arrives.
    session_count = len(all_sessions)
    total_login_seconds = sum(s.active_seconds for s in all_sessions)
    avg_session_seconds = int(total_login_seconds / session_count) if session_count else 0
    last_login_at = all_sessions[0].login_at if all_sessions else None

    total_lesson_seconds = (
        db.query(func.sum(LessonTimeSpent.total_seconds))
        .filter(LessonTimeSpent.user_id == user_id)
        .scalar()
    ) or 0

    sessions = all_sessions[:50]
    sessions_out = [
        {
            "id": str(s.id),
            "login_at": s.login_at,
            "last_seen_at": s.last_seen_at,
            "ended_at": s.ended_at,
            "duration_seconds": s.active_seconds,
            "ip_address": s.ip_address,
            "user_agent": s.user_agent,
            "is_online": _is_online(s),
        }
        for s in sessions
    ]

    lesson_time_rows = (
        db.query(LessonTimeSpent, ContentItem.title)
        .join(ContentItem, LessonTimeSpent.lesson_id == ContentItem.id)
        .filter(LessonTimeSpent.user_id == user_id)
        .order_by(LessonTimeSpent.total_seconds.desc())
        .limit(50)
        .all()
    )
    lesson_time_out = [
        {
            "lesson_id": str(lt.lesson_id),
            "title": title,
            "total_seconds": lt.total_seconds,
            "last_heartbeat_at": lt.last_heartbeat_at,
        }
        for lt, title in lesson_time_rows
    ]

    # Unified timeline — merge distinct event kinds into one chronological feed.
    events = []
    for s in sessions:
        events.append({"type": "login", "at": s.login_at, "label": "Logged in", "meta": {"ip": s.ip_address}})
        if s.ended_at:
            events.append({"type": "logout", "at": s.ended_at, "label": "Logged out", "meta": None})

    completions = (
        db.query(LessonProgress, ContentItem.title)
        .join(ContentItem, LessonProgress.lesson_id == ContentItem.id)
        .filter(LessonProgress.user_id == user_id, LessonProgress.completed.is_(True))
        .order_by(LessonProgress.completed_at.desc())
        .limit(50)
        .all()
    )
    for lp, title in completions:
        if lp.completed_at:
            events.append({"type": "lesson_completed", "at": lp.completed_at, "label": f'Completed "{title}"', "meta": None})

    attempts = (
        db.query(ExerciseAttempt)
        .filter(ExerciseAttempt.user_id == user_id)
        .order_by(ExerciseAttempt.created_at.desc())
        .limit(50)
        .all()
    )
    for a in attempts:
        events.append({
            "type": "exercise_attempt",
            "at": a.created_at,
            "label": "Answered an exercise correctly" if a.is_correct else "Answered an exercise incorrectly",
            "meta": None,
        })

    events.sort(key=lambda e: e["at"], reverse=True)

    return {
        "sessions": sessions_out,
        "lesson_time": lesson_time_out,
        "timeline": events[:100],
        "totals": {
            "session_count": session_count,
            "total_login_seconds": total_login_seconds,
            "avg_session_seconds": avg_session_seconds,
            "last_login_at": last_login_at,
            "total_lesson_seconds": int(total_lesson_seconds),
        },
    }


@router.get("/{user_id}/activity")
def user_activity(
    user_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Full tracking report for one learner: login history (with duration and
    IP), time spent per lesson, and a unified chronological activity timeline
    (logins/logouts, lesson completions, exercise attempts)."""
    user = user_repository.get(db, user_id)
    if not user:
        raise ResourceNotFoundError("User not found")
    return _build_activity_data(db, user_id)


@router.get("/{user_id}/report", response_model=LearnerReport)
def user_report(
    user_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """The canonical learner report (`learner-report-card-v2`): account status,
    presence, engagement/risk, learning progress, and recent activity — split
    into learning vs. account events — computed ONCE here so the admin
    dashboard and the downloadable PDF can never again disagree about whether
    a learner is at risk or when they were last active. Composed from the same
    queries `/progress` and `/activity` already run — see
    `_build_progress_data`/`_build_activity_data` above.

    `current_lesson` (admin-active-learners-drilldown) reuses the SAME batched
    helper the active-learners list uses — called here with a single-id list
    so the list and this report can never disagree about "what are they
    working on"."""
    user = user_repository.get(db, user_id)
    if not user:
        raise ResourceNotFoundError("User not found")
    progress_data = _build_progress_data(db, user_id)
    activity_data = _build_activity_data(db, user_id)
    current_lesson = current_lesson_for_users(db, [user_id]).get(user_id)
    return build_learner_report(user, progress_data, activity_data, current_lesson)


@router.get("/{user_id}/attempts")
def user_attempts(
    user_id: UUID,
    lesson_id: Optional[UUID] = Query(None, description="Restrict to one lesson"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """One learner's graded exercise attempts, each with the question they ACTUALLY saw.

    This is the drill-down behind the activity timeline, which could only say
    "Answered an exercise correctly" — true, but useless for working out what a
    learner is struggling with.

    Two rules are load-bearing here, and both are about not rewriting history:

    * **LEFT OUTER JOIN to the lesson.** `ExerciseAttempt.lesson_id` and
      `.exercise_id` are both nullable by design (ADR 0010) — regeneration
      deliberately orphans attempts rather than deleting them. An inner join
      would silently drop those rows, under-reporting what the learner did.

    * **The snapshot is the only source for the question.** `resolve_attempt_content`
      reads the attempt's `exercise_revision_id` and never falls back to the
      exercise's current content: for a slot regenerated since the attempt, live
      content is a *different question*, and nothing in the data marks which those
      are. `snapshot_available: False` (a permanent state for pre-Stage-3 attempts)
      means the client shows UNAVAILABLE_QUESTION instead of a plausible lie.

    NB `resolve_attempt_content` costs one query per attempt, so a full page is
    ~50 extra reads. Left as-is deliberately: batching it would mean
    re-implementing its revision semantics in a second place, and this is an
    admin-only view with a hard `limit` cap of 100.
    """
    user = user_repository.get(db, user_id)
    if not user:
        raise ResourceNotFoundError("User not found")

    q = (
        db.query(ExerciseAttempt, ContentItem.title)
        .outerjoin(ContentItem, ExerciseAttempt.lesson_id == ContentItem.id)
        .filter(ExerciseAttempt.user_id == user_id)
    )
    if lesson_id is not None:
        q = q.filter(ExerciseAttempt.lesson_id == lesson_id)

    total = q.count()
    rows = q.order_by(ExerciseAttempt.created_at.desc()).limit(limit).offset(offset).all()

    attempts = []
    for attempt, lesson_title in rows:
        snapshot = resolve_attempt_content(db, attempt)
        attempts.append({
            "attempt_id": str(attempt.id),
            "lesson_id": str(attempt.lesson_id) if attempt.lesson_id else None,
            # None when the lesson row is gone; the attempt is still real history.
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

    return {"attempts": attempts, "total": total}


@router.post("/{user_id}/send-reengagement-email")
def send_reengagement_email_route(
    user_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Nudge an inactive/returning learner back into the app via email."""
    user = user_repository.get(db, user_id)
    if not user:
        raise ResourceNotFoundError("User not found")
    send_reengagement_email(user.email, user.full_name)
    return {"message": f"Re-engagement email sent to {user.email}."}


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Permanently delete an account, and (in the background) its Langfuse traces."""
    user = user_repository.get(db, user_id)
    if not user:
        raise ResourceNotFoundError("User not found")
    if user.id == admin.id:
        raise ValidationError("You cannot delete your own account")
    if user.role == UserRole.admin:
        remaining = user_repository.count_by_role(db, UserRole.admin, active_only=True)
        if remaining <= 1:
            raise ValidationError("Cannot delete the last active admin")
    user_repository.delete_user(db, user)
    tracing.delete_user_traces(user_id)
