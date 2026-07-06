from typing import Optional, List, Tuple
from sqlalchemy import or_, func
from sqlalchemy.orm import Session
from app.models.user import User, UserRole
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
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[List[User], int]:
        """Return (page, total) of users filtered by search term, role and active state.

        Search matches email or full name (case-insensitive). Newest users first.
        """
        query = db.query(User)
        if q:
            term = f"%{q.strip()}%"
            query = query.filter(or_(User.email.ilike(term), User.full_name.ilike(term)))
        if role is not None:
            query = query.filter(User.role == role)
        if is_active is not None:
            query = query.filter(User.is_active == is_active)

        total = query.order_by(None).count()
        items = (
            query.order_by(User.created_at.desc())
            .offset(max(0, skip))
            .limit(max(1, min(limit, 200)))
            .all()
        )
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
