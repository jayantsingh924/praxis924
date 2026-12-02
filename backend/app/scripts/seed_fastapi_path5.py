# Praxis924 — seed FastAPI Path 5 lesson drafts (human-approved, invariant-first blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# "Securing the Task API with JWT Authentication" — auth-only (per-user ownership is
# Path 6). First path authored AND validated end-to-end by the Curriculum Validation
# Engine (its blueprint is pre-registered in curriculum_validation.BLUEPRINTS).
#
#   python -m app.scripts.seed_fastapi_path5 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

DOMAIN_NAME = "FastAPI"
PATH_NAME = "Securing the Task API with JWT Authentication"
PATH_SLUG = "securing-the-task-api-with-jwt-authentication"

CAPSTONE = (
    "This path SECURES the persistent Task API from Path 4. North star: SECURE THE EXISTING TASK API — "
    "require a logged-in user — WITHOUT CHANGING WHAT THE TASK ENDPOINTS DO. You add authentication to "
    "the SAME application; you do not rebuild it. These invariants are NON-NEGOTIABLE:\n"
    "\n"
    "INVARIANT 1 (Security) — The existing task endpoints (GET/POST/PUT/PATCH/DELETE on /tasks and "
    "/tasks/{task_id}) keep the same URLs, methods, request/response models and status codes. The ONLY "
    "additive change to them is that they now require a valid token and return 401 when it is missing "
    "or invalid.\n"
    "INVARIANT 2 (Authentication Boundary) — The auth system (/auth/* routes, password hashing, tokens, "
    "get_current_user) is a SELF-CONTAINED, reusable concern. The task endpoints CONSUME it via a "
    "dependency; they are not coupled to it. Auth code lives apart from task code so it could be reused "
    "by a future API unchanged.\n"
    "INVARIANT 3 (Passwords) — Passwords are NEVER stored or returned in plaintext. They are hashed with "
    "pwd_context (passlib + bcrypt) on the way in and verified on login; the password hash NEVER appears "
    "in any response model.\n"
    "INVARIANT 4 (Stateless JWT) — Authentication is stateless via JWT: a signed access_token, presented "
    "as a Bearer token in the Authorization header, decoded and verified by a SINGLE get_current_user "
    "dependency (using oauth2_scheme). get_current_user and get_db are the only dependency injection.\n"
    "INVARIANT 5 (Canonical models) — The canonical Task is UNCHANGED: id, title, description (str|None), "
    "completed, priority. A canonical User is ADDED: id (int), email (str), hashed_password (str). There "
    "is NO per-user task ownership and NO user_id foreign key in this path — that is a later path.\n"
    "INVARIANT 6 — Each lesson EXTENDS Path 4; it never rewrites or contradicts it.\n"
    "\n"
    "Use these EXACT names and never rename or invent alternatives: models User, Task, and the Pydantic "
    "UserCreate, UserLogin, UserResponse, Token, TokenData (Task keeps TaskCreate/TaskUpdate/TaskResponse); "
    "tables users and tasks; repositories UserRepository and TaskRepository; routes /auth/register, "
    "/auth/login and /tasks; and the identifiers pwd_context, oauth2_scheme, get_current_user, "
    "access_token, Bearer, Authorization, JWT. Alembic is SECONDARY here — the users table needs a "
    "migration, but migrations are enabling infrastructure, not the focus; the focus is HOW A USER "
    "BECOMES AUTHENTICATED. The stack (FastAPI + repository + SQLAlchemy + PostgreSQL + Alembic) is "
    "unchanged except for adding auth. The learner should feel they secured the same Task API, not built "
    "a new project."
)

EXCLUSIONS = (
    "per-user task ownership, a user_id foreign key on tasks, relationships between tables, roles or "
    "role-based access control, authorization beyond requiring authentication, refresh tokens, OAuth or "
    "social login, password reset or email verification flows, rate limiting, async SQLAlchemy, Docker, "
    "changing the public task endpoints beyond adding the authentication requirement"
)

LESSONS = [
    {
        "title": "Why Authentication? Password Hashing & the User Model",
        "topic": "Why storing plaintext passwords is unacceptable; hashing and verifying with pwd_context "
                 "(passlib + bcrypt); the User SQLAlchemy model (id, email, hashed_password) and an Alembic "
                 "migration for the users table (enabling infrastructure, not the focus).",
        "objective": "Explain why passwords must be hashed, hash/verify with pwd_context, and add a User "
                     "model plus an Alembic migration for the users table.",
        "level": "basic",
    },
    {
        "title": "Registering Users",
        "topic": "The POST /auth/register endpoint: a UserCreate request body, hashing the password with "
                 "pwd_context, storing via UserRepository, and returning a safe UserResponse that never "
                 "includes the password hash.",
        "objective": "Implement POST /auth/register that hashes the password, stores the user via "
                     "UserRepository, and returns a UserResponse without the hash.",
        "level": "basic",
    },
    {
        "title": "Logging In & Issuing a JWT",
        "topic": "The POST /auth/login endpoint: a UserLogin body, verifying the password against the stored "
                 "hash, creating a signed JWT access_token (with an expiry), and returning it as a Token.",
        "objective": "Implement POST /auth/login that verifies the password and returns a signed JWT "
                     "access_token as a Token.",
        "level": "basic",
    },
    {
        "title": "Protecting Routes with get_current_user",
        "topic": "oauth2_scheme (the Bearer scheme), decoding and verifying the JWT into TokenData, loading "
                 "the User, and the get_current_user dependency; adding Depends(get_current_user) to the "
                 "existing task routes — which are otherwise unchanged — and returning 401 on a missing, "
                 "invalid or expired token.",
        "objective": "Build the get_current_user dependency (decode/verify the JWT, load the user) and "
                     "protect the existing task endpoints with it, unchanged except for requiring a token.",
        "level": "intermediate",
    },
    {
        "title": "The Authentication Flow End-to-End",
        "topic": "Following one request through register → login → an authenticated call, and debugging the "
                 "common failures: a missing Bearer header, an invalid or expired token, and a wrong "
                 "password — and the exact status codes (401) each produces.",
        "objective": "Trace the full authentication flow end-to-end and diagnose the common failures "
                     "(missing Bearer, invalid/expired token, wrong password) and their 401 responses.",
        "level": "intermediate",
    },
    {
        "title": "Complete Secured Task API",
        "topic": "Assembling the self-contained auth module (pwd_context, JWT, get_current_user, /auth/*) "
                 "and the protected task endpoints into one secured API: register → login → call protected "
                 "/tasks with a Bearer token; auth is a reusable concern the task API consumes.",
        "objective": "Assemble the complete secured Task API — a self-contained auth module the unchanged "
                     "task endpoints consume via get_current_user — and demonstrate register → login → "
                     "authenticated /tasks.",
        "level": "intermediate",
    },
]


def _raw_content(lesson: dict) -> str:
    return (
        f"path: {PATH_NAME}\n"
        f"lesson: {lesson['title']}\n"
        f"topic: {lesson['topic']}\n"
        f"objective: {lesson['objective']}\n"
        f"capstone: {CAPSTONE}\n"
        f"exclusions: {EXCLUSIONS}\n"
    )


def _reset_generation(db, lesson) -> None:
    db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).delete()
    db.query(Exercise).filter(Exercise.lesson_id == lesson.id).delete()
    lesson.generation_status = GenerationStatus.pending
    lesson.generation_error = None
    lesson.status = ContentStatus.draft


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed FastAPI Path 5 lesson drafts.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; write nothing")
    parser.add_argument("--reseed", action="store_true",
                        help="Overwrite raw_content of existing lessons and reset their generation")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        domain = db.query(Domain).filter(Domain.name == DOMAIN_NAME).first()
        if not domain:
            print(f"Domain {DOMAIN_NAME!r} not found — cannot place the path.")
            return 1

        framework = (
            db.query(Framework)
            .filter(Framework.domain_id == domain.id, Framework.slug == PATH_SLUG)
            .first()
        )
        if not framework:
            order = db.query(Framework).filter(Framework.domain_id == domain.id).count()
            framework = Framework(
                domain_id=domain.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Secure the persistent Task API with JWT authentication (register, login, "
                            "protected routes) without changing the public task endpoints.",
                learning_outcome="Learner can add JWT authentication to an existing FastAPI application "
                                 "without changing its public task API.",
                order_index=order,
            )
            if not args.dry_run:
                db.add(framework)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} path: {PATH_NAME}")

        touched = 0
        for i, lesson in enumerate(LESSONS):
            slug = _slugify(lesson["title"])
            existing = framework.id and db.query(ContentItem).filter(
                ContentItem.framework_id == framework.id, ContentItem.slug == slug
            ).first()
            if existing:
                if not args.reseed:
                    print(f"  L{i+1} exists, skipping (use --reseed to overwrite): {lesson['title']}")
                    continue
                print(f"  {'[dry-run] would reseed' if args.dry_run else 'Reseeding'} L{i+1}: {lesson['title']}")
                if not args.dry_run:
                    existing.raw_content = _raw_content(lesson)
                    existing.topic = lesson["topic"][:255]
                    existing.level = LessonLevel(lesson["level"])
                    _reset_generation(db, existing)
                touched += 1
                continue
            print(f"  {'[dry-run] would create' if args.dry_run else 'Created'} L{i+1}: {lesson['title']}")
            if not args.dry_run:
                db.add(ContentItem(
                    framework_id=framework.id, title=lesson["title"], slug=slug,
                    topic=lesson["topic"][:255], level=LessonLevel(lesson["level"]), order_index=i,
                    content_format="yaml", raw_content=_raw_content(lesson),
                    status=ContentStatus.draft, generation_status=GenerationStatus.pending,
                ))
            touched += 1

        if args.dry_run:
            db.rollback()
            print("\n[dry-run] nothing written.")
        else:
            db.commit()
            print(f"\nDone. {touched} lesson(s) seeded. Framework id: {framework.id}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
