# Praxis924 — DB access for Web Push subscriptions.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.community.models.push_subscription import PushSubscription


class PushSubscriptionRepository:
    def upsert(self, db: Session, *, user_id: UUID, endpoint: str, p256dh: str, auth: str) -> PushSubscription:
        existing = (
            db.query(PushSubscription)
            .filter(PushSubscription.user_id == user_id, PushSubscription.endpoint == endpoint)
            .first()
        )
        if existing:
            existing.p256dh = p256dh
            existing.auth = auth
        else:
            existing = PushSubscription(user_id=user_id, endpoint=endpoint, p256dh=p256dh, auth=auth)
            db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing

    def delete_by_endpoint(self, db: Session, *, user_id: UUID, endpoint: str) -> bool:
        deleted = (
            db.query(PushSubscription)
            .filter(PushSubscription.user_id == user_id, PushSubscription.endpoint == endpoint)
            .delete()
        )
        db.commit()
        return bool(deleted)

    def list_for_user(self, db: Session, user_id: UUID) -> list[PushSubscription]:
        return db.query(PushSubscription).filter(PushSubscription.user_id == user_id).all()

    def delete(self, db: Session, subscription_id) -> None:
        db.query(PushSubscription).filter(PushSubscription.id == subscription_id).delete()
        db.commit()


push_subscription_repository = PushSubscriptionRepository()
