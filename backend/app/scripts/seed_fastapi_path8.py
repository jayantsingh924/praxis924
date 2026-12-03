# Praxis924 — seed FastAPI Path 8 "Advanced FastAPI: Production Patterns" (human-approved blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The tested Task API becomes production-grade — config, middleware, errors, logging, background
# work, uploads, lifespan — with the Path 7 suite staying GREEN after every lesson. Owner
# refinements baked in (2026-07-25): settings->app-config->env distinction (.env = dev convenience,
# environment = source of truth); request-ID concept in middleware; errors never leak internals;
# logging scoped to logger/levels/structured messages; BackgroundTasks != job queue; disk storage
# as a learning choice (S3 later); why-startup-exists framing; performance AWARENESS only;
# production-readiness checklist capstone; and the explicit invariant that production patterns are
# ADDITIVE and never change the public API contract.
#
#   python -m app.scripts.seed_fastapi_path8 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

DOMAIN_NAME = "FastAPI"
PATH_NAME = "Advanced FastAPI: Production Patterns"
PATH_SLUG = "advanced-fastapi-production-patterns"

CAPSTONE = (
    "This path takes the TESTED Task API from Path 7 and equips it with production-grade patterns: "
    "configuration, middleware, error handling, logging, background work, file uploads, and lifespan. "
    "North star: the SAME API — now configurable, observable and robust — with the Path 7 test suite "
    "still green after every lesson (regression protection in action). PHILOSOPHY: this is not a pile "
    "of features; it is putting CROSS-CUTTING CONCERNS in the right place. Every lesson asks: 'why does "
    "this concern NOT belong inside the route?' (config comes from the environment, errors from "
    "handlers, timing from middleware, slow work from background tasks — routes stay focused on "
    "business logic). These invariants are NON-NEGOTIABLE:\n"
    "\n"
    "INVARIANT 1 (Additive, contract-stable) — Production patterns are ADDITIVE and NEVER change the "
    "public API contract: the task endpoints keep their URLs, methods, request/response models and "
    "status codes throughout this path.\n"
    "INVARIANT 2 (The suite stays green) — After EVERY lesson the Path 7 pytest suite is re-run and "
    "passes. An advanced feature that breaks a test is a regression, not progress.\n"
    "INVARIANT 3 (Configuration is never hardcoded) — Settings come from the ENVIRONMENT via a settings "
    "object (pydantic-settings). Teach the layering explicitly: Settings object -> application "
    "configuration -> environment variables; a .env file is a DEVELOPMENT CONVENIENCE, the environment "
    "is the source of truth. Secrets never live in code.\n"
    "INVARIANT 4 (Errors have one shape and never leak internals) — every failure path returns one "
    "consistent JSON error shape, and internal errors NEVER leak implementation details (no tracebacks, "
    "no SQL, no file paths in responses — a generic 'Internal server error' detail plus a server-side "
    "log entry).\n"
    "INVARIANT 5 (Background work never blocks the response) — anything not needed to produce the "
    "response happens after it. And BackgroundTasks is NOT a job queue: fine for an email stub, an "
    "audit entry, a notification; wrong for a 20-minute report (that needs a real queue — later path).\n"
    "\n"
    "Use these EXACT names and never rename or invent alternatives: the settings object `settings` "
    "(pydantic-settings BaseSettings), middleware via @app.middleware('http') (a timing middleware and "
    "the REQUEST-ID concept for readable logs), @app.exception_handler, the stdlib `logger` (scope: "
    "logger, levels, structured messages — NOT a logging-configuration tutorial), BackgroundTasks, "
    "UploadFile (task attachments; DISK storage as an explicit LEARNING implementation choice — simple "
    "for learning, S3-style object storage is the production route, a later path), and lifespan "
    "(startup/shutdown: WHY startup exists — load configuration, warm caches conceptually, open "
    "resources). Performance is taught as AWARENESS only (async where it helps, N+1 awareness), never "
    "as an optimisation exercise. The continuing Task, User, get_current_user, TaskRepository and the "
    "tests/ suite from earlier paths are unchanged. CAPSTONE: a production-readiness CHECKLIST walk "
    "(configuration ✓ middleware ✓ logging ✓ errors ✓ background ✓ upload ✓ lifespan ✓) ending with the "
    "full suite run GREEN — the learner should feel 'this is now production-ready', on the same Task "
    "API they have grown since Path 1."
)

EXCLUSIONS = (
    "WebSockets, GraphQL, caching and Redis, Celery or any job queue, rate limiting, Docker and "
    "deployment, async SQLAlchemy, monitoring/APM tooling, API versioning, changes to the auth flow, "
    "logging-configuration deep dives, real object storage (S3), and any change to the public task API "
    "contract"
)

LESSONS = [
    {
        "title": "Configuration & Settings",
        "topic": "Why hardcoded values break real deployments; the layering Settings object -> "
                 "application configuration -> environment variables; pydantic-settings BaseSettings; "
                 ".env as a development convenience while the ENVIRONMENT stays the source of truth; "
                 "settings as a dependency; secrets never in code.",
        "objective": "Move configuration into a pydantic-settings object sourced from the environment "
                     "(.env as dev convenience) and consume it as a dependency.",
        "level": "intermediate",
    },
    {
        "title": "Middleware",
        "topic": "Cross-cutting concerns in the request/response cycle; @app.middleware('http'); a "
                 "timing middleware; the REQUEST-ID concept (attach an id per request so later logs are "
                 "readable — concept, not heavy implementation); what CORS middleware actually does.",
        "objective": "Add timing and request-id middleware and explain which concerns belong in "
                     "middleware rather than routes.",
        "level": "intermediate",
    },
    {
        "title": "Error Handling & Logging",
        "topic": "Custom exception handlers (@app.exception_handler); ONE consistent JSON error shape; "
                 "internal errors never leak implementation details (no tracebacks/SQL in responses — "
                 "generic detail out, full context into the server log); from print() to the stdlib "
                 "logger: levels and structured messages only (no configuration rabbit hole).",
        "objective": "Return one consistent error shape that never leaks internals, and log failures "
                     "server-side with the stdlib logger (levels + structured messages).",
        "level": "intermediate",
    },
    {
        "title": "Background Tasks",
        "topic": "Work that should not block the response; BackgroundTasks for after-response work (a "
                 "task-completed audit entry / notification stub); BackgroundTasks is NOT a job queue — "
                 "fine for an email stub or audit line, wrong for a 20-minute report (real queues are a "
                 "later path).",
        "objective": "Run after-response work with BackgroundTasks and articulate the BackgroundTasks "
                     "vs job-queue boundary.",
        "level": "intermediate",
    },
    {
        "title": "File Uploads",
        "topic": "UploadFile for task attachments; validating size and content type; safe filenames and "
                 "storage basics; DISK storage as an explicit learning implementation choice — simple "
                 "for the learning environment, with S3-style object storage named as the production "
                 "route (later path).",
        "objective": "Accept a validated task-attachment upload with UploadFile and store it safely on "
                     "disk (a stated learning choice; object storage comes later).",
        "level": "intermediate",
    },
    {
        "title": "The Production-Ready Task API",
        "topic": "Lifespan events and WHY startup exists (load configuration, warm caches conceptually, "
                 "open resources) and shutdown cleans up; performance AWARENESS (async where it helps, "
                 "the N+1 idea) without optimisation exercises; the production-readiness checklist walk "
                 "(configuration, middleware, logging, errors, background, upload, lifespan) ending with "
                 "the full Path 7 suite run — still green.",
        "objective": "Wire lifespan startup/shutdown, walk the production-readiness checklist, and prove "
                     "the whole path with a green Path 7 suite run.",
        "level": "advanced",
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
    parser = argparse.ArgumentParser(description="Seed FastAPI Path 8 lesson drafts.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--reseed", action="store_true")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        domain = db.query(Domain).filter(Domain.name == DOMAIN_NAME).first()
        if not domain:
            print(f"Domain {DOMAIN_NAME!r} not found — cannot place the path.")
            return 1
        framework = (db.query(Framework)
                     .filter(Framework.domain_id == domain.id, Framework.slug == PATH_SLUG).first())
        if not framework:
            order = db.query(Framework).filter(Framework.domain_id == domain.id).count()
            framework = Framework(
                domain_id=domain.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Make the tested Task API production-grade: configuration, middleware, "
                            "error handling, logging, background tasks, uploads and lifespan — with "
                            "the test suite green throughout.",
                learning_outcome="Learner can add production cross-cutting concerns (config, "
                                 "middleware, errors, logging, background work, uploads, lifespan) to "
                                 "an existing API without breaking its contract or its tests.",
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
                    print(f"  L{i+1} exists, skipping (use --reseed): {lesson['title']}")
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
