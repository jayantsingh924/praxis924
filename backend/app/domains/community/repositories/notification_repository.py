# Praxis924 — DB access for in-app notifications.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.community.models.notification import Notification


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

    def list_for_user(
        self, db: Session, user_id: UUID, *, before: datetime | None = None, limit: int = 15,
    ) -> list[Notification]:
        """Newest-first page. Pass `before` (the oldest currently-shown created_at)
        to fetch the next, older page — cursor over the indexed created_at column."""
        q = db.query(Notification).filter(Notification.user_id == user_id)
        if before is not None:
            q = q.filter(Notification.created_at < before)
        return q.order_by(Notification.created_at.desc()).limit(max(1, min(limit, 50))).all()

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
            notification.read_at = datetime.now(timezone.utc)
            db.add(notification)
            db.commit()
            db.refresh(notification)
        return notification

    def mark_all_read(self, db: Session, user_id: UUID) -> None:
        (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.read_at.is_(None))
            .update({"read_at": datetime.now(timezone.utc)})
        )
        db.commit()

    def delete_one(self, db: Session, user_id: UUID, notification_id: UUID) -> bool:
        """Dismiss a single notification. Scoped to the caller. Returns True if a row was removed."""
        deleted = (
            db.query(Notification)
            .filter(Notification.id == notification_id, Notification.user_id == user_id)
            .delete()
        )
        db.commit()
        return bool(deleted)

    def delete_all(self, db: Session, user_id: UUID) -> int:
        """Clear all of the caller's notifications. Returns the number removed."""
        deleted = db.query(Notification).filter(Notification.user_id == user_id).delete()
        db.commit()
        return int(deleted or 0)

    def purge_expired(self, db: Session, retention_days: int) -> int:
        """Retention: delete notifications that are BOTH read AND older than the
        window. Unread notifications are never auto-deleted. Returns the count."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
        deleted = (
            db.query(Notification)
            .filter(Notification.read_at.isnot(None), Notification.created_at < cutoff)
            .delete(synchronize_session=False)
        )
        db.commit()
        return int(deleted or 0)


notification_repository = NotificationRepository()
