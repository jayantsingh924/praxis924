# Praxis924 — learner-facing search, follow/unfollow, and peer progress viewing.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.follow_repository import follow_repository
from app.repositories.progress_repository import progress_repository
from app.repositories.user_repository import user_repository
from app.services import achievement_service
from app.schemas.social import (
    PublicUserOut, FollowCounts, UserProgressOut, FrameworkProgressOut,
)
from app.schemas.achievement import AchievementOut

router = APIRouter()


def _public_user(user: User, *, is_following: bool = False) -> PublicUserOut:
    return PublicUserOut(
        id=user.id, full_name=user.full_name, avatar_url=user.avatar_url,
        target_role=user.target_role, is_following=is_following,
    )


@router.get("/search", response_model=list[PublicUserOut])
def search_users(
    q: str = Query(..., min_length=2, description="Name or email fragment"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Find other learners by name or email (self excluded), annotated with
    whether the caller already follows each result."""
    users = follow_repository.search_users(db, q, exclude_user_id=current_user.id)
    following = follow_repository.following_ids(db, current_user.id)
    return [_public_user(u, is_following=u.id in following) for u in users]


@router.get("/me/counts", response_model=FollowCounts)
def my_follow_counts(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return follow_repository.counts(db, current_user.id)


@router.get("/{user_id}", response_model=PublicUserOut)
def get_public_profile(user_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    user = user_repository.get(db, user_id)
    if not user or not user.is_active:
        raise ResourceNotFoundError("User not found")
    return _public_user(user, is_following=follow_repository.is_following(db, current_user.id, user_id))


@router.get("/{user_id}/counts", response_model=FollowCounts)
def user_follow_counts(user_id: UUID, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return follow_repository.counts(db, user_id)


@router.post("/{user_id}/follow", response_model=FollowCounts)
def follow_user(user_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if user_id == current_user.id:
        raise ValidationError("You can't follow yourself")
    target = user_repository.get(db, user_id)
    if not target or not target.is_active:
        raise ResourceNotFoundError("User not found")
    follow_repository.follow(db, current_user.id, user_id)
    achievement_service.sync_achievements(db, user_id)  # e.g. "first_follower" for the followee
    return follow_repository.counts(db, user_id)


@router.delete("/{user_id}/follow", response_model=FollowCounts)
def unfollow_user(user_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    follow_repository.unfollow(db, current_user.id, user_id)
    return follow_repository.counts(db, user_id)


@router.delete("/me/followers/{follower_id}", response_model=FollowCounts)
def remove_follower(follower_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Remove someone who follows the caller (Instagram-style 'Remove' on your own
    followers list) — the reverse direction of unfollow."""
    follow_repository.unfollow(db, follower_id, current_user.id)
    return follow_repository.counts(db, current_user.id)


@router.get("/{user_id}/followers", response_model=list[PublicUserOut])
def list_followers(user_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    following = follow_repository.following_ids(db, current_user.id)
    return [_public_user(u, is_following=u.id in following) for u in follow_repository.list_followers(db, user_id)]


@router.get("/{user_id}/following", response_model=list[PublicUserOut])
def list_following(user_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    following = follow_repository.following_ids(db, current_user.id)
    return [_public_user(u, is_following=u.id in following) for u in follow_repository.list_following(db, user_id)]


@router.get("/{user_id}/achievements", response_model=list[AchievementOut])
def get_user_achievements(user_id: UUID, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """A learner's achievement catalog — public by design, same as course progress."""
    user = user_repository.get(db, user_id)
    if not user or not user.is_active:
        raise ResourceNotFoundError("User not found")
    return achievement_service.list_achievements(db, user_id)


@router.get("/{user_id}/progress", response_model=UserProgressOut)
def get_user_progress(user_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """A learner's course-wise progress — public by design (MVP has no privacy toggle)."""
    user = user_repository.get(db, user_id)
    if not user or not user.is_active:
        raise ResourceNotFoundError("User not found")
    overall = progress_repository.summary(db, user_id)
    courses = progress_repository.framework_progress(db, user_id)
    return UserProgressOut(
        user=_public_user(user, is_following=follow_repository.is_following(db, current_user.id, user_id)),
        overall=overall,
        courses=[FrameworkProgressOut(**c) for c in courses],
    )
