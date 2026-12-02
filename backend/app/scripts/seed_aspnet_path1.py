# Praxis924 — seed ASP.NET Core Path 1 (the first CROSS-FRAMEWORK validation of the methodology).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Creates a new Technology (.NET) + Domain (ASP.NET Core) and the "Getting Started
# with ASP.NET Core Web API" learning path (Controllers, NOT minimal APIs). This is
# the stress test: does the blueprint methodology survive an ecosystem that shares
# nothing with FastAPI? The blueprint uses the new template (Framework Philosophy +
# Universal/Framework invariant split) and the canonical entity is TodoItem, because
# `Task` is a reserved type in C# — CCOs are conceptual, not lexical.
#
#   python -m app.scripts.seed_aspnet_path1 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, Technology, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

TECH_NAME, TECH_SLUG = ".NET", "dotnet"
DOMAIN_NAME, DOMAIN_SLUG = "ASP.NET Core", "aspnet-core"
PATH_NAME = "Getting Started with ASP.NET Core Web API"
PATH_SLUG = "getting-started-with-aspnet-core-web-api"

CAPSTONE = (
    "This path builds a first ASP.NET Core Web API. North star: build and run a Web API whose "
    "controller returns data. It is the ASP.NET equivalent of a getting-started read-only API — but it "
    "must be IDIOMATIC ASP.NET, not a translation of any other framework.\n"
    "\n"
    "FRAMEWORK PHILOSOPHY — ASP.NET Core is convention-based MVC: `[ApiController]` classes with "
    "attribute routing, constructor dependency injection through the built-in container (registered in "
    "Program.cs), `ActionResult<T>` / `IActionResult` results, strongly-typed C#, and the `dotnet` CLI. "
    "PREFER ASP.NET idioms over any other framework's equivalents, even when both solve the same problem. "
    "Do NOT use minimal-API `app.MapGet(...)`; do NOT import FastAPI/Python patterns. The methodology is "
    "shared across frameworks; the ARCHITECTURE is not — honour ASP.NET's shape.\n"
    "\n"
    "UNIVERSAL INVARIANTS (inherited): the public contract stays stable (evolve, don't rewrite); change "
    "is additive with safe defaults; each lesson extends, never contradicts, the previous one.\n"
    "FRAMEWORK INVARIANTS (ASP.NET, local): controllers are `[ApiController]` classes using attribute "
    "routing (`[Route(\"api/[controller]\")]`, `[HttpGet]`) — never minimal APIs; actions return "
    "`ActionResult<T>` / `IActionResult` with correct results (`Ok()`, `NotFound()`); action methods are "
    "async by default (`async Task<ActionResult<...>>`) where they do I/O; models are plain C# classes or "
    "records; the app is created and services registered in Program.cs.\n"
    "\n"
    "CRITICAL CONTINUITY OBJECTS — use these EXACT names and never rename them: the canonical entity is "
    "`TodoItem` (NOT `Task` — `Task` is a reserved type in C#), the controller is `TodoItemsController`, "
    "and its route is `api/todoitems`. Storage in this path is a simple in-memory `List<TodoItem>` "
    "(no database — that is a later path). The learner should end with a running read-only Todo API."
)

EXCLUSIONS = (
    "Entity Framework Core, databases and persistence, POST/PUT/DELETE (creating/updating/deleting — a "
    "later path), a separate service layer or repository, dependency injection of services beyond what a "
    "controller needs, authentication, middleware, action filters, and minimal APIs"
)

LESSONS = [
    {
        "title": "Your First Web API & Controller",
        "topic": "What ASP.NET Core Web API is; creating the project with `dotnet new webapi`; the role of "
                 "Program.cs; writing a first `[ApiController]` (TodoItemsController) with a GET action that "
                 "returns data; running it with `dotnet run`.",
        "objective": "Create and run an ASP.NET Core Web API project and write a first TodoItemsController "
                     "with a GET action that returns data.",
        "level": "basic",
    },
    {
        "title": "Attribute Routing",
        "topic": "Attribute routing on controllers and actions: `[Route(\"api/[controller]\")]`, `[HttpGet]`, "
                 "how the route `api/todoitems` is formed, and the auto-generated Swagger/OpenAPI UI.",
        "objective": "Route requests to controller actions with attribute routing and explore the "
                     "auto-generated Swagger UI, keeping the route api/todoitems.",
        "level": "basic",
    },
    {
        "title": "Action Results & Status Codes",
        "topic": "Returning data and status codes idiomatically: `ActionResult<T>` and `IActionResult`, "
                 "`Ok()` for 200 and `NotFound()` for 404, and why these result types are as fundamental in "
                 "ASP.NET as routing.",
        "objective": "Return data and status codes from actions using ActionResult<T>, Ok() and NotFound().",
        "level": "basic",
    },
    {
        "title": "Route & Query Parameters",
        "topic": "Binding a route parameter (`[HttpGet(\"{id}\")]`, `GetTodoItem(int id)`) and query-string "
                 "parameters into action-method arguments, returning NotFound() when an id does not exist.",
        "objective": "Bind route parameters (/api/todoitems/{id}) and query parameters into action "
                     "arguments, returning 404 for a missing TodoItem.",
        "level": "basic",
    },
    {
        "title": "DTOs & Model Binding",
        "topic": "Shaping responses with a plain C# model/record (a read-only TodoItem DTO) and how ASP.NET "
                 "model binding maps request data to method parameters and models — without a database.",
        "objective": "Define a TodoItem model/DTO and rely on model binding to shape read-only responses, "
                     "with storage still an in-memory List<TodoItem>.",
        "level": "intermediate",
    },
    {
        "title": "Complete Read-only Todo API",
        "topic": "Assembling the read-only Todo API: a TodoItemsController over an in-memory "
                 "List<TodoItem>, GET api/todoitems (all) and GET api/todoitems/{id} (one, with 404), "
                 "correct ActionResult<T> results throughout — the foundation later paths make writable "
                 "and persistent.",
        "objective": "Assemble the complete read-only Todo API (GET all, GET by id with 404) on an "
                     "in-memory List<TodoItem> with idiomatic ActionResult<T> results.",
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
    parser = argparse.ArgumentParser(description="Seed ASP.NET Core Path 1 (cross-framework validation).")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; write nothing")
    parser.add_argument("--reseed", action="store_true", help="Overwrite + reset existing lessons")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        # Technology (.NET)
        tech = db.query(Technology).filter(Technology.slug == TECH_SLUG).first()
        if not tech:
            tech = Technology(name=TECH_NAME, slug=TECH_SLUG,
                              description="Microsoft's cross-platform .NET ecosystem (C#, ASP.NET Core).",
                              icon="🟣", order_index=db.query(Technology).count())
            if not args.dry_run:
                db.add(tech)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} technology: {TECH_NAME}")

        # Domain (ASP.NET Core) — kind 'core', top-level under .NET
        domain = (db.query(Domain)
                  .filter(Domain.slug == DOMAIN_SLUG, Domain.technology_id == tech.id).first()) if tech.id else None
        if not domain:
            domain = Domain(technology_id=tech.id, name=DOMAIN_NAME, slug=DOMAIN_SLUG, kind="core",
                            description="Building web APIs and applications with ASP.NET Core.",
                            icon="🌐", order_index=0)
            if not args.dry_run:
                db.add(domain)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} domain: {DOMAIN_NAME}")

        # Framework (the learning path)
        framework = (db.query(Framework)
                     .filter(Framework.domain_id == domain.id, Framework.slug == PATH_SLUG).first()) if domain.id else None
        if not framework:
            framework = Framework(
                domain_id=domain.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Build a first read-only ASP.NET Core Web API with controllers, attribute "
                            "routing and action results.",
                learning_outcome="Learner can build and run a read-only ASP.NET Core Web API using "
                                 "controllers, attribute routing and ActionResult<T>.",
                order_index=0,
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
