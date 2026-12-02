# Praxis924 — seed FastAPI Path 7 "Testing the Task API" (human-approved, invariant-first blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Testing as the natural continuation of Paths 1-6: the learner PROVES the API they built.
# Owner refinements baked in (2026-07-25): Red->Green confidence (not TDD philosophy); SQLite framed
# as a LEARNING implementation choice; full fixtures incl. a create_task factory; body assertions;
# authenticated-success assertions; break-then-fix capstone; "one test proves one behaviour".
#
#   python -m app.scripts.seed_fastapi_path7 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

DOMAIN_NAME = "FastAPI"
PATH_NAME = "Testing the Task API"
PATH_SLUG = "testing-the-task-api"

CAPSTONE = (
    "This path TESTS the owned Task API from Path 6. North star: the learner writes automated pytest "
    "tests that PROVE the API's behaviour — CRUD, authentication and ownership — so any future change "
    "can ship without fear: A GREEN SUITE MEANS SAFE TO SHIP. Testing is not extra work; it is "
    "executable proof that the API honours its contract. Every lesson asks: 'which test proves this "
    "behaviour?'. The MINDSET is Red -> Green CONFIDENCE (a failing test is information; a green test is "
    "a proven behaviour; a regression caught is confidence earned) — this is pragmatic testing, NOT a "
    "TDD-philosophy course. These invariants are NON-NEGOTIABLE:\n"
    "\n"
    "INVARIANT 1 (Isolation) — Tests are isolated and order-independent: no test depends on another test "
    "or on execution order; every test arranges its own state.\n"
    "INVARIANT 2 (Never the real database) — Tests NEVER touch the real/development database. The test "
    "run swaps the database via app.dependency_overrides[get_db] — this is the payoff of Path 3's "
    "dependency injection. (IMPLEMENTATION CHOICE, stated as such: the test database here is SQLite "
    "because it keeps the LEARNING environment simple with zero setup — NOT because production APIs "
    "should use SQLite; a real project may prefer a disposable Postgres for parity.)\n"
    "INVARIANT 3 (Public API only) — Tests exercise behaviour through the PUBLIC API (HTTP via "
    "TestClient), never by reaching into internals. The contract is the endpoints.\n"
    "INVARIANT 4 (Security is proven) — Every auth/ownership rule has a test that proves it: 401 without "
    "a token AND the authenticated request succeeding; 404 for another user's task AND the owner's "
    "request succeeding. Paths 5-6's invariants become executable proof.\n"
    "INVARIANT 5 (One test proves ONE behaviour) — a test verifies a single behaviour with a clear name; "
    "never one mega-test that creates, updates, deletes and asserts everything.\n"
    "INVARIANT 6 (Arrange -> Act -> Assert) — every test reads in three steps, and assertions check the "
    "RESPONSE BODY (contract fields), not just the status code.\n"
    "INVARIANT 7 — Each lesson EXTENDS the same project: the tests/ package accretes lesson by lesson "
    "(the suite visibly GROWS — every lesson leaves more green tests than the last); the API itself is "
    "unchanged except in the capstone's deliberate break-and-fix.\n"
    "\n"
    "Use these EXACT names and never rename or invent alternatives: pytest, TestClient, the tests/ "
    "package with conftest.py, fixtures named client, db_session, auth_headers, and the factory fixture "
    "create_task (readable arranging: `task = create_task()` instead of repeated client.post noise); "
    "app.dependency_overrides with get_db; the existing Task, User, TaskRepository, get_current_user "
    "from earlier paths. The CAPSTONE: intentionally BREAK the API (e.g. return a wrong field name from "
    "one endpoint), RUN the suite, WATCH the right test fail, FIX the API, and see the suite go green — "
    "demonstrating that tests actually protect us. The learner should feel they armour-plated the same "
    "Task API, not that they built a new project."
)

EXCLUSIONS = (
    "async test clients (httpx.AsyncClient), mocking and unittest.mock in depth, coverage tooling "
    "(pytest-cov), CI pipelines, load/performance testing, property-based testing (hypothesis), "
    "browser/E2E testing, TDD as a philosophy (mention it, do not teach it), advanced parametrization, "
    "and any change to the Task API's public contract outside the capstone's deliberate break-and-fix"
)

LESSONS = [
    {
        "title": "Why Test? Your First Test",
        "topic": "Why automated tests exist (a green suite means safe to ship); the Red -> Green "
                 "confidence mindset (a failing test is information, green is proven behaviour — NOT TDD "
                 "philosophy); installing pytest; TestClient(app); the first test against an existing "
                 "read endpoint; Arrange -> Act -> Assert; running pytest and reading its output.",
        "objective": "Write and run a first pytest test against the Task API with TestClient using "
                     "Arrange-Act-Assert, and explain Red -> Green confidence.",
        "level": "basic",
    },
    {
        "title": "The Test Database",
        "topic": "Why tests must never touch the real database; swapping the DB with "
                 "app.dependency_overrides[get_db] (the payoff of dependency injection); a SQLite test "
                 "database framed explicitly as a learning implementation choice, not a production "
                 "recommendation; tests/conftest.py with the client and db_session fixtures giving every "
                 "test a fresh, isolated database.",
        "objective": "Build conftest.py with client and db_session fixtures that override get_db onto an "
                     "isolated SQLite test database (an explicit implementation choice).",
        "level": "basic",
    },
    {
        "title": "Testing CRUD",
        "topic": "Testing create/read/update/delete on /tasks: status codes AND response-body assertions "
                 "(contract fields like title/completed/priority), 404 for a missing task, 422 for "
                 "invalid bodies; introducing the create_task factory fixture so arranging stays "
                 "readable as the suite grows; one test proves one behaviour.",
        "objective": "Test every Task CRUD behaviour with status-code and response-body assertions, "
                     "using a create_task factory fixture, one behaviour per test.",
        "level": "intermediate",
    },
    {
        "title": "Testing Authentication",
        "topic": "Registering and logging in inside tests; the auth_headers fixture; proving BOTH sides "
                 "of the rule: requests without/with-invalid tokens get 401 AND the authenticated "
                 "request succeeds; the token flow (register -> login -> Bearer) as an executable test.",
        "objective": "Prove the authentication contract in tests: 401 without a valid token and success "
                     "with one, via an auth_headers fixture.",
        "level": "intermediate",
    },
    {
        "title": "Testing Ownership",
        "topic": "Two users in one test; proving Path 6's ownership rules: another user's task returns "
                 "404 (existence hidden) while the owner's request succeeds; list endpoints return only "
                 "the caller's tasks; ownership on writes (update/delete) proven the same way.",
        "objective": "Prove the ownership contract with two-user tests: cross-user 404s, owner success, "
                     "and owner-scoped lists.",
        "level": "intermediate",
    },
    {
        "title": "The Tested Task API",
        "topic": "Assembling the full green suite (it has grown every lesson); the regression mindset (a "
                 "bug fix starts with a failing test); the capstone proof: intentionally break the API "
                 "(return a wrong field from one endpoint), run the suite, watch the right test fail, "
                 "fix it, and watch the suite go green — tests actually protect us.",
        "objective": "Run the full suite, then break the API deliberately, watch the correct test fail, "
                     "fix it, and restore green — demonstrating regression protection.",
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
    parser = argparse.ArgumentParser(description="Seed FastAPI Path 7 lesson drafts.")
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
                description="Prove the owned Task API with pytest: isolated tests, a swapped test "
                            "database, and executable proof of CRUD, auth and ownership.",
                learning_outcome="Learner can write an isolated pytest suite (TestClient, fixtures, "
                                 "dependency overrides) that proves an API's contract.",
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
