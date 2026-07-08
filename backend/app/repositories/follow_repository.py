# Praxis924 — DB access for learner-to-learner follows.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.follow import UserFollow
from app.models.user import User


class FollowRepository:
    def is_following(self, db: Session, follower_id: UUID, followee_id: UUID) -> bool:
        return db.query(
            db.query(UserFollow)
            .filter(UserFollow.follower_id == follower_id, UserFollow.followee_id == followee_id)
            .exists()
        ).scalar()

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

    def search_users(self, db: Session, query: str, exclude_user_id: UUID, limit: int = 20) -> list[User]:
        like = f"%{query.strip()}%"
        return (
            db.query(User)
            .filter(
                User.id != exclude_user_id,
                User.is_active.is_(True),
                or_(User.full_name.ilike(like), User.email.ilike(like)),
            )
            .order_by(User.full_name)
            .limit(limit)
            .all()
        )


follow_repository = FollowRepository()
