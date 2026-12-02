# Praxis924 — seed React Fundamentals Path 3 "Effects & Data Fetching" (human-approved blueprint).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The component tree from Paths 1-2 connects to the outside world. Owner refinements baked in
# (2026-07-25): document.title before the timer; "[] means depends on nothing" (never "runs once");
# cleanup shows a timer + a tiny subscription CONCEPT; JSONPlaceholder framed as a practice API;
# loading/error/success are MUTUALLY EXCLUSIVE; a derived-values anti-pattern box; the API User ->
# Profile transform mapping (real APIs are rarely shaped how you want); StrictMode awareness only.
#
#   python -m app.scripts.seed_react_path3 [--dry-run] [--reseed]

import argparse
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, Technology, LessonSection, Exercise, ContentStatus, GenerationStatus, LessonLevel

from app.scripts.seed_fastapi_path2 import _slugify

TECH_SLUG = "javascript"
AREA_SLUG = "frontend-development"
FW_SLUG = "react"
PATH_NAME = "Effects & Data Fetching"
PATH_SLUG = "effects-and-data-fetching"

CAPSTONE = (
    "This is React Path 3, continuing DIRECTLY from Path 2 (Interactive UIs). NORTH STAR: the learner "
    "connects the component tree to the OUTSIDE WORLD — the correct mental model for useEffect "
    "(SYNCHRONIZATION, not lifecycle), fetching data over the network, and professional loading / error "
    "/ success UI. After this path, the same tree the learner has grown since Path 1 renders LIVE data.\n"
    "\n"
    "FRAMEWORK PHILOSOPHY: the core question of every effect is 'what OUTSIDE thing should this "
    "component stay synchronized with?'. Effects are an ESCAPE HATCH, not a default tool: anything "
    "computable from existing state/props is computed DURING RENDER, never in an effect. Path 2's "
    "derive-don't-duplicate rule matters even more here. Data fetching is a UI problem as much as a "
    "network problem: what renders while loading, on error, on success — all three are first-class.\n"
    "\n"
    "REACT INVARIANTS (conceptual truths):\n"
    "INVARIANT 1 (Effects synchronize with the outside world) — timers, the network, subscriptions, the "
    "document. NEVER for derived values. Include the classic anti-pattern box: deriving fullName from "
    "firstName + lastName in an effect is WRONG — calculate it during render. This is the single most "
    "valuable useEffect lesson.\n"
    "INVARIANT 2 (The dependency array is honest) — teach `[]` as 'this effect DEPENDS ON NOTHING', "
    "never as 'runs once'; a dependency array that lies about what the effect uses causes stale-value "
    "bugs.\n"
    "INVARIANT 3 (Effects clean up after themselves) — whatever an effect starts (a timer, a "
    "subscription) its cleanup stops. Show a timer concretely and a tiny subscription as a CONCEPT "
    "(no heavy implementation).\n"
    "INVARIANT 4 (Fetch UI has three MUTUALLY EXCLUSIVE states) — loading, error, and success render "
    "EXCLUSIVELY: never 'Loading...' and data on screen together. Empty state handled on success.\n"
    "INVARIANT 5 (Fetched data is ordinary state) — one-way data flow is unchanged: the parent owns "
    "fetched data in useState, children receive it via props (Path 2's rules apply to network data).\n"
    "INVARIANT 6 — Functional components with useState/useEffect only; each lesson EXTENDS the same "
    "tree from Paths 1-2 (App, ProfileCard, StatsCard, ActionButton, ProfileForm), never a fresh app.\n"
    "\n"
    "DATA SOURCE: JSONPlaceholder (jsonplaceholder.typicode.com/users) — framed explicitly as a "
    "PRACTICE API for learning, NOT a production backend. And teach the REAL-API MAPPING lesson: the "
    "API returns User objects shaped differently from our Profile — fetch Users, TRANSFORM them into "
    "the Profile shape the tree already renders (real APIs are rarely shaped the way your UI wants; "
    "the transform is normal, professional code).\n"
    "\n"
    "StrictMode: at most a short awareness note ('in development React may run your effect twice to "
    "surface bugs — this is expected') — do NOT explain React internals.\n"
    "\n"
    "CANONICAL LEARNING OBJECTS: useEffect, the dependency array, the cleanup function, fetch, and the "
    "loading/error states — plus the continuing App, ProfileCard, StatsCard, ActionButton, ProfileForm, "
    "useState and props. Reuse the EXACT component names from Paths 1-2."
)

EXCLUSIONS = (
    "the Context API, reducers and useReducer, custom hooks, React Query, SWR, axios, AbortController "
    "beyond a mention, routing, Next.js, Suspense and Server Components, TypeScript, POST/mutations "
    "(this path is fetch-only reads), authentication, WebSockets, and styling frameworks"
)

LESSONS = [
    {
        "title": "What Effects Are For",
        "topic": "The synchronization mental model: effects connect a component to things OUTSIDE React. "
                 "First example: syncing document.title with state (immediately visible 'outside "
                 "render'); second: a simple timer. The anti-pattern box: deriving fullName from "
                 "firstName + lastName belongs in RENDER, never in an effect.",
        "objective": "Explain what useEffect is for (synchronizing with the outside world), sync "
                     "document.title with state, and identify when an effect is NOT needed.",
        "level": "intermediate",
    },
    {
        "title": "The Dependency Array",
        "topic": "What the dependency array declares: [] means 'this effect depends on NOTHING' (never "
                 "taught as 'runs once'); [dep] re-synchronizes when dep changes; omitting the array; "
                 "honest dependencies and the stale-value bugs a lying array causes.",
        "objective": "Use the dependency array correctly — [] as 'depends on nothing', [dep] as "
                     "re-synchronize on change — with honest dependencies.",
        "level": "intermediate",
    },
    {
        "title": "Cleanup",
        "topic": "Whatever an effect starts, its cleanup stops: return a cleanup function; a concrete "
                 "interval timer cleaned up properly; a tiny subscription example as a concept; when "
                 "cleanup runs; a brief StrictMode awareness note (dev may run effects twice to surface "
                 "bugs — expected, not an error).",
        "objective": "Write effects with cleanup functions (timer cleared, subscription concept) and "
                     "explain when cleanup runs.",
        "level": "intermediate",
    },
    {
        "title": "Fetching Data",
        "topic": "fetch inside an effect with [] (depends on nothing — fetch on mount); response.json() "
                 "into state; JSONPlaceholder /users as a PRACTICE API; the real-API mapping: transform "
                 "the API's User shape into our Profile shape so the SAME ProfileCard list renders live "
                 "data.",
        "objective": "Fetch users from the practice API in an effect, transform them to the Profile "
                     "shape, and render them with the existing ProfileCard list.",
        "level": "intermediate",
    },
    {
        "title": "Loading & Error States",
        "topic": "The three MUTUALLY EXCLUSIVE render states — loading, error, success — never "
                 "'Loading...' and data together; modelling them with state; conditional rendering "
                 "(Path 2 skill) for spinner text, an error message with retry-by-refresh framing, and "
                 "the empty state on success.",
        "objective": "Render mutually exclusive loading/error/success (+ empty) states for the fetched "
                     "profile list.",
        "level": "intermediate",
    },
    {
        "title": "The Connected Component Tree",
        "topic": "Assembling the path: App fetches on mount, transforms Users -> Profiles, holds them in "
                 "state, renders the three exclusive states, and the same tree from Paths 1-2 "
                 "(ProfileCard, StatsCard, ActionButton, ProfileForm) now runs on live data end-to-end.",
        "objective": "Assemble fetch + transform + exclusive states into the same component tree, "
                     "rendering live data end-to-end.",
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
    parser = argparse.ArgumentParser(description="Seed React Fundamentals Path 3 (Effects & Data Fetching).")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--reseed", action="store_true")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        tech = db.query(Technology).filter(Technology.slug == TECH_SLUG).first()
        if not tech:
            print("JavaScript technology not found."); return 1
        area = db.query(Domain).filter(Domain.technology_id == tech.id,
                                       Domain.parent_domain_id.is_(None), Domain.slug == AREA_SLUG).first()
        domain = db.query(Domain).filter(Domain.technology_id == tech.id,
                                         Domain.parent_domain_id == area.id, Domain.slug == FW_SLUG).first() if area else None
        if not domain:
            print("React domain not found — run seed_react_path1 first."); return 1

        framework = db.query(Framework).filter(Framework.domain_id == domain.id,
                                               Framework.slug == PATH_SLUG).first()
        if not framework:
            order = db.query(Framework).filter(Framework.domain_id == domain.id).count()
            framework = Framework(
                domain_id=domain.id, name=PATH_NAME, slug=PATH_SLUG,
                description="Connect the component tree to the outside world — useEffect done right, "
                            "data fetching, and professional loading/error/success UI.",
                learning_outcome="Learner can synchronize components with the outside world via "
                                 "useEffect (honest dependencies, cleanup) and render fetched data "
                                 "with mutually exclusive loading/error/success states.",
                order_index=order,
            )
            if not args.dry_run:
                db.add(framework); db.flush()
            print(f"{'[dry-run] would create' if args.dry_run else 'Created'} path: {PATH_NAME}")

        touched = 0
        for i, lesson in enumerate(LESSONS):
            slug = _slugify(lesson["title"])
            existing = framework.id and db.query(ContentItem).filter(
                ContentItem.framework_id == framework.id, ContentItem.slug == slug).first()
            if existing:
                if not args.reseed:
                    print(f"  L{i+1} exists, skipping: {lesson['title']}"); continue
                if not args.dry_run:
                    existing.raw_content = _raw_content(lesson)
                    existing.topic = lesson["topic"][:255]
                    existing.level = LessonLevel(lesson["level"])
                    _reset_generation(db, existing)
                touched += 1; continue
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
            db.rollback(); print("\n[dry-run] nothing written.")
        else:
            db.commit(); print(f"\nDone. {touched} lesson(s) seeded. Framework id: {framework.id}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
