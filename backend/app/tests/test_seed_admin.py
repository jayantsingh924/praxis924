# Praxis924 — startup admin seeding never inserts a second row for an existing address.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
from sqlalchemy import func

from app.core.config import settings
from app.core.security import get_password_hash, verify_password
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.identity.services import seed

EMAIL = "seed-admin-test@example.com"


def _configure(monkeypatch, email=EMAIL, password="Admin#Seed924"):
    monkeypatch.setattr(settings, "ADMIN_EMAIL", email)
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", password)


def _rows(db, email=EMAIL):
    return db.query(User).filter(func.lower(User.email) == email.lower()).all()


def _existing(db, email=EMAIL, role=UserRole.user, password="Original#Pass1"):
    u = User(email=email, password_hash=get_password_hash(password), full_name="Already Here",
             role=role, experience_level=ExperienceLevel.fresher, target_role="x")
    db.add(u)
    db.commit()
    return u


def test_seeds_the_admin_once_when_absent(db_session, monkeypatch):
    _configure(monkeypatch)
    seed.seed_admin(db_session)
    seed.seed_admin(db_session)   # a second startup
    rows = _rows(db_session)
    assert len(rows) == 1
    assert rows[0].role == UserRole.admin and rows[0].email_verified


def test_an_existing_user_is_kept_not_reinserted(db_session, monkeypatch):
    _existing(db_session)
    _configure(monkeypatch)
    seed.seed_admin(db_session)
    rows = _rows(db_session)
    assert len(rows) == 1, "the address already exists — no fresh insert"
    assert rows[0].role == UserRole.admin, "it is promoted instead"
    assert verify_password("Original#Pass1", rows[0].password_hash), "its password is untouched"


def test_case_differences_do_not_create_a_duplicate(db_session, monkeypatch):
    _existing(db_session, role=UserRole.admin)
    _configure(monkeypatch, email=EMAIL.upper())
    seed.seed_admin(db_session)
    assert len(_rows(db_session)) == 1


def test_losing_an_insert_race_is_not_a_startup_failure(db_session, monkeypatch):
    # Another process inserted the admin between our lookup and our insert: the lookup
    # saw nothing, the insert hits the unique constraint. That must not raise.
    _existing(db_session, role=UserRole.admin)
    _configure(monkeypatch)
    monkeypatch.setattr(seed, "_find_by_email", lambda db, email: None)
    seed.seed_admin(db_session)   # no exception
