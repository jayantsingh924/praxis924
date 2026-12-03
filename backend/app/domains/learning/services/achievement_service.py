# Praxis924 — achievement unlock detection + listing.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging

from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.learning.repositories.achievement_repository import achievement_repository
from app.domains.learning.repositories.progress_repository import progress_repository
from app.domains.community.repositories.follow_repository import follow_repository
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.learning.services.achievement_catalog import ACHIEVEMENT_CATALOG, evaluate_thresholds
from app.integrations.email.email_service import send_achievement_unlocked_email
from app.domains.community.services import push_service

logger = logging.getLogger("Praxis924.Achievements")


def sync_achievements(db: Session, user_id: UUID) -> list:
    """Check current stats against catalog thresholds and persist any newly met
    achievement. Returns the newly unlocked keys (empty if none)."""
    summary = progress_repository.summary(db, user_id)
    follower_count = follow_repository.counts(db, user_id)["followers"]
    met = evaluate_thresholds(summary, follower_count)
    existing = set(achievement_repository.unlocked_map(db, user_id).keys())
    new_keys = met - existing
    if new_keys:
        achievement_repository.unlock_many(db, user_id, new_keys)
    return list(new_keys)


def sync_achievements_and_notify(db: Session, user_id: UUID) -> list:
    """Same as `sync_achievements`, plus emails the user for each newly unlocked
    achievement. Use this at action call sites (lesson complete, exercise
    attempt, follow) — NOT from `list_achievements`, which calls the plain
    `sync_achievements` on every GET and would otherwise re-email on page load."""
    new_keys = sync_achievements(db, user_id)
    if new_keys:
        user = user_repository.get(db, user_id)
        if user:
            catalog_by_key = {item["key"]: item for item in ACHIEVEMENT_CATALOG}
            for key in new_keys:
                item = catalog_by_key.get(key)
                if item:
                    # BEST-EFFORT, per notification. This runs at action call sites
                    # (exercise attempt, lesson complete) AFTER the learner's write has
                    # committed — and send_email opens a live SMTP connection with no
                    # guard when SMTP is configured, so one refused recipient 500'd the
                    # whole attempt endpoint over an email (pre-Sprint-2 gate, prod-only:
                    # the crossing attempt unlocks the account's FIRST achievement,
                    # i.e. its first email). The unlock row is already persisted above;
                    # a failed notification loses a nicety, never the learner's action.
                    try:
                        send_achievement_unlocked_email(user.email, user.full_name, label=item["label"], description=item["description"])
                    except Exception:  # noqa: BLE001 - notification, never the action
                        logger.exception("achievement email failed for %s (%s) — unlock persisted, continuing", user_id, key)
                    try:
                        push_service.send_to_user(
                            db, user_id,
                            title="Achievement unlocked!",
                            body=item["label"],
                            url="/progress",
                        )
                    except Exception:  # noqa: BLE001 - notification, never the action
                        logger.exception("achievement push failed for %s (%s) — unlock persisted, continuing", user_id, key)
    return new_keys


def list_achievements(db: Session, user_id: UUID) -> list[dict]:
    """Full catalog annotated with unlocked + unlocked_at, syncing first so this
    always reflects the latest stats even if a trigger point was missed."""
    sync_achievements(db, user_id)
    unlocked = achievement_repository.unlocked_map(db, user_id)
    return [
        {
            **item,
            "unlocked": item["key"] in unlocked,
            "unlocked_at": unlocked[item["key"]].unlocked_at if item["key"] in unlocked else None,
        }
        for item in ACHIEVEMENT_CATALOG
    ]
