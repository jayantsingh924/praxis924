# Praxis924 — startup seeding helpers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.identity.repositories.user_repository import user_repository

logger = logging.getLogger("Praxis924.Seed")


def seed_admin(db: Session) -> None:
    """Create an admin user from ADMIN_EMAIL / ADMIN_PASSWORD if it doesn't exist.

    If the email already exists but isn't an admin, it is promoted to admin. It never
    inserts a second row for an address that is already there: the lookup ignores case
    (``Admin@x.com`` in .env and ``admin@x.com`` in the DB are one person), and an insert
    that loses a race to another process starting at the same moment is treated as
    "already exists", not as a startup failure. The stored password is never overwritten.
    """
    email = settings.ADMIN_EMAIL.strip()
    password = settings.ADMIN_PASSWORD
    if not email or not password:
        return

    existing = _find_by_email(db, email)
    if existing:
        changed = False
        if existing.role != UserRole.admin:
            existing.role = UserRole.admin
            changed = True
            logger.info("Promoted existing user '%s' to admin.", email)
        # The admin address is configured by the operator, not self-asserted by a
        # visitor, so it is verified by definition. Without this, enabling
        # REQUIRE_VERIFIED_EMAIL_FOR_LOGIN locks the admin out of their own
        # console — and recovering needs psql on the box.
        if not existing.email_verified:
            existing.email_verified = True
            changed = True
        if changed:
            db.add(existing)
            db.commit()
        return

    try:
        user_repository.create_user(
            db,
            user_in={
                "email": email,
                "password": password,
                "full_name": settings.ADMIN_FULL_NAME or "Platform Admin",
                "experience_level": ExperienceLevel.senior,
                "target_role": "admin",
                "target_companies": "",
                "role": UserRole.admin,
                # Operator-configured address — see the promotion branch above.
                "email_verified": True,
            },
        )
    except IntegrityError:
        # Another worker/process inserted the same address between our lookup and our
        # insert (users.email is unique). The admin exists — that is the goal.
        db.rollback()
        logger.info("Admin user '%s' already exists; not inserting again.", email)
        return
    logger.info("Seeded admin user '%s'.", email)


def _find_by_email(db: Session, email: str):
    """Case-insensitive lookup, so a differently-cased .env value never seeds a duplicate."""
    return db.query(User).filter(func.lower(User.email) == email.lower()).first()
