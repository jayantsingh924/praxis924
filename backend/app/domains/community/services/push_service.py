# Praxis924 — Web Push delivery (VAPID via pywebpush).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
import logging
from uuid import UUID

from pywebpush import WebPushException, webpush
from sqlalchemy.orm import Session

from app.core.config import settings
from app.domains.community.repositories.push_subscription_repository import push_subscription_repository

logger = logging.getLogger("Praxis924.Push")


def send_to_user(db: Session, user_id: UUID, *, title: str, body: str, url: str = "/dashboard") -> None:
    """Push `title`/`body`/`url` to every subscription the user has. Without
    VAPID_PRIVATE_KEY configured, this is a dev fallback: logged, not sent —
    same pattern as SMTP/LLM providers degrading when no key is set. A 404/410
    from the push service means the subscription expired; that row is deleted."""
    if not settings.VAPID_PRIVATE_KEY:
        logger.info("VAPID not configured — dev fallback, logging push instead of sending.\nUser: %s\nTitle: %s\n%s", user_id, title, body)
        return

    subscriptions = push_subscription_repository.list_for_user(db, user_id)
    payload = json.dumps({"title": title, "body": body, "url": url})

    for sub in subscriptions:
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=payload,
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={"sub": settings.VAPID_SUBJECT},
            )
        except WebPushException as e:
            status_code = getattr(e.response, "status_code", None)
            if status_code in (404, 410):
                push_subscription_repository.delete(db, sub.id)
            else:
                logger.warning("Push delivery failed for subscription %s: %s", sub.id, e)
