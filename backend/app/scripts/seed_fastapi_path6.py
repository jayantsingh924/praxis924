# Praxis924 — seed FastAPI Path 6 lesson drafts (human-approved, invariant-first blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# "Relationships & Ownership" — per-user task ownership: the user_id FK deferred from Path 5.
# Extends the secured Task API from Path 5 so every task belongs to a user and the API only
# ever shows/changes the current user's own tasks. Blueprint pre-registered in
# curriculum_validation.BLUEPRINTS.
#
#   python -m app.scripts.seed_fastapi_path6 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

DOMAIN_NAME = "FastAPI"
PATH_NAME = "Relationships & Ownership"
PATH_SLUG = "relationships-and-ownership"

CAPSTONE = (
    "This path gives the secured Task API from Path 5 per-user DATA OWNERSHIP. North star: every Task now "
    "BELONGS TO a User, and the API only ever shows or changes the CURRENT USER'S OWN tasks — no task is "
    "read, updated or deleted without an ownership check. You add ownership to the SAME application; you do "
    "not rebuild it. Ownership is a first-class concern: every lesson asks 'who owns this task, and is the "
    "current user allowed to touch it?'. These invariants are NON-NEGOTIABLE:\n"
    "\n"
    "INVARIANT 1 (Ownership) — Every task is owned by exactly one user: Task gains a user_id foreign key to "
    "users.id, nullable=False. (IMPLEMENTATION CHOICE, not an invariant: this path uses ON DELETE CASCADE so "
    "deleting a user deletes that user's tasks — a valid default, but a future path could choose otherwise, "
    "e.g. with soft-delete; the OWNERSHIP is the invariant, the delete behaviour is a choice.)\n"
    "INVARIANT 2 (Relationship, both directions) — The SQLAlchemy relationship is declared in BOTH "
    "directions with back_populates: User.tasks (a user's tasks) and Task.owner (a task's user). Use these "
    "exact attribute names.\n"
    "INVARIANT 3 (Ownership enforced at the QUERY layer) — Every task query is scoped to the current user "
    "in the repository/DB query (WHERE user_id = current_user.id) — list, get, update AND delete — NOT only "
    "by a check in the route. A single missed route check must not leak another user's data, because the "
    "query itself never returns it.\n"
    "INVARIANT 4 (No cross-user access) — A user can NEVER read or modify another user's task. Requesting a "
    "task that exists but belongs to someone else returns 404 (its existence is not revealed), identical to "
    "a task that does not exist.\n"
    "INVARIANT 5 (Owner comes from the token) — The owning user is ALWAYS resolved via get_current_user "
    "(the Path 5 dependency), NEVER from a client-supplied user_id in the request body or query. On create, "
    "the server sets Task.user_id = current_user.id.\n"
    "INVARIANT 6 — Each lesson EXTENDS Path 5; it never rewrites or contradicts it. The task endpoint URLs, "
    "methods and models are unchanged except that their data is now owner-scoped.\n"
    "\n"
    "Use these EXACT names and never rename or invent alternatives: models User and Task with the "
    "relationship User.tasks and Task.owner; the column Task.user_id (FK -> users.id); tables users and "
    "tasks; repositories TaskRepository (now user-scoped) and UserRepository; the dependency "
    "get_current_user (and get_db); the Pydantic TaskCreate, TaskUpdate, TaskResponse, UserResponse "
    "continue from earlier paths. The canonical Task keeps id, title, description (str|None), completed, "
    "priority and now ADDS user_id. The stack (FastAPI + repository + SQLAlchemy + PostgreSQL + Alembic + "
    "JWT auth) is unchanged except for adding ownership. The learner should feel they added ownership to "
    "the same secured Task API, not built a new project."
)

EXCLUSIONS = (
    "roles or role-based access control (RBAC), permissions beyond ownership, sharing or collaboration on "
    "tasks, assigning a task to another user, teams or organizations, an admin override that sees all "
    "tasks, multi-tenancy beyond per-user ownership, soft-delete, refresh tokens or changes to the auth "
    "flow itself, async SQLAlchemy, Docker, and any new endpoints outside the existing /tasks and /auth "
    "surface"
)

LESSONS = [
    {
        "title": "The Ownership Model",
        "topic": "Why resources belong to users; modelling ownership with a user_id foreign key on Task "
                 "(-> users.id, nullable=False, ON DELETE CASCADE); what a foreign key means and the "
                 "difference between a task with an owner and the un-owned tasks of Path 5.",
        "objective": "Explain per-user ownership and add a user_id foreign key (users.id, NOT NULL, ON "
                     "DELETE CASCADE) to the Task model.",
        "level": "basic",
    },
    {
        "title": "The Relationship",
        "topic": "Declaring the SQLAlchemy relationship in both directions with back_populates: User.tasks "
                 "and Task.owner; what relationship() adds over the raw foreign key; navigating from a user "
                 "to their tasks and from a task to its owner.",
        "objective": "Declare the bidirectional SQLAlchemy relationship (User.tasks <-> Task.owner) with "
                     "back_populates and navigate it in both directions.",
        "level": "basic",
    },
    {
        "title": "Scoping Reads to the Owner",
        "topic": "Making list and get owner-scoped in TaskRepository: every read filters WHERE user_id = "
                 "current_user.id, so GET /tasks returns only the caller's tasks and GET /tasks/{id} for "
                 "someone else's task returns 404. Ownership enforced in the query, not the route.",
        "objective": "Scope list and get to the current user in the repository query so reads only ever "
                     "return the caller's tasks and a foreign task returns 404.",
        "level": "intermediate",
    },
    {
        "title": "Scoping Writes",
        "topic": "Owner-scoping the writes: POST sets Task.user_id = current_user.id from the token (never "
                 "from the body); PUT/PATCH/DELETE only affect a task the caller owns — a foreign task "
                 "returns 404 — by filtering the update/delete query on user_id, not just checking in the "
                 "route.",
        "objective": "Scope create/update/delete to the owner: create sets the owner from the token, and "
                     "update/delete only touch the caller's own task (else 404).",
        "level": "intermediate",
    },
    {
        "title": "Evolving the Schema",
        "topic": "An Alembic migration (continuing Path 4) that adds the user_id foreign key to the existing "
                 "tasks table — a nullable=False FK with ON DELETE CASCADE — and handles existing rows; why "
                 "this is an ALTER the app's create_all cannot do, and using server_default/backfill safely.",
        "objective": "Write an Alembic migration that adds the user_id foreign key (NOT NULL, ON DELETE "
                     "CASCADE) to the existing tasks table and handles pre-existing rows.",
        "level": "intermediate",
    },
    {
        "title": "The Owned Task API",
        "topic": "Assembling per-user ownership end-to-end: the user_id FK, the User.tasks/Task.owner "
                 "relationship, and owner-scoped reads and writes, on top of Path 5's authentication — "
                 "register -> login -> each user sees and changes ONLY their own tasks, foreign tasks 404.",
        "objective": "Assemble the fully owner-scoped, authenticated Task API end-to-end and demonstrate "
                     "that each user only sees and changes their own tasks (foreign tasks 404).",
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
    parser = argparse.ArgumentParser(description="Seed FastAPI Path 6 lesson drafts.")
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
                description="Give the secured Task API per-user ownership — a user_id foreign key, the "
                            "User/Task relationship, and owner-scoped reads and writes.",
                learning_outcome="Learner can model per-user ownership with a foreign key and relationship "
                                 "and scope every read and write to the current user.",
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
