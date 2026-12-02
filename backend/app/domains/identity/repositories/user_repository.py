from datetime import datetime, timedelta, timezone
from typing import Optional, List, Tuple
from sqlalchemy import or_, func
from sqlalchemy.orm import Session
from app.domains.identity.models.user import User, UserRole
from app.domains.community.models.activity import UserSession, ONLINE_WINDOW_SECONDS
from app.core.security import get_password_hash

class UserRepository:
    def get(self, db: Session, user_id: any) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()

    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()

    def create_user(self, db: Session, *, user_in: dict) -> User:
        password = user_in.pop("password")
        password_hash = get_password_hash(password)
        db_obj = User(
            **user_in,
            password_hash=password_hash
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def list_users(
        self,
        db: Session,
        *,
        q: Optional[str] = None,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None,
        is_online: Optional[bool] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[List[User], int]:
        """Return (page, total) of users filtered by search term, role, active state,
        and current online status. Search matches email or full name
        (case-insensitive). Newest users first.

        Online status is derived from each user's most recent still-open
        (`ended_at IS NULL`) `UserSession.last_seen_at`, joined in bulk rather than
        computed per-user, so the list endpoint stays a single query.
        """
        last_seen_subq = (
            db.query(
                UserSession.user_id.label("user_id"),
                func.max(UserSession.last_seen_at).label("last_seen_at"),
            )
            .filter(UserSession.ended_at.is_(None))
            .group_by(UserSession.user_id)
            .subquery()
        )
        online_cutoff = datetime.now(timezone.utc) - timedelta(seconds=ONLINE_WINDOW_SECONDS)

        query = db.query(User, last_seen_subq.c.last_seen_at).outerjoin(
            last_seen_subq, User.id == last_seen_subq.c.user_id
        )
        if q:
            term = f"%{q.strip()}%"
            query = query.filter(or_(User.email.ilike(term), User.full_name.ilike(term)))
        if role is not None:
            query = query.filter(User.role == role)
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        if is_online is True:
            query = query.filter(
                last_seen_subq.c.last_seen_at.isnot(None),
                last_seen_subq.c.last_seen_at >= online_cutoff,
            )
        elif is_online is False:
            query = query.filter(
                or_(
                    last_seen_subq.c.last_seen_at.is_(None),
                    last_seen_subq.c.last_seen_at < online_cutoff,
                )
            )

        total = query.order_by(None).count()
        rows = (
            query.order_by(User.created_at.desc())
            .offset(max(0, skip))
            .limit(max(1, min(limit, 200)))
            .all()
        )
        items = []
        for user, last_seen_at in rows:
            # Not a persisted column — attached for this response only, read by
            # AdminUserOut's from_attributes serialization.
            if last_seen_at is not None:
                last_seen_dt = last_seen_at if last_seen_at.tzinfo is not None else last_seen_at.replace(tzinfo=timezone.utc)
                user.is_online = bool(last_seen_dt >= online_cutoff)
            else:
                user.is_online = False
            items.append(user)
        return items, total

    def count_by_role(self, db: Session, role: UserRole, *, active_only: bool = False) -> int:
        query = db.query(func.count(User.id)).filter(User.role == role)
        if active_only:
            query = query.filter(User.is_active.is_(True))
        return query.scalar() or 0

    def update_user(self, db: Session, user: User, data: dict) -> User:
        """Apply a partial update. If `password` is present it is hashed."""
        password = data.pop("password", None)
        if password:
            user.password_hash = get_password_hash(password)
            # Bump the revocation counter in the SAME write as the new hash, so
            # every token minted against the old password stops working. Doing this
            # anywhere else risks a path that changes the password without revoking
            # — exactly the hole this closes. This is the ONLY writer of
            # token_version; callers must not set it themselves.
            data.pop("token_version", None)
            data.pop("password_changed_at", None)
            user.token_version = (user.token_version or 0) + 1
            user.password_changed_at = datetime.now(timezone.utc)
        for key, value in data.items():
            setattr(user, key, value)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def delete_user(self, db: Session, user: User) -> None:
        db.delete(user)
        db.commit()

user_repository = UserRepository()
