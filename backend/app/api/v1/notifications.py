# Praxis924 — a learner's own in-app notifications (list + mark read).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.notification_repository import notification_repository
from app.schemas.notification import NotificationListResponse, NotificationOut

router = APIRouter()


@router.get("", response_model=NotificationListResponse)
def list_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    items = notification_repository.list_for_user(db, current_user.id)
    unread_count = notification_repository.unread_count(db, current_user.id)
    return {"items": items, "unread_count": unread_count}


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
