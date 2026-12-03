# Praxis924 — seed React Fundamentals Path 1 "Components & Rendering" (human-approved blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The methodology's decisive next test: the first path whose subject is UI THINKING, not a
# language or a backend. There is no evolving file (playground.js) and no evolving application
# with an API — the LEARNING CONTINUITY ARTIFACT is a COMPONENT TREE that grows every lesson
# (App -> +ProfileCard -> +StatsCard -> +ActionButton -> +state -> +rendered list). The CCOs
# are the pinned component names plus React's core objects (props, useState). Continuity is
# judged by whether the SAME tree grows richer, never a fresh mini-app per lesson.
#
#   python -m app.scripts.seed_react_path1 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, Technology, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

# React content lives under the existing JavaScript technology; this seed never creates a
# technology (React is not one). It creates the Frontend Development branch domain and the
# React leaf domain if missing, then the path framework beneath React.

from app.scripts.seed_fastapi_path2 import _slugify

# Canonical placement (see docs/architecture/canonical-product-decisions.md):
# React is a FRAMEWORK in the JavaScript technology's Frontend Development domain, NOT a
# technology. Hierarchy: Technology(JavaScript) -> Domain(Frontend Development, branch) ->
# Domain(React, leaf) -> Framework(Components & Rendering = this path) -> lessons.
TECH_SLUG = "javascript"                       # MUST already exist (seed_javascript_path1)
AREA_NAME, AREA_SLUG = "Frontend Development", "frontend-development"   # branch domain
FW_NAME, FW_SLUG = "React", "react"            # leaf domain = the React framework/library
PATH_NAME = "Components & Rendering"
PATH_SLUG = "components-and-rendering"

CAPSTONE = (
    "This is the learner's FIRST React path. NORTH STAR: the learner internalises React's core "
    "programming model — thinking of a UI as reusable COMPONENTS, passing data down through PROPS, and "
    "building simple interactive interfaces with STATE. After this path the learner can read a small "
    "React app, build functional components, pass props, keep basic state with useState, and compose a "
    "small interactive UI. This path does NOT cover routing, APIs, Context, state libraries, performance, "
    "Server Components, or Next.js — those are later paths.\n"
    "\n"
    "FRAMEWORK PHILOSOPHY: React is NOT a replacement for HTML and this is NOT a JSX-syntax course. React "
    "is a declarative UI-composition library: you DESCRIBE the UI as components and state, and React "
    "renders it. Every lesson must answer 'how do we THINK in components?', never merely 'memorise this "
    "JSX syntax'. Teach the mental model first; JSX is the notation, not the subject.\n"
    "\n"
    "LEARNING CONTINUITY ARTIFACT: a COMPONENT TREE that GROWS across the path — the SAME UI evolves, it "
    "is never a fresh mini-app per lesson. The tree accretes lesson by lesson:\n"
    "  L1:  App -> ProfileCard                       (your first component, rendered)\n"
    "  L2:  App -> ProfileCard (x many, via props)   (data passed down, component reused)\n"
    "  L3:  App -> [ProfileCard, StatsCard]          (composition: parent renders several children)\n"
    "  L4:  App -> [ProfileCard, StatsCard, ActionButton]   (ActionButton holds state, reacts to a click)\n"
    "  L5:  App renders a LIST of ProfileCards from an array via map() + key\n"
    "  L6:  the whole tree assembled into one coherent interactive UI\n"
    "PINNED COMPONENTS (the CCOs — reuse these EXACT names, never rename or re-invent them): App, "
    "ProfileCard, StatsCard, ActionButton. Once a component appears it PERSISTS in the tree; later lessons "
    "extend it, they do not replace it with a differently-named component.\n"
    "\n"
    "CANONICAL LEARNING OBJECTS (the concepts this path pins): the Component, JSX, Props, State via "
    "`useState`, the Event Handler (e.g. onClick), and Component Composition. Use this exact terminology "
    "consistently.\n"
    "\n"
    "REACT INVARIANTS (local, load-bearing): FUNCTIONAL COMPONENTS ONLY — never a class component. Hooks "
    "limited to `useState` (no other hook, and NO `useEffect`). JSX throughout. One responsibility per "
    "component. PROPS ARE READ-ONLY — a component never mutates its props. STATE is owned by the component "
    "that changes it, and is updated only through the useState setter (never by direct assignment). No "
    "external UI or styling library, no routing, no API/fetch calls, no Context, no reducers, no "
    "TypeScript.\n"
    "\n"
    "SETUP POSTURE: keep any project/setup explanation to a MINIMAL conceptual paragraph. Do NOT teach a "
    "build tool, bundler, or CLI (no `npm create vite`, no webpack). Assume a minimal React page already "
    "exists; the COMPONENT MODEL is the subject, not tooling.\n"
    "\n"
    "CROSS-PATH BRIDGE: the learner already learned `map()` and array/object work in JavaScript Path 2 "
    "(\"Working with Data\"). In the Lists lesson, USE `map()` to render a list as JavaScript the learner "
    "ALREADY KNOWS — do NOT re-teach what map does; focus on how React turns a mapped array into rendered "
    "elements and why each element needs a `key`."
)

EXCLUSIONS = (
    "React Router and routing, the Context API, useEffect and any hook other than useState, API/fetch and "
    "data fetching, forms and controlled inputs, reducers and useReducer, memoization (useMemo/useCallback/"
    "React.memo), custom hooks, class components, Server Components, Next.js, styling frameworks and CSS "
    "libraries (including Tailwind), state libraries (Redux, Zustand), and TypeScript"
)

LESSONS = [
    {
        "title": "Your First Component",
        "topic": "What a React component is and why UIs are built from components; JSX as the notation for "
                 "describing UI; writing your first FUNCTIONAL component (ProfileCard) that returns JSX and "
                 "rendering it inside App. Minimal setup — the component model is the focus.",
        "objective": "Write a first functional component (ProfileCard) that returns JSX and render it in "
                     "App.",
        "level": "basic",
    },
    {
        "title": "Props",
        "topic": "Passing data into a component through props (read-only); making ProfileCard reusable so the "
                 "SAME component renders different people; rendering several ProfileCards from App with "
                 "different props. Props are read-only — a component never mutates them.",
        "objective": "Pass data to ProfileCard via read-only props and reuse it to render several cards from "
                     "App.",
        "level": "basic",
    },
    {
        "title": "Component Composition",
        "topic": "Thinking in components by splitting a UI into smaller pieces: App composes multiple child "
                 "components. Introduce StatsCard alongside ProfileCard and compose both inside App — one "
                 "responsibility per component, a parent arranging its children.",
        "objective": "Compose a UI from multiple components (ProfileCard and a new StatsCard) rendered "
                     "together by App.",
        "level": "basic",
    },
    {
        "title": "State",
        "topic": "Making a component interactive with state: `useState` for a value that changes over time, "
                 "an event handler (onClick) that calls the setter, and React re-rendering the UI. Introduce "
                 "ActionButton, whose own state changes on a click. State is owned by the component that "
                 "changes it and updated only via the setter, never by direct assignment.",
        "objective": "Use useState and an onClick handler in ActionButton to hold and update state and "
                     "re-render the UI.",
        "level": "intermediate",
    },
    {
        "title": "Rendering Lists",
        "topic": "Rendering a collection: take an array of data and use `map()` (already learned in "
                 "JavaScript Path 2) to render a LIST of ProfileCards, giving each a stable `key`. The "
                 "JavaScript map is familiar; the focus is how React turns a mapped array into rendered "
                 "elements and why keys matter. No reduce, no fetching — the array is in-code.",
        "objective": "Render a dynamic list of ProfileCards from an array with map() and a correct key.",
        "level": "intermediate",
    },
    {
        "title": "Evolving Component Tree",
        "topic": "Assembling the whole path into one coherent interactive UI: App composing reusable "
                 "components (ProfileCard, StatsCard, ActionButton), props passed down, useState driving "
                 "interaction, and a mapped list of ProfileCards — the same component tree that grew across "
                 "the path, now complete.",
        "objective": "Assemble reusable components, props, useState and a rendered list into one coherent "
                     "App component tree.",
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
    parser = argparse.ArgumentParser(description="Seed React Fundamentals Path 1 (Components & Rendering).")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; write nothing")
    parser.add_argument("--reseed", action="store_true", help="Overwrite + reset existing lessons")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        tech = db.query(Technology).filter(Technology.slug == TECH_SLUG).first()
        if not tech:
            print(f"Technology {TECH_SLUG!r} not found — run seed_javascript_path1 first "
                  f"(React is a framework under JavaScript, not its own technology).")
            return 1

        # Frontend Development branch domain (top-level under JavaScript).
        area = (db.query(Domain).filter(
            Domain.technology_id == tech.id, Domain.parent_domain_id.is_(None),
            Domain.slug == AREA_SLUG).first())
        if not area:
            area = Domain(technology_id=tech.id, parent_domain_id=None, name=AREA_NAME, slug=AREA_SLUG,
                          kind="specialization",
                          description="Build user interfaces and frontend apps in the JavaScript "
                                      "ecosystem — React, Next.js and React Native.",
                          icon="🎨", order_index=1)
            if not args.dry_run:
                db.add(area)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} area domain: {AREA_NAME}")

        # React leaf domain (the framework/library) under Frontend Development.
        domain = (db.query(Domain).filter(
            Domain.technology_id == tech.id, Domain.parent_domain_id == area.id,
            Domain.slug == FW_SLUG).first()) if area.id else None
        if not domain:
            domain = Domain(technology_id=tech.id, parent_domain_id=area.id, name=FW_NAME, slug=FW_SLUG,
                            kind="framework",
                            description="Learn React from the ground up — thinking in components.",
                            icon="⚛️", order_index=0)
            if not args.dry_run:
                db.add(domain)
                db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} React domain under {AREA_NAME}")

        framework = (db.query(Framework)
                     .filter(Framework.domain_id == domain.id, Framework.slug == PATH_SLUG).first()) if domain.id else None
        if not framework:
            framework = Framework(
                domain_id=domain.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Learn React's core model — components, JSX, props, state and composition — by "
                            "growing one component tree into a small interactive UI.",
                learning_outcome="Learner can build functional components, pass props, hold state with "
                                 "useState, render lists, and compose a small interactive React UI.",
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
