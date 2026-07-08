# Praxis924 — achievement unlock detection + listing.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.achievement_repository import achievement_repository
from app.repositories.progress_repository import progress_repository
from app.repositories.follow_repository import follow_repository
from app.services.achievement_catalog import ACHIEVEMENT_CATALOG, evaluate_thresholds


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
