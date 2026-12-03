# Praxis924 — DB access for persisted achievement unlocks.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domains.learning.models.achievement import UserAchievement


class AchievementRepository:
    def unlocked_map(self, db: Session, user_id: UUID) -> dict:
        rows = db.query(UserAchievement).filter(UserAchievement.user_id == user_id).all()
        return {r.key: r for r in rows}

    def unlock_many(self, db: Session, user_id: UUID, keys: set) -> list[UserAchievement]:
        """Insert rows for keys not already unlocked. Caller is expected to have
        already diffed against `unlocked_map`; this re-checks, and then tolerates
        the race the re-check cannot close.

        The SELECT-then-INSERT here is not atomic: two concurrent attempt POSTs
        (a quiz answered quickly, two workers) both compute the same newly-earned
        key, both pass the re-check, and the loser's COMMIT hits
        `uq_user_achievement` — which 500'd the whole attempt endpoint AFTER the
        attempt row was already committed (pre-Sprint-2 gate finding #3,
        2026-08-04, reproduced locally at 6/10 concurrent requests). The
        constraint doing its job is not an error: on collision, fall back to
        per-key inserts and keep only the wins, so the caller emails exactly the
        achievements THIS call unlocked and the loser simply returns fewer."""
        if not keys:
            return []
        existing = {
            r[0] for r in db.query(UserAchievement.key)
            .filter(UserAchievement.user_id == user_id, UserAchievement.key.in_(keys))
            .all()
        }
        fresh = keys - existing
        if not fresh:
            return []
        rows = [UserAchievement(user_id=user_id, key=k) for k in fresh]
        db.add_all(rows)
        try:
            db.commit()
            return rows
        except IntegrityError:
            db.rollback()
        won: list[UserAchievement] = []
        for k in fresh:
            row = UserAchievement(user_id=user_id, key=k)
            db.add(row)
            try:
                db.commit()
                won.append(row)
            except IntegrityError:
                db.rollback()   # a concurrent unlocker owns this key — theirs is valid
        return won


achievement_repository = AchievementRepository()
