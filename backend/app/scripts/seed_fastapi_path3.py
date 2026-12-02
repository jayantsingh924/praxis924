# Praxis924 — seed FastAPI Path 3 lesson drafts (human-approved blueprint, v2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Creates "Persistence with PostgreSQL & SQLAlchemy" and its six lesson DRAFTS under
# the FastAPI domain. Transcribes the human's blueprint verbatim — it does not plan
# a syllabus.
#
# v2 (blueprint strengthened after the first draft taught SQLAlchemy instead of
# evolving the Path 2 application): the north star "replace storage" was too weak,
# so the four invariants below are now baked in as NON-NEGOTIABLE constraints the
# generator sees on every lesson, and DI is relaxed to allow ONLY Depends(get_db).
#
#   python -m app.scripts.seed_fastapi_path3 [--dry-run]
#   python -m app.scripts.seed_fastapi_path3 --reseed   # overwrite raw_content of
#                                                        # existing lessons + reset
#                                                        # their generation to pending

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

DOMAIN_NAME = "FastAPI"
PATH_NAME = "Persistence with PostgreSQL & SQLAlchemy"
PATH_SLUG = "persistence-with-postgresql-and-sqlalchemy"

# The four invariants, stated to EVERY lesson. The first Path 3 draft failed because
# "replace storage" lived only in narrative; here it is a hard contract.
CAPSTONE = (
    "This path EVOLVES the existing Task API from Path 2 ('Building REST APIs with FastAPI'). You are "
    "NOT building a new API — you are replacing ONLY the storage layer of the SAME application. These "
    "four invariants are NON-NEGOTIABLE and every lesson must honour them:\n"
    "\n"
    "INVARIANT 1 — The public REST API stays byte-for-byte compatible with Path 2: the same URLs "
    "(GET /tasks, GET /tasks/{task_id}, POST /tasks, PUT /tasks/{task_id}, PATCH /tasks/{task_id}, "
    "DELETE /tasks/{task_id}), the same HTTP methods, the same JSON request BODIES (never query "
    "parameters), the same response_model, and the same status codes (200; 201 on create; 204 on "
    "delete; 404 when a task is missing, via HTTPException; 422 on invalid input).\n"
    "INVARIANT 2 — Only the storage / repository / persistence layer may change. Everything above it "
    "— the FastAPI routes, the Pydantic request/response models, and the status codes — stays "
    "IDENTICAL to Path 2.\n"
    "INVARIANT 3 — The canonical Task has EXACTLY these fields and they never drift: id (int), "
    "title (str), description (str | None), completed (bool). Pydantic request models are TaskCreate "
    "(title, description, completed) and TaskUpdate (all fields optional, for PATCH); the SQLAlchemy "
    "model maps the SAME four fields. The Pydantic API models and the SQLAlchemy storage model are "
    "SEPARATE (the two-model pattern).\n"
    "INVARIANT 4 — Each lesson EXTENDS the previous lessons; it never replaces or contradicts them.\n"
    "\n"
    "The ONLY dependency injection permitted is the database session via Depends(get_db); no service "
    "injection, no IoC containers, no broader DI. Storage is PostgreSQL via SQLAlchemy, and data must "
    "survive an application restart. The learner should feel they swapped the storage, not rewrote the API."
)

# Path 3 is persistence ONLY. DI is no longer blanket-excluded — the get_db session
# dependency is explicitly allowed by the capstone; only advanced DI stays out.
EXCLUSIONS = (
    "Alembic migrations, authentication, relationships between tables, foreign keys, async SQLAlchemy, "
    "service injection / IoC containers / any dependency injection beyond the get_db session, explicit "
    "transaction management, connection pooling, pagination, filtering, running PostgreSQL in Docker, "
    "changing the public REST API in any way"
)

LESSONS = [
    {
        "title": "Why Persistence? Setting Up PostgreSQL",
        "topic": "Why the in-memory list from Path 2 loses all data on restart; installing PostgreSQL; "
                 "the SQLAlchemy engine, the database connection string, and the get_db session "
                 "dependency — with the Path 2 API left completely untouched for now.",
        "objective": "Explain why the Path 2 in-memory store is insufficient, install and configure "
                     "PostgreSQL, and create the SQLAlchemy engine, SessionLocal, and a get_db session "
                     "dependency — without changing any endpoint yet.",
        "level": "basic",
    },
    {
        "title": "SQLAlchemy Models",
        "topic": "Adding a SQLAlchemy storage model for Task ALONGSIDE the existing Pydantic models: a "
                 "declarative model with the canonical fields id, title, description, completed, and "
                 "create_all. The Pydantic TaskCreate/TaskUpdate/response models from Path 2 stay as-is.",
        "objective": "Define a SQLAlchemy Task model with the canonical fields (id, title, description, "
                     "completed) and create its table, keeping the Path 2 Pydantic models separate and "
                     "unchanged.",
        "level": "basic",
    },
    {
        "title": "Reading from the Database",
        "topic": "Reimplementing the BODIES of GET /tasks and GET /tasks/{task_id} to query the database "
                 "(all, by id, 404 via HTTPException) using Depends(get_db) — the routes, response_model "
                 "and status codes are exactly Path 2's.",
        "objective": "Reimplement GET /tasks and GET /tasks/{task_id} to read from the database (query "
                     "all, query by id, 404), leaving the URLs, response_model and status codes byte-for-"
                     "byte identical to Path 2.",
        "level": "basic",
    },
    {
        "title": "Writing to the Database",
        "topic": "Reimplementing the BODIES of POST/PUT/PATCH/DELETE to persist via a SQLAlchemy session "
                 "(add/commit/refresh, update fields, delete) — POST still takes the TaskCreate JSON "
                 "body and returns 201, PATCH still takes TaskUpdate, DELETE still returns 204, missing "
                 "tasks still 404. Nothing about the API changes.",
        "objective": "Reimplement POST/PUT/PATCH/DELETE to write to the database via Depends(get_db), "
                     "keeping the Path 2 request bodies (TaskCreate/TaskUpdate), response_model, and "
                     "status codes (201/204/404/422) unchanged.",
        "level": "basic",
    },
    {
        "title": "The Repository Pattern",
        "topic": "Extracting the SQLAlchemy calls from the routes into a TaskRepository so the routes "
                 "call repository methods instead of touching the session directly — the routes, models "
                 "and status codes are untouched; only where the DB code LIVES moves.",
        "objective": "Move the database access into a TaskRepository (add/get_all/get/update/delete) so "
                     "the routes depend on the repository, not on SQLAlchemy directly, without changing "
                     "the public API at all.",
        "level": "intermediate",
    },
    {
        "title": "Complete Persistent Task API",
        "topic": "Assembling engine + SQLAlchemy model + get_db + repository + the Path 2 routes into one "
                 "complete persistent Task API: identical REST contract (GET/POST/PUT/PATCH/DELETE on "
                 "/tasks, Pydantic bodies, response_model, 201/204/404/422), data that survives a restart.",
        "objective": "Assemble the complete persistent CRUD Task API (PostgreSQL + SQLAlchemy + get_db + "
                     "repository) whose REST contract is byte-for-byte identical to Path 2 and whose data "
                     "survives a restart.",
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
    """Wipe generated output so a re-seed regenerates from scratch. Safe here: these
    lessons are draft and have no learner attempts."""
    db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).delete()
    db.query(Exercise).filter(Exercise.lesson_id == lesson.id).delete()
    lesson.generation_status = GenerationStatus.pending
    lesson.generation_error = None
    lesson.status = ContentStatus.draft


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed FastAPI Path 3 lesson drafts (v2 blueprint).")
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
                description="Replace the in-memory Task storage with a PostgreSQL-backed persistence "
                            "layer using SQLAlchemy, keeping the public REST API byte-for-byte unchanged.",
                learning_outcome="Learner can replace in-memory storage with PostgreSQL + SQLAlchemy "
                                 "persistence while keeping the REST API contract identical.",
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
                    existing.topic = lesson["topic"][:255]  # column is String(255); full text lives in raw_content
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
            print(f"\nDone. {touched} lesson(s) seeded/reseeded. Framework id: {framework.id}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
