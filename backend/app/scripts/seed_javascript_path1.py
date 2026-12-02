# Praxis924 — seed JavaScript Fundamentals Path 1 (the CONCEPT-COURSE test of the methodology).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The biggest methodology test yet: not backend→frontend, but application-centric →
# concept-centric. There is no evolving APPLICATION and no API contract; the learning
# artifact is an evolving WORKSPACE (playground.js), and the CCOs are language concepts
# (Canonical Learning Objects), not a domain entity. Confirms (or breaks) the reframe of
# the methodology as a Learning Continuity Methodology.
#
#   python -m app.scripts.seed_javascript_path1 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, Technology, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

TECH_NAME, TECH_SLUG = "JavaScript", "javascript"
DOMAIN_NAME, DOMAIN_SLUG = "JavaScript Fundamentals", "javascript-fundamentals"
PATH_NAME = "JavaScript Basics"
PATH_SLUG = "javascript-basics"

CAPSTONE = (
    "This path teaches JavaScript from the perspective of the browser and modern web development, so the "
    "learner is naturally ready for React afterwards. It is a LANGUAGE course — NOT a framework or "
    "application course: the goal is the programming model and the browser/Node execution model, not "
    "syntax trivia.\n"
    "\n"
    "LEARNING ARTIFACT (continuity): across the lessons the learner grows ONE evolving file, "
    "`playground.js` — a living workspace, NOT a business app. Do NOT build a calculator, a to-do app, or "
    "a converter — that would teach an application, not the language. playground.js starts as "
    "`console.log(\"Hello, JavaScript!\");` and accretes variables, expressions, control flow and "
    "functions lesson by lesson, ending as one evolved file that demonstrates language mastery. Each "
    "lesson EXTENDS the same playground.js; it never rewrites or contradicts the earlier version.\n"
    "\n"
    "LANGUAGE PHILOSOPHY: JavaScript is a language, not a framework. Teach the programming and execution "
    "model. PREFER modern JavaScript that learners will write today (ES6+: `let`/`const`, arrow "
    "functions, template literals); briefly acknowledge legacy syntax (`var`) ONLY for recognition, never "
    "as the default. Use no framework or library — pure language. Code should be clean and runnable in "
    "BOTH the browser console and Node.\n"
    "\n"
    "CANONICAL LEARNING OBJECTS (the CCOs for this path): `let`, `const`, and `function` — use these exact "
    "forms consistently and never teach `var` as the default. Later paths add objects, arrays, modules "
    "and async/Promises. There is no application domain, no API, and no persistence in this path."
)

EXCLUSIONS = (
    "objects and arrays in depth, closures and the scope chain in depth, async/await and Promises, "
    "modules (import/export), the DOM and browser events, any framework or library (including React), "
    "TypeScript, build tools or bundlers, and Node APIs beyond running a single file"
)

LESSONS = [
    {
        "title": "Running JavaScript",
        "topic": "What JavaScript is and where it runs; running code in the browser console and with Node; "
                 "`console.log`; writing the first line of the evolving `playground.js` workspace.",
        "objective": "Run JavaScript in the browser console and with Node, and start playground.js with a "
                     "first console.log.",
        "level": "basic",
    },
    {
        "title": "Variables & Values",
        "topic": "Declaring variables with `let` and `const` (never `var` as the default); the primitive "
                 "value types — string, number, boolean, null, undefined; adding variables to playground.js.",
        "objective": "Declare variables with let and const and use the primitive types, extending "
                     "playground.js.",
        "level": "basic",
    },
    {
        "title": "Expressions",
        "topic": "Building expressions: arithmetic, comparison and logical operators, template literals, and "
                 "the difference between an expression and a statement.",
        "objective": "Write expressions using arithmetic, comparison and logical operators and template "
                     "literals in playground.js.",
        "level": "basic",
    },
    {
        "title": "Control Flow",
        "topic": "Making decisions and repeating work: `if`/`else`, `switch`, and loops (`for`, `while`, "
                 "`for...of`) — adding branching and iteration to playground.js.",
        "objective": "Control program flow with if/else, switch and loops in playground.js.",
        "level": "basic",
    },
    {
        "title": "Functions",
        "topic": "Defining and calling functions: function declarations and arrow functions, parameters and "
                 "return values; wrapping earlier playground.js logic into reusable functions.",
        "objective": "Define and call functions (declarations and arrow functions) with parameters and "
                     "return values in playground.js.",
        "level": "basic",
    },
    {
        "title": "Evolving playground.js",
        "topic": "Assembling the lesson's concepts — variables, expressions, control flow and functions — "
                 "into one coherent evolved `playground.js`, the single workspace that grew across the path "
                 "and demonstrates JavaScript basics end to end.",
        "objective": "Assemble variables, expressions, control flow and functions into one coherent evolved "
                     "playground.js that demonstrates JavaScript basics.",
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
    parser = argparse.ArgumentParser(description="Seed JavaScript Fundamentals Path 1 (concept-course test).")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; write nothing")
    parser.add_argument("--reseed", action="store_true", help="Overwrite + reset existing lessons")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        tech = db.query(Technology).filter(Technology.slug == TECH_SLUG).first()
        if not tech:
            tech = Technology(name=TECH_NAME, slug=TECH_SLUG,
                              description="The language of the web — JavaScript, from fundamentals to "
                                          "modern frameworks.",
                              icon="🟨", order_index=db.query(Technology).count())
            if not args.dry_run:
                db.add(tech)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} technology: {TECH_NAME}")

        domain = (db.query(Domain)
                  .filter(Domain.slug == DOMAIN_SLUG, Domain.technology_id == tech.id).first()) if tech.id else None
        if not domain:
            domain = Domain(technology_id=tech.id, name=DOMAIN_NAME, slug=DOMAIN_SLUG, kind="core",
                            description="Learn the JavaScript language from the ground up.",
                            icon="📒", order_index=0)
            if not args.dry_run:
                db.add(domain)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} domain: {DOMAIN_NAME}")

        framework = (db.query(Framework)
                     .filter(Framework.domain_id == domain.id, Framework.slug == PATH_SLUG).first()) if domain.id else None
        if not framework:
            framework = Framework(
                domain_id=domain.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Learn JavaScript basics — variables, values, expressions, control flow and "
                            "functions — by growing one evolving playground.js.",
                learning_outcome="Learner can read and write basic JavaScript (variables, types, "
                                 "operators, control flow, functions) and run it in the browser and Node.",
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
