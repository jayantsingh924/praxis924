# Praxis924 — learner activity tracking (session heartbeat + per-lesson time).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.domains.community.models.activity import LessonTimeSpent, UserSession
from app.domains.identity.models.user import User

logger = logging.getLogger("Praxis924.Activity")
router = APIRouter()

# A heartbeat is expected roughly every HEARTBEAT_INTERVAL_SECONDS (see the
# frontend's use-activity-heartbeat hook). Cap the elapsed time credited per
# heartbeat so a suspended laptop / stale tab doesn't inflate time-spent.
_MAX_CREDIT_SECONDS = 120


class HeartbeatRequest(BaseModel):
    session_id: UUID
    lesson_id: Optional[UUID] = None


class SessionEndRequest(BaseModel):
    session_id: UUID


@router.post("/heartbeat")
def heartbeat(
    payload: HeartbeatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Called periodically by the app shell while a tab is visible. Advances
    the session's last-seen time, accumulates its active-time counter, and —
    if the learner is on a lesson page — accumulates time-spent for that
    lesson too. The elapsed-since-last-heartbeat is capped before being
    credited anywhere, so a tab left open but backgrounded for hours (one
    heartbeat on return covering the whole gap) can't inflate either total."""
    session = (
        db.query(UserSession)
        .filter(UserSession.id == payload.session_id, UserSession.user_id == current_user.id)
        .first()
    )
    if not session or session.ended_at:
        return {"ok": False}

    now = datetime.now(timezone.utc)
    elapsed = min((now - session.last_seen_at).total_seconds(), _MAX_CREDIT_SECONDS)
    session.last_seen_at = now
    if elapsed > 0:
        session.active_seconds += int(elapsed)
    db.add(session)

    if payload.lesson_id and elapsed > 0:
        row = (
            db.query(LessonTimeSpent)
            .filter(LessonTimeSpent.user_id == current_user.id, LessonTimeSpent.lesson_id == payload.lesson_id)
            .first()
        )
        if not row:
            row = LessonTimeSpent(user_id=current_user.id, lesson_id=payload.lesson_id, total_seconds=0)
        row.total_seconds += int(elapsed)
        row.last_heartbeat_at = now
        db.add(row)

    db.commit()
    return {"ok": True}


@router.post("/session/end")
def end_session(
    payload: SessionEndRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Called on explicit logout so the session's duration is exact rather
    than bounded by the last heartbeat."""
    session = (
        db.query(UserSession)
        .filter(UserSession.id == payload.session_id, UserSession.user_id == current_user.id)
        .first()
    )
    if session and not session.ended_at:
        now = datetime.now(timezone.utc)
        session.ended_at = now
        session.last_seen_at = now
        db.add(session)
        db.commit()
        # Best-effort — see analytics_events_service (canonical-analytics-events).
        try:
            from app.domains.administration.services.analytics_events_service import analytics_events, SESSION_ENDED
            analytics_events.emit(db, user_id=current_user.id, event_type=SESSION_ENDED, occurred_at=now)
        except Exception:  # noqa: BLE001 - session end succeeding matters more than this log
            logger.exception("session_ended emit failed for user=%s", current_user.id)
    return {"ok": True}
