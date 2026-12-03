# Praxis924 — seed FastAPI Path 2 lesson drafts (human-approved blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Creates the "Building REST APIs with FastAPI" learning path and its six lesson
# DRAFTS under the existing FastAPI domain. It does NOT generate content — it only
# lays down the approved syllabus so generation can be triggered lesson-by-lesson.
#
# The blueprint is the human's (curriculum: human designs, engine builds). This
# script transcribes it verbatim; it does not invent lessons, and it is NOT an AI
# syllabus planner. Idempotent: re-running skips a path/lessons that already exist.
#
#   python -m app.scripts.seed_fastapi_path2 [--dry-run]

import argparse
import logging
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, ContentStatus, GenerationStatus, LessonLevel

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("Praxis924.SeedPath2")

DOMAIN_NAME = "FastAPI"
PATH_NAME = "Building REST APIs with FastAPI"
PATH_SLUG = "building-rest-apis-with-fastapi"

# Shared across every lesson: what belongs to Path 3+ and must not appear here, so
# the model can't wander into persistence/auth/structure while teaching writes.
EXCLUSIONS = (
    "databases and persistence, SQLAlchemy, Alembic, APIRouter, project structure, "
    "authentication, dependency injection, background tasks, middleware, file uploads"
)

# The capstone thread every lesson builds on — stated so the model keeps the same
# in-memory Task API evolving instead of inventing a new example per lesson. Path 3
# will swap only the storage layer (in-memory list -> a real repository), so the
# API surface a learner builds here is the one that survives.
CAPSTONE = (
    "This path extends the read-only Task API from 'Getting Started with FastAPI' into a "
    "fully writable CRUD API. All state lives in a simple in-memory Python list (NO database) — "
    "persistence is a later path. By the end the learner has GET/POST/PUT/PATCH/DELETE on /tasks."
)

# The approved sequence. Order and scope are the human's; do not reorder or merge.
LESSONS = [
    {
        "title": "Request Bodies with Pydantic",
        "topic": "Defining Pydantic BaseModel classes as typed request bodies; how FastAPI parses "
                 "and validates an incoming JSON body against the model automatically.",
        "objective": "Define a Pydantic model and accept it as a request body, letting FastAPI "
                     "parse and validate the incoming JSON automatically.",
        "level": "basic",
    },
    {
        "title": "Creating Resources (POST)",
        "topic": "The POST method for creating a resource; reading a Pydantic request body in a "
                 "POST route; adding it to the in-memory task list; returning 201 Created.",
        "objective": "Implement a POST /tasks route that accepts a request body, creates a task in "
                     "the in-memory list, and returns it with a 201 Created status.",
        "level": "basic",
    },
    {
        "title": "Updating Resources (PUT & PATCH)",
        "topic": "Updating an existing resource: PUT for a full replacement vs PATCH for a partial "
                 "update, the semantic difference between them, and locating a task by its id.",
        "objective": "Implement PUT (full replace) and PATCH (partial update) routes for a task, and "
                     "explain when each is the correct choice.",
        "level": "basic",
    },
    {
        "title": "Deleting Resources (DELETE)",
        "topic": "The DELETE method for removing a resource; returning 204 No Content; why DELETE "
                 "is idempotent and what that means for repeated requests.",
        "objective": "Implement a DELETE /tasks/{id} route that removes a task and returns 204 No "
                     "Content, and explain why DELETE is idempotent.",
        "level": "basic",
    },
    {
        "title": "Validation, Response Models & Error Handling",
        "topic": "Shaping and validating output with response_model; field validation on request "
                 "models; raising HTTPException for errors; the 422 Unprocessable Entity response "
                 "and returning clear, custom error messages.",
        "objective": "Control the response shape with response_model, validate input fields, and "
                     "return correct error responses (404 via HTTPException, 422 on invalid input).",
        "level": "intermediate",
    },
    {
        "title": "Complete CRUD API Review",
        "topic": "Consolidating GET, POST, PUT, PATCH and DELETE into one coherent CRUD Task API "
                 "over the in-memory list, with correct status codes and validation throughout.",
        "objective": "Assemble the full CRUD Task API (GET/POST/PUT/PATCH/DELETE) on the in-memory "
                     "list with correct HTTP semantics end to end.",
        "level": "intermediate",
    },
]


def _slugify(text: str) -> str:
    keep = "".join(c if c.isalnum() or c in " -" else "" for c in text.lower())
    return "-".join(keep.split())


def _raw_content(lesson: dict) -> str:
    """The YAML-ish seed the generation pipeline reads (matches Path 1 exactly).
    `capstone` is an extra key the model sees as context; the pipeline only parses
    `exclusions` structurally, so an added key is safe."""
    return (
        f"path: {PATH_NAME}\n"
        f"lesson: {lesson['title']}\n"
        f"topic: {lesson['topic']}\n"
        f"objective: {lesson['objective']}\n"
        f"capstone: {CAPSTONE}\n"
        f"exclusions: {EXCLUSIONS}\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed FastAPI Path 2 lesson drafts.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be created; write nothing")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        domain = db.query(Domain).filter(Domain.name == DOMAIN_NAME).first()
        if not domain:
            logger.error("Domain %r not found — cannot place the path.", DOMAIN_NAME)
            return 1

        framework = (
            db.query(Framework)
            .filter(Framework.domain_id == domain.id, Framework.slug == PATH_SLUG)
            .first()
        )
        if framework:
            logger.info("Path already exists: %s (%s). Will only add any missing lessons.",
                        framework.name, framework.id)
        else:
            max_order = (
                db.query(Framework).filter(Framework.domain_id == domain.id).count()
            )
            framework = Framework(
                domain_id=domain.id,
                name=PATH_NAME,
                slug=PATH_SLUG,
                description="Build a complete CRUD API with FastAPI — request bodies, validation, "
                            "and proper HTTP semantics — extending the Task API from Path 1.",
                learning_outcome="Learner can build complete CRUD APIs using request bodies, "
                                 "validation, and proper HTTP semantics.",
                order_index=max_order,
            )
            if args.dry_run:
                logger.info("[dry-run] would create path: %s", PATH_NAME)
            else:
                db.add(framework)
                db.flush()
                logger.info("Created path: %s (%s)", framework.name, framework.id)

        created = 0
        for i, lesson in enumerate(LESSONS):
            slug = _slugify(lesson["title"])
            exists = framework.id and db.query(ContentItem).filter(
                ContentItem.framework_id == framework.id, ContentItem.slug == slug
            ).first()
            if exists:
                logger.info("  L%s exists, skipping: %s", i + 1, lesson["title"])
                continue
            if args.dry_run:
                logger.info("  [dry-run] would create L%s: %s", i + 1, lesson["title"])
                continue
            db.add(ContentItem(
                framework_id=framework.id,
                title=lesson["title"],
                slug=slug,
                topic=lesson["topic"],
                level=LessonLevel(lesson["level"]),
                order_index=i,
                content_format="yaml",
                raw_content=_raw_content(lesson),
                status=ContentStatus.draft,
                generation_status=GenerationStatus.pending,
            ))
            created += 1
            logger.info("  Created L%s: %s", i + 1, lesson["title"])

        if args.dry_run:
            db.rollback()
            logger.info("\n[dry-run] nothing written.")
        else:
            db.commit()
            logger.info("\nDone. Path ready with %s new lesson draft(s). Framework id: %s",
                        created, framework.id)
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
