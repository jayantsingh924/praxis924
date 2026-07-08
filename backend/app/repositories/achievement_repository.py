# Praxis924 — DB access for persisted achievement unlocks.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.achievement import UserAchievement


class AchievementRepository:
    def unlocked_map(self, db: Session, user_id: UUID) -> dict:
        rows = db.query(UserAchievement).filter(UserAchievement.user_id == user_id).all()
        return {r.key: r for r in rows}

    def unlock_many(self, db: Session, user_id: UUID, keys: set) -> list[UserAchievement]:
        """Insert rows for keys not already unlocked. Caller is expected to have
        already diffed against `unlocked_map` — this re-checks to stay safe under
        concurrent calls (unique constraint would otherwise raise on a race)."""
        if not keys:
            return []
        existing = {
            r[0] for r in db.query(UserAchievement.key)
            .filter(UserAchievement.user_id == user_id, UserAchievement.key.in_(keys))
            .all()
        }
        rows = [UserAchievement(user_id=user_id, key=k) for k in keys - existing]
        if rows:
            db.add_all(rows)
            db.commit()
        return rows


achievement_repository = AchievementRepository()
