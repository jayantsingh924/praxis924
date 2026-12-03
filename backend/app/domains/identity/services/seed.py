# Praxis924 — startup seeding helpers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import logging
from sqlalchemy.orm import Session
from app.core.config import settings
from app.domains.identity.models.user import ExperienceLevel, UserRole
from app.domains.identity.repositories.user_repository import user_repository

logger = logging.getLogger("Praxis924.Seed")


def seed_admin(db: Session) -> None:
    """Create an admin user from ADMIN_EMAIL / ADMIN_PASSWORD if it doesn't exist.

    If the email already exists but isn't an admin, it is promoted to admin.
    """
    email = settings.ADMIN_EMAIL.strip()
    password = settings.ADMIN_PASSWORD
    if not email or not password:
        return

    existing = user_repository.get_by_email(db, email)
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
    logger.info("Seeded admin user '%s'.", email)
