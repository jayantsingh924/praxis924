# Praxis924 — seed JavaScript Fundamentals Path 2 "Working with Data" (human-approved blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Objective is NOT "more JavaScript" — it is preparing the learner's mental model for React.
# Path 1 gave the building blocks; Path 2 turns them into DATA and COMPOSITION (objects, arrays,
# iteration, map/filter, functions over data) — the direct prerequisites for React. The same
# playground.js from Path 1 CONTINUES (no reset, no new project). Under the existing JavaScript
# technology + JavaScript Fundamentals domain (created by seed_javascript_path1).
#
#   python -m app.scripts.seed_javascript_path2 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

DOMAIN_SLUG = "javascript-fundamentals"
PATH_NAME = "Working with Data"
PATH_SLUG = "working-with-data"

CAPSTONE = (
    "This path continues JavaScript Fundamentals from Path 1 (JavaScript Basics). Its objective is NOT "
    "\"more JavaScript\" — it is to prepare the learner's mental model for React by turning the language "
    "building blocks into DATA and COMPOSITION. North star: the learner works confidently with "
    "structured data and develops the JavaScript mental model React needs. After this path, when the "
    "learner starts React, `const users = [...]` then `users.map(...)` should feel like JavaScript they "
    "already know, not a new language.\n"
    "\n"
    "LANGUAGE PHILOSOPHY: teach JavaScript as the language of data manipulation and reusable logic. Use "
    "every concept in the context of REAL data (arrays of objects a UI might render), never as isolated "
    "syntax exercises.\n"
    "\n"
    "LEARNING ARTIFACT (continuity): the SAME `playground.js` from Path 1 CONTINUES — no reset, no new "
    "project. Path 1 grew it through variables and functions; this path adds objects, arrays, iteration "
    "and transformations, ending as one coherent program.\n"
    "\n"
    "LANGUAGE INVARIANTS (local): modern ES6+ only; `const` is the default and `let` appears ONLY when a "
    "value is reassigned; code runs in both the browser console and Node. The CANONICAL LEARNING OBJECTS "
    "for this path are: the object literal, the array, property access (dot and bracket), array iteration "
    "with `for...of`, the array methods `map` and `filter`, and function composition (functions that "
    "operate on arrays). Use `map` and `filter` consistently; do NOT introduce `reduce`.\n"
    "\n"
    "This path uses NO DOM, NO browser events, NO npm, NO modules (import/export), NO TypeScript, NO "
    "async/await or Promises, and NO classes — those belong to later paths. `reduce`, closures, `this`, "
    "destructuring and spread are also deliberately deferred to a later 'Modern JavaScript' path."
)

EXCLUSIONS = (
    "the DOM, browser events, browser APIs, fetch, async/await and Promises, modules (import/export), "
    "classes, prototypes, closures, `this`, destructuring, spread syntax, the reduce array method, "
    "TypeScript, and React"
)

LESSONS = [
    {
        "title": "Objects",
        "topic": "Object literals; properties; reading and writing with dot notation and bracket notation — "
                 "modelling a single real thing (e.g. a user) as an object in playground.js.",
        "objective": "Create object literals and read/write their properties with dot and bracket notation, "
                     "extending playground.js.",
        "level": "basic",
    },
    {
        "title": "Arrays",
        "topic": "Creating arrays; indexing; `length`; basic operations (push, accessing elements) — holding "
                 "a collection of values, building toward arrays of objects.",
        "objective": "Create and access arrays (indexing, length, basic operations) in playground.js.",
        "level": "basic",
    },
    {
        "title": "Iterating Data",
        "topic": "Looping over data with `for...of`; processing each element of an array; working with arrays "
                 "OF OBJECTS (the shape React renders), reading each object's properties in the loop.",
        "objective": "Iterate arrays (including arrays of objects) with for...of and read each element's "
                     "properties, in playground.js.",
        "level": "basic",
    },
    {
        "title": "Transforming Data",
        "topic": "Transforming arrays without mutating them: `map()` to produce a new array of derived values "
                 "and `filter()` to select a subset — the exact operations a React list render depends on. "
                 "No `reduce` yet.",
        "objective": "Transform arrays with map() and filter() to derive and select data, in playground.js.",
        "level": "intermediate",
    },
    {
        "title": "Combining Functions and Data",
        "topic": "Writing reusable functions that operate on arrays and objects — small helpers passed to "
                 "`map`/`filter` and functions that take data and return derived data (function composition).",
        "objective": "Write reusable functions that operate on arrays and objects and compose them with "
                     "map/filter, in playground.js.",
        "level": "intermediate",
    },
    {
        "title": "Evolving playground.js",
        "topic": "Assembling objects, arrays, iteration and transforming functions into one coherent "
                 "playground.js program — e.g. an array of user objects, filtered and mapped into a derived "
                 "list, printed with console.log — the JavaScript shape a React component will later render.",
        "objective": "Assemble objects, arrays, iteration, map/filter and helper functions into one coherent "
                     "playground.js program over an array of objects.",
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
    parser = argparse.ArgumentParser(description="Seed JavaScript Fundamentals Path 2 (Working with Data).")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; write nothing")
    parser.add_argument("--reseed", action="store_true", help="Overwrite + reset existing lessons")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        domain = db.query(Domain).filter(Domain.slug == DOMAIN_SLUG).first()
        if not domain:
            print(f"Domain {DOMAIN_SLUG!r} not found — run seed_javascript_path1 first.")
            return 1

        framework = (db.query(Framework)
                     .filter(Framework.domain_id == domain.id, Framework.slug == PATH_SLUG).first())
        if not framework:
            order = db.query(Framework).filter(Framework.domain_id == domain.id).count()
            framework = Framework(
                domain_id=domain.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Work with structured data in JavaScript — objects, arrays, iteration and "
                            "map/filter — building the mental model React needs.",
                learning_outcome="Learner can model and transform structured data with objects, arrays, "
                                 "for...of, map and filter, ready to start React.",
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
