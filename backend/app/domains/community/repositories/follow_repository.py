# Praxis924 — DB access for learner-to-learner follows.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.domains.community.models.follow import UserFollow
from app.domains.identity.models.user import User


class FollowRepository:
    def is_following(self, db: Session, follower_id: UUID, followee_id: UUID) -> bool:
        return db.query(
            db.query(UserFollow)
            .filter(UserFollow.follower_id == follower_id, UserFollow.followee_id == followee_id)
            .exists()
        ).scalar()

    def mutually_follow(self, db: Session, a_id: UUID, b_id: UUID) -> bool:
        """True iff a and b each follow the other — the gate for direct messaging."""
        return self.is_following(db, a_id, b_id) and self.is_following(db, b_id, a_id)

    def follow(self, db: Session, follower_id: UUID, followee_id: UUID) -> None:
        if follower_id == followee_id or self.is_following(db, follower_id, followee_id):
            return
        db.add(UserFollow(follower_id=follower_id, followee_id=followee_id))
        db.commit()

    def unfollow(self, db: Session, follower_id: UUID, followee_id: UUID) -> None:
        db.query(UserFollow).filter(
            UserFollow.follower_id == follower_id, UserFollow.followee_id == followee_id,
        ).delete()
        db.commit()

    def counts(self, db: Session, user_id: UUID) -> dict:
        followers = db.query(func.count(UserFollow.id)).filter(UserFollow.followee_id == user_id).scalar() or 0
        following = db.query(func.count(UserFollow.id)).filter(UserFollow.follower_id == user_id).scalar() or 0
        return {"followers": followers, "following": following}

    def following_ids(self, db: Session, follower_id: UUID) -> set:
        rows = db.query(UserFollow.followee_id).filter(UserFollow.follower_id == follower_id).all()
        return {r[0] for r in rows}

    def follower_ids(self, db: Session, user_id: UUID) -> set:
        """Ids of users who follow `user_id` (the reverse of following_ids)."""
        rows = db.query(UserFollow.follower_id).filter(UserFollow.followee_id == user_id).all()
        return {r[0] for r in rows}

    def list_following(self, db: Session, user_id: UUID) -> list[User]:
        return (
            db.query(User)
            .join(UserFollow, UserFollow.followee_id == User.id)
            .filter(UserFollow.follower_id == user_id)
            .order_by(User.full_name)
            .all()
        )

    def list_followers(self, db: Session, user_id: UUID) -> list[User]:
        return (
            db.query(User)
            .join(UserFollow, UserFollow.follower_id == User.id)
            .filter(UserFollow.followee_id == user_id)
            .order_by(User.full_name)
            .all()
        )

    def search_users(
        self, db: Session, query: Optional[str], exclude_user_id: UUID,
        *, skip: int = 0, limit: int = 30,
    ) -> Tuple[List[User], int]:
        """Browse/search other active learners. With no `query`, returns the
        full (paginated) roster — People tab default view; with a query,
        filters by name/email as before."""
        q = db.query(User).filter(User.id != exclude_user_id, User.is_active.is_(True))
        if query:
            like = f"%{query.strip()}%"
            q = q.filter(or_(User.full_name.ilike(like), User.email.ilike(like)))

        total = q.order_by(None).count()
        items = (
            q.order_by(User.full_name)
            .offset(max(0, skip))
            .limit(max(1, min(limit, 100)))
            .all()
        )
        return items, total


follow_repository = FollowRepository()
