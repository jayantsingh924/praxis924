# Praxis924 — admin user-management API (list / create / edit / delete accounts).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from datetime import datetime, timezone
from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.api.deps import require_admin
from app.models.user import User, UserRole
from app.models.progress import LessonProgress, ExerciseAttempt
from app.models.content import ContentItem
from app.models.activity import UserSession, LessonTimeSpent, ONLINE_WINDOW_SECONDS
from app.repositories.user_repository import user_repository
from app.repositories.progress_repository import progress_repository
from app.schemas.user import (
    AdminUserCreate, AdminUserUpdate, AdminUserOut, UserListResponse, UserStats,
)
from app.services.email_service import send_reengagement_email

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
    """Headline counts for the user-management dashboard."""
    _, total = user_repository.list_users(db, limit=1)
    _, active_total = user_repository.list_users(db, is_active=True, limit=1)
    admins = user_repository.count_by_role(db, UserRole.admin)
    return {
        "total": total,
        "admins": admins,
        "learners": total - admins,
        "active": active_total,
        "inactive": total - active_total,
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
    last_active = max(filter(None, [last_attempt, last_completion]), default=None)

    return {
        "summary": summary,
        "recent_completions": recent_completions,
        "last_active": last_active,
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

    now = datetime.now(timezone.utc)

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
            "is_online": s.ended_at is None and (now - s.last_seen_at).total_seconds() < ONLINE_WINDOW_SECONDS,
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
    """Permanently delete an account."""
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
