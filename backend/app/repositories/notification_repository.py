# Praxis924 — DB access for in-app notifications.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from datetime import datetime
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.notification import Notification


class NotificationRepository:
    def create(self, db: Session, *, user_id: UUID, type: str, actor_id: UUID | None = None,
               payload: dict | None = None) -> Notification:
        notification = Notification(
            user_id=user_id, actor_id=actor_id, type=type, payload=payload or {},
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        return notification

    def list_for_user(self, db: Session, user_id: UUID, *, limit: int = 50) -> list[Notification]:
        return (
            db.query(Notification)
            .filter(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
            .all()
        )

    def unread_count(self, db: Session, user_id: UUID) -> int:
        return (
            db.query(func.count(Notification.id))
            .filter(Notification.user_id == user_id, Notification.read_at.is_(None))
            .scalar() or 0
        )

    def mark_read(self, db: Session, user_id: UUID, notification_id: UUID) -> Notification | None:
        notification = (
            db.query(Notification)
            .filter(Notification.id == notification_id, Notification.user_id == user_id)
            .first()
        )
        if not notification:
            return None
        if notification.read_at is None:
            notification.read_at = datetime.utcnow()
            db.add(notification)
            db.commit()
            db.refresh(notification)
        return notification

    def mark_all_read(self, db: Session, user_id: UUID) -> None:
        (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.read_at.is_(None))
            .update({"read_at": datetime.utcnow()})
        )
        db.commit()


notification_repository = NotificationRepository()
