# Praxis924 — learner-facing search, follow/unfollow, and peer progress viewing.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.api.deps import get_current_user
from app.domains.learning.models.challenge import ChallengeAttempt
from app.domains.curriculum.models.content import ContentItem
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import User
from app.domains.community.repositories.follow_repository import follow_repository
from app.domains.learning.repositories.progress_repository import progress_repository
from app.domains.identity.repositories.user_repository import user_repository
from app.domains.learning.services import achievement_service
from app.domains.community.services import notification_service
from app.integrations.email.email_service import send_new_follower_email
from app.domains.community.schemas.social import PublicUserOut, FollowCounts, UserProgressOut, FrameworkProgressOut, FeedItemOut, PeopleListResponse, LeaderboardEntryOut, LeaderboardProgressOut
from app.domains.learning.schemas.achievement import AchievementOut

# Feed is capped, not paginated — an MVP "recent activity" list, not a full history.
_FEED_LIMIT = 30

router = APIRouter()


def _public_user(user: User, *, is_following: bool = False, follows_me: bool = False) -> PublicUserOut:
    return PublicUserOut(
        id=user.id, full_name=user.full_name, avatar_url=user.avatar_url,
        target_role=user.target_role, is_following=is_following, follows_me=follows_me,
    )


@router.get("/search", response_model=PeopleListResponse)
def search_users(
    q: Optional[str] = Query(None, min_length=2, description="Optional name/email filter"),
    skip: int = Query(0, ge=0),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Browse other active learners (self excluded), annotated with whether the
    caller already follows each result. With no `q`, returns the full
    (paginated) roster — the People tab's default view; with `q`, filters by
    name/email as before."""
    users, total = follow_repository.search_users(
        db, q, exclude_user_id=current_user.id, skip=skip, limit=limit,
    )
    following = follow_repository.following_ids(db, current_user.id)
    followers = follow_repository.follower_ids(db, current_user.id)
    return {
        "items": [
            _public_user(u, is_following=u.id in following, follows_me=u.id in followers)
            for u in users
        ],
        "total": total,
    }


@router.get("/me/counts", response_model=FollowCounts)
def my_follow_counts(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return follow_repository.counts(db, current_user.id)


@router.get("/feed", response_model=list[FeedItemOut])
def get_feed(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Recent lesson completions + passed challenges from users the caller
    follows, newest first. Reuses existing progress/challenge data rather than
    a separate activity log. Empty (not an error) if the caller follows no one
    or their followed peers have no qualifying activity.

    Registered before `/{user_id}` — that route has no explicit `:uuid` path
    converter, so it would otherwise shadow the literal `/feed` segment and
    422 trying to parse "feed" as a UUID."""
    following = follow_repository.following_ids(db, current_user.id)
    if not following:
        return []

    users_by_id = {u.id: u for u in db.query(User).filter(User.id.in_(following)).all()}

    completions = (
        db.query(LessonProgress.user_id, LessonProgress.lesson_id, ContentItem.title, LessonProgress.completed_at)
        .join(ContentItem, LessonProgress.lesson_id == ContentItem.id)
        .filter(LessonProgress.user_id.in_(following), LessonProgress.completed.is_(True))
        .order_by(LessonProgress.completed_at.desc())
        .limit(_FEED_LIMIT)
        .all()
    )
    challenge_passes = (
        db.query(ChallengeAttempt.user_id, ChallengeAttempt.lesson_id, ContentItem.title, ChallengeAttempt.created_at)
        .join(ContentItem, ChallengeAttempt.lesson_id == ContentItem.id)
        .filter(ChallengeAttempt.user_id.in_(following), ChallengeAttempt.passed.is_(True))
        .order_by(ChallengeAttempt.created_at.desc())
        .limit(_FEED_LIMIT)
        .all()
    )

    items = [
        FeedItemOut(
            kind="lesson_completed", user=_public_user(users_by_id[uid], is_following=True),
            lesson_id=lesson_id, lesson_title=title, at=at,
        )
        for uid, lesson_id, title, at in completions
        if at is not None and uid in users_by_id
    ] + [
        FeedItemOut(
            kind="challenge_passed", user=_public_user(users_by_id[uid], is_following=True),
            lesson_id=lesson_id, lesson_title=title, at=at,
        )
        for uid, lesson_id, title, at in challenge_passes
        if uid in users_by_id
    ]
    items.sort(key=lambda i: i.at, reverse=True)
    return items[:_FEED_LIMIT]


@router.get("/leaderboard", response_model=list[LeaderboardEntryOut])
def get_leaderboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """The caller plus everyone they follow, ranked by completion.

    Replaces the dashboard's old N+1 — it used to call `/{user_id}/progress` once
    per followed user, so following 30 people meant 30 requests. This resolves the
    whole board in a fixed number of queries (see
    progress_repository.leaderboard_summaries).

    Registered before `/{user_id}` for the same reason as `/feed`: that route has
    no `:uuid` converter, so it would shadow this literal segment and 422 trying
    to parse "leaderboard" as a UUID.
    """
    following = follow_repository.list_following(db, current_user.id)
    people = [current_user, *following]
    stats = progress_repository.leaderboard_summaries(db, [u.id for u in people])

    entries = [
        LeaderboardEntryOut(
            user=_public_user(u, is_following=u.id != current_user.id),
            is_self=u.id == current_user.id,
            progress=LeaderboardProgressOut(**stats[u.id]),
        )
        for u in people
        if u.id in stats
    ]
    # Completion first, lessons as the tiebreak — two people at 40% aren't equal
    # if one has done twice the lessons.
    entries.sort(key=lambda e: (e.progress.completion_pct, e.progress.lessons_completed), reverse=True)
    return entries


@router.get("/{user_id}", response_model=PublicUserOut)
def get_public_profile(user_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    user = user_repository.get(db, user_id)
    if not user or not user.is_active:
        raise ResourceNotFoundError("User not found")
    return _public_user(
        user,
        is_following=follow_repository.is_following(db, current_user.id, user_id),
        follows_me=follow_repository.is_following(db, user_id, current_user.id),
    )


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
    achievement_service.sync_achievements_and_notify(db, user_id)  # e.g. "first_follower" for the followee
    notification_service.notify_follow(db, actor=current_user, recipient_id=user_id)
    send_new_follower_email(target.email, target.full_name, follower_name=current_user.full_name)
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
