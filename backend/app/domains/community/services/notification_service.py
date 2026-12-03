# Praxis924 — notification triggers (currently just "new follower").
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.identity.models.user import User
from app.domains.community.repositories.notification_repository import notification_repository
from app.domains.community.services import push_service


def notify_follow(db: Session, *, actor: User, recipient_id: UUID) -> None:
    """Create a "new follower" notification for `recipient_id`. No-op guard for
    self-follow isn't needed here — `social.py` already rejects that before
    calling this."""
    notification_repository.create(
        db,
        user_id=recipient_id,
        actor_id=actor.id,
        type="follow",
        payload={"actor_name": actor.full_name},
    )
    push_service.send_to_user(
        db, recipient_id,
        title="New follower",
        body=f"{actor.full_name} started following you.",
        url="/people",
    )
