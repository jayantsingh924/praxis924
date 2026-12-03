# Praxis924 — seed React Fundamentals Path 2 "Interactive UIs: State, Forms & Lifting State".
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Continues React Path 1's COMPONENT TREE and makes it interactive. Subject is UI thinking:
# where state lives and how data flows. Canonical placement: JavaScript > Frontend Development
# > React (leaf) > this path. Blueprint pre-registered in curriculum_validation.BLUEPRINTS.
#
#   python -m app.scripts.seed_react_path2 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, Technology, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

TECH_SLUG = "javascript"                       # MUST already exist
AREA_SLUG = "frontend-development"             # branch domain (created by React Path 1)
FW_SLUG = "react"                              # leaf domain = the React framework
PATH_NAME = "Interactive UIs: State, Forms & Lifting State"
PATH_SLUG = "state-forms-and-lifting-state"

CAPSTONE = (
    "This is React Path 2, continuing DIRECTLY from React Path 1 (Components & Rendering). NORTH STAR: the "
    "learner makes the component tree TRULY INTERACTIVE — the component tree becomes interactive by making "
    "React state the SINGLE SOURCE OF TRUTH for user interaction. After this path the learner can handle "
    "user input with controlled inputs, build forms, and lift shared state to the right component so the "
    "tree responds to the user. This path does NOT cover useEffect, data fetching, Context, routing or "
    "Next.js — those are later paths.\n"
    "\n"
    "FRAMEWORK PHILOSOPHY: the core question of every lesson is 'whose state is this, and how does the data "
    "flow to the components that need it?'. Path 1 taught how to COMPOSE components; Path 2 teaches how "
    "those components COMMUNICATE. Data flows DOWN through props; changes flow UP through callbacks. Teach "
    "the mental model of state and data flow, not form syntax.\n"
    "\n"
    "REACT INVARIANTS (conceptual truths this path pins — NOT implementation choices):\n"
    "INVARIANT 1 (UI is a function of state) — The UI is DERIVED FROM STATE: you describe what the UI "
    "should look like for the current state, and when state changes React RE-RENDERS the affected UI. You "
    "never manually mutate the DOM. This is the most fundamental React mental model.\n"
    "INVARIANT 2 (One-way data flow) — Data flows DOWN via props; changes flow UP via callbacks. Never the "
    "reverse.\n"
    "INVARIANT 3 (State ownership) — State lives in the component that OWNS the data. Shared state belongs "
    "in the CLOSEST COMMON PARENT of the components that use it.\n"
    "INVARIANT 4 (Controlled inputs, single source of truth) — An input's value comes FROM state and "
    "changes THROUGH the state setter via onChange. React state, not the DOM, is the single source of "
    "truth for form fields.\n"
    "INVARIANT 5 (Derive, don't duplicate) — A value that can be computed from existing state or props is "
    "COMPUTED DURING RENDER (a filtered list, a count), never stored as separate state.\n"
    "INVARIANT 6 (Immutable updates) — State is updated only through its setter with a NEW value, never "
    "mutated in place.\n"
    "INVARIANT 7 (Functional components + hooks only) — Functional components and useState only; NO "
    "useEffect, NO data fetching, NO Context, NO reducers, NO class components. Each lesson EXTENDS Path "
    "1's tree; it never rebuilds it.\n"
    "\n"
    "LEARNING CONTINUITY ARTIFACT: the SAME component tree from Path 1 (App, ProfileCard, StatsCard, "
    "ActionButton) CONTINUES and becomes interactive — no new project. App now OWNS a list of profiles in "
    "state; a new ProfileForm adds to it; the list renders ProfileCards; ActionButton toggles UI. Reuse "
    "the EXACT Path 1 component names; ADD ProfileForm. Once a component appears it persists and is "
    "extended, never renamed.\n"
    "\n"
    "CANONICAL LEARNING OBJECTS (CCOs): the controlled input (value + onChange), the form (onSubmit + "
    "preventDefault), lifting state up, conditional rendering, and derived state — plus the pinned "
    "components App, ProfileCard, StatsCard, ActionButton and the new ProfileForm. Use onChange and "
    "onSubmit as the canonical interaction handlers.\n"
    "\n"
    "CROSS-PATH BRIDGE: the learner ALREADY knows components, JSX, props, useState, event handlers "
    "(onClick), composition and rendering lists with map from React Path 1 — USE them as known, do NOT "
    "re-teach them. Path 2's new material is user input, forms, and where shared state lives."
)

EXCLUSIONS = (
    "useEffect and component lifecycle, data fetching / APIs / fetch, the Context API, reducers and "
    "useReducer, custom hooks, refs and useRef, memoization (useMemo/useCallback/React.memo), routing, "
    "Next.js, class components, TypeScript, styling frameworks and CSS libraries (including Tailwind), and "
    "form or validation libraries (Formik, react-hook-form, yup)"
)

LESSONS = [
    {
        "title": "State That Changes",
        "topic": "Going deeper with useState: holding several pieces of state, updating state in response to "
                 "events, and seeing the UI re-render as a function of state — building on Path 1's first "
                 "useState. The component tree from Path 1 starts holding real interactive state.",
        "objective": "Use useState for several values and update it from events so the UI re-renders as a "
                     "function of state.",
        "level": "basic",
    },
    {
        "title": "Controlled Inputs",
        "topic": "The controlled-input pattern: binding an input's value to state and updating it through "
                 "onChange, so React state is the single source of truth for the field. Reading what the "
                 "user typed from state.",
        "objective": "Build a controlled input whose value comes from state and updates via onChange (React "
                     "state as the single source of truth).",
        "level": "basic",
    },
    {
        "title": "Building a Form",
        "topic": "Composing several controlled fields into a ProfileForm: handling onSubmit with "
                 "preventDefault, reading the whole form's state, and producing a new profile — the form is "
                 "a component in the same tree.",
        "objective": "Build a ProfileForm with several controlled fields and an onSubmit handler "
                     "(preventDefault) that reads the form state.",
        "level": "intermediate",
    },
    {
        "title": "Lifting State Up",
        "topic": "Moving shared state to the closest common parent: App owns the profiles list, ProfileForm "
                 "reports a new profile UP via a callback, and ProfileCards receive data DOWN via props — "
                 "one-way data flow made concrete.",
        "objective": "Lift shared state to the closest common parent (App owns the profiles list) and wire "
                     "children with props down and callbacks up.",
        "level": "intermediate",
    },
    {
        "title": "Conditional & Derived Rendering",
        "topic": "Rendering from state: showing or hiding UI based on state (empty states, toggles) and "
                 "deriving values during render — a filtered list, a count — instead of storing them as "
                 "separate state.",
        "objective": "Render conditionally from state and derive values (filtered list, counts) during "
                     "render rather than storing them in state.",
        "level": "intermediate",
    },
    {
        "title": "The Interactive Component Tree",
        "topic": "Assembling the path into one coherent interactive UI: App owns the state, ProfileForm adds "
                 "profiles, the list renders and filters ProfileCards, ActionButton toggles — the same "
                 "Path 1 component tree, now fully interactive with state as the single source of truth.",
        "objective": "Assemble state, a form, lifted state and derived rendering into one interactive App "
                     "component tree (the same tree from Path 1, now interactive).",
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
    parser = argparse.ArgumentParser(description="Seed React Fundamentals Path 2 (State, Forms & Lifting State).")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; write nothing")
    parser.add_argument("--reseed", action="store_true", help="Overwrite + reset existing lessons")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        tech = db.query(Technology).filter(Technology.slug == TECH_SLUG).first()
        if not tech:
            print(f"Technology {TECH_SLUG!r} not found — run seed_javascript_path1 first.")
            return 1
        area = (db.query(Domain).filter(
            Domain.technology_id == tech.id, Domain.parent_domain_id.is_(None),
            Domain.slug == AREA_SLUG).first())
        if not area:
            print(f"Domain {AREA_SLUG!r} not found — run seed_react_path1 first.")
            return 1
        domain = (db.query(Domain).filter(
            Domain.technology_id == tech.id, Domain.parent_domain_id == area.id,
            Domain.slug == FW_SLUG).first())
        if not domain:
            print(f"React domain not found under {AREA_SLUG!r} — run seed_react_path1 first.")
            return 1

        framework = (db.query(Framework)
                     .filter(Framework.domain_id == domain.id, Framework.slug == PATH_SLUG).first())
        if not framework:
            order = db.query(Framework).filter(Framework.domain_id == domain.id).count()
            framework = Framework(
                domain_id=domain.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Make the React component tree interactive — controlled inputs, forms, lifting "
                            "state up, and conditional/derived rendering — with state as the single source "
                            "of truth.",
                learning_outcome="Learner can handle user input with controlled inputs, build forms, lift "
                                 "shared state to the right component, and render conditionally/derived "
                                 "from state.",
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
