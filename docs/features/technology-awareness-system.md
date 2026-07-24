# Technology Awareness System — DESIGN DEFERRED (feature stub)

> **Status:** parked backlog feature. NOT designed or built yet. Do not start implementation without a
> dedicated design session. Captured 2026-07-24 so the vision is findable when its turn comes.
>
> **Workstream:** Learning Experience (UX) — deliberately separate from the *Curriculum Quality*
> workstream (path authoring). Do not mix the two; parking this is a workstream decision, not just a
> scheduling one.
>
> **Trigger to design:** after the current FastAPI curriculum authoring reaches a natural pause
> (e.g. Path 4 frozen / an internal-QA milestone). Then hold a **Feature Design Session** before any code.

## What it is

Not "technology badges." Badges are only the UI. The feature is a **Technology Awareness System**:
a registry (data model) + badges (UI) + progression (learner value) + navigation.

The insight that named it: badges should not be decoration. They carry context, show a learner's
growing stack, and eventually become navigation.

## Data model — a Technology Registry (single source of truth)

One canonical entry per technology; everything else references it by `id`, so headers, sidebar, search,
technology pages, progress and analytics all generate from one place.

```json
{ "id": "fastapi",     "name": "FastAPI",    "emoji": "⚡", "color": "green", "category": "Framework" }
{ "id": "postgresql",  "name": "PostgreSQL", "emoji": "🐘", "color": "blue",  "category": "Database"  }
{ "id": "python",      "name": "Python",     "emoji": "🐍", "color": "yellow","category": "Language"  }
```

Each Path / Lesson then references only IDs (a small addition to the content model — no per-lesson
duplication of names/emojis):

```json
"technologies": ["python", "fastapi", "postgresql"]
```

Discipline (the author's rule): **2–4 technologies per lesson**, only those actually used. Not 20 logos.

## Surfaces (all generated from the registry)

- **Path header** — the path's technologies as badges ("Technologies you'll use").
- **Lesson header** — the 2–4 relevant to that lesson, for instant context.
- **Course sidebar — progressive tech stack** with unlock states (learned ✓ / current / locked ○):
  gamification + roadmap in one. e.g. `✓🐍 Python  ✓⚡ FastAPI  ✓🐘 PostgreSQL  ○🔐 JWT  ○🧪 Pytest  ○🐳 Docker`.
- **Capstone stack card** — the full stack the learner ends up with.
- **Badges as navigation (later)** — clicking a technology shows where it's used (which paths/lessons)
  and related lessons → a technology page.

## Assets — emoji first, SVG later

- **Phase 1 — emoji.** Zero assets, zero licensing, zero CSP risk, mobile-safe, dark-mode friendly.
  This is the default and covers everything above.
- **Phase 2 (future) — a BUNDLED SVG icon pack** inside Praxis's own assets. **Never hotlinked, never a
  CDN, never an external image URL** (CSP blocks them, licensing is unclear, and they rot). This
  constraint is firm.

## To settle in the design session

Data model + registry shape · badge component + placement · sidebar progression + unlock/locked states ·
emoji vs bundled-SVG cutover · accessibility (badges must not be color-only; need text/aria) ·
mobile behavior · whether badges become navigation in v1 or later.

## Explicitly NOT now

No registry, no components, no external logo images. Curriculum authoring keeps priority until its
milestone; then this gets its own design pass.
