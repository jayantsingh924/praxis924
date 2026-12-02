# Praxis924 — a learner's own in-app notifications (list + read + clear).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError
from app.api.deps import get_current_user
from app.domains.identity.models.user import User
from app.domains.community.repositories.notification_repository import notification_repository
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.community.schemas.notification import NotificationListResponse, NotificationOut

router = APIRouter()


@router.get("", response_model=NotificationListResponse)
def list_notifications(
    before: datetime | None = Query(default=None),
    limit: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    rows = notification_repository.list_for_user(db, current_user.id, before=before, limit=limit)
    unread_count = notification_repository.unread_count(db, current_user.id)
    actor_cache: dict = {}
    items = []
    for n in rows:
        actor_name = None
        actor_avatar = None
        if n.actor_id:
            if n.actor_id not in actor_cache:
                actor_cache[n.actor_id] = user_repository.get(db, n.actor_id)
            actor = actor_cache[n.actor_id]
            if actor:
                actor_name = actor.full_name
                actor_avatar = actor.avatar_url
        if not actor_name:
            actor_name = (n.payload or {}).get("actor_name")
        items.append(NotificationOut(
            id=n.id, type=n.type, actor_id=n.actor_id,
            actor_name=actor_name, actor_avatar_url=actor_avatar,
            payload=n.payload or {}, read_at=n.read_at, created_at=n.created_at,
        ))
    # A cursor for the next (older) page — only when this page was full.
    next_before = rows[-1].created_at if len(rows) == limit else None
    return {"items": items, "unread_count": unread_count, "next_before": next_before}


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    notification = notification_repository.mark_read(db, current_user.id, notification_id)
    if not notification:
        raise ResourceNotFoundError("Notification not found")
    return notification


@router.patch("/read-all")
def mark_all_notifications_read(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    notification_repository.mark_all_read(db, current_user.id)
    return {"status": "ok"}


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
def dismiss_notification(
    notification_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    notification_repository.delete_one(db, current_user.id, notification_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_all_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    notification_repository.delete_all(db, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
