# Learner Experience (LX) — UX Gap Report

**Date:** 2026-07-25 · **Status:** Findings final; §7 navigation model is a PROPOSAL awaiting owner review
**Owner decision that triggered this:** curriculum authoring is **paused** (React Path 3 held); the
learner experience is now the highest priority. The curriculum pipeline is proven (140 published
lessons live); the learner-facing presentation of it is not.

**Scope rule (binding):** this workstream redesigns **presentation only**. The curriculum, the
canonical model ([`canonical-product-decisions.md`](../architecture/canonical-product-decisions.md)),
the content pool, and the admin hierarchy are **not** touched.

---

## 1. The one-sentence problem

The canonical model is **Technology → Domain → Framework → Learning Path → Lessons**, but every
learner surface collapses it to **Technology → flat path list → lessons** — so a Python beginner
sees "Python Basics, Control Structures, FastAPI Getting Started, SQLAlchemy, Alembic, JWT, Testing,
Advanced FastAPI" as one undifferentiated roadmap and cannot tell whether they are learning Python
or FastAPI.

**Admin hierarchy ≠ learner hierarchy.** The admin console renders the full domain tree
(breadcrumbs, drag-drop, pickers). The learner gets none of it — not because the data is missing,
but because **no learner endpoint and no learner screen ever reads the Domain tier**.

## 2. Method

Two full audits against the frozen canonical IA, 2026-07-25:
- every learner-facing frontend screen (onboarding → dashboard → browse → roadmap → lesson viewer →
  progress → search → nav shell), with file:line evidence;
- every learner-facing backend endpoint and repository read-path (`content.py`, `roadmap.py`,
  `progress.py`, schemas, models), with file:line evidence.

## 3. Where the hierarchy is dropped (root causes, ranked)

The flattening is **systemic, not one screen's bug**. Four drop points, in causal order:

### RC-1 · Backend: no learner endpoint exposes the Domain tier — at all
- Domain CRUD/read lives only under `/admin` ([api/v1/__init__.py](../../backend/app/api/v1/__init__.py) mounts;
  `DomainOut` used only by `admin.py`).
- `GET /content/technologies/{slug}/frameworks` → `content_repository.list_frameworks`
  ([content_repository.py:424-441](../../backend/app/repositories/content_repository.py)) joins
  `Framework → Domain → Technology` and returns **every framework under every domain of the
  technology in one flat list**, sorted by `(learning_level, display_order, created_at)`. The
  domain is loaded (joinedload) but used only to derive name strings — **never to group, and
  `Domain.order_index` is in no learner sort key**.
- A domain-scoped read (`list_frameworks_for_domain`, L458) **already exists and no learner
  endpoint calls it**.

### RC-2 · Backend: the roadmap is keyed on Technology and concatenates across domains
- `_published_lessons_for_track` ([roadmap.py:152-174](../../backend/app/api/v1/roadmap.py))
  filters by `Technology.slug == user.learning_track` — every published lesson of **all**
  frameworks in **all** domains of that technology, in one list. Sort key:
  `(framework.learning_level, framework.display_order, framework.created_at, item.order_index)` —
  **domain absent**.
- `_build_roadmap_from_lessons` (L184-226) slices that flat list into week-chunks purely by list
  position (`per_week = ceil(n/weeks)`), so **a week can straddle Python-Fundamentals and FastAPI**.
  This is the exact screenshot the owner flagged.

### RC-3 · Schemas: a lesson carries no hierarchy above its framework
- `ContentSummaryOut` ([schemas/content.py:407-424](../../backend/app/schemas/content.py)) carries
  only `framework_id` — no domain, no technology, no framework name. `FrameworkOut` *does* carry
  `domain_id` + `domain_name` (derived), which is the **only** domain signal that ever reaches a
  learner — and the UI never reads it.
- There is no composite "journey"/"catalog tree" learner schema anywhere.

### RC-4 · Frontend: the learner client has no domain concept
- `content-service.ts:106-133` — four calls (technologies, frameworks-flat, lessons, lesson); **zero
  domain calls**. Grep for `domain` across `app/(dashboard)/` and `components/` = no matches.
- Technology page ([learn/technologies/[techSlug]/page.tsx:31,55-64](../../frontend/src/app/(dashboard)/learn/technologies/%5BtechSlug%5D/page.tsx))
  groups the flat framework list only by the hardcoded triplet
  `["Foundation","Intermediate","Professional"]` — level buckets, never domain groups.

**Tracker context:** this was a *known deferral*, not an oversight — project-plan Gate 0 Phase 3.4
"learner domain browse" is open, marked "deferrable while Python is single-domain." With FastAPI V1
(8 paths) + Python Fundamentals (7 paths) + React live, **that deferral condition has expired**.

## 4. Screen-by-screen gap findings

| # | Screen | What the learner sees | Gap vs canonical journey |
|---|--------|----------------------|--------------------------|
| 1 | **Onboarding** (`app/onboarding/page.tsx`) | 6-step wizard: goal, experience, **track = one Technology**, focus areas (hardcoded per goal), timeline. Saved to profile via `PATCH /users/me`. | Track selection stops at Technology — no domain/area interest ("Web Dev vs AI/ML"), so nothing downstream can scope the journey below Technology. "Known skills" chips are a hardcoded 7-item list, not the catalog. |
| 2 | **Dashboard** (`(dashboard)/dashboard/page.tsx`) | Technology cards + global progress strip + goal-aware CTA. | No "continue learning" here (that lives on `/learn` off localStorage); no journey state; curriculum appears only as Technology tiles. |
| 3 | **Learn home** (`learn/page.tsx`) | Technology grid; "Continue where you left off" button. | Resume pointer is **localStorage-only** (`learn.lastLesson`) — device-local, lost on new device/browser; server has no last-position state at all. |
| 4 | **Technology page** (`learn/technologies/[techSlug]/page.tsx`) | "Learning Roadmap": all paths in 3 flat level buckets. | **The flagship flattening screen.** Fundamentals and FastAPI paths render as undifferentiated sibling cards; no domain sections; no "start here" pointer; no per-path progress. |
| 5 | **Path timeline** (`learn/frameworks/[fwId]/page.tsx`) | Numbered lesson timeline with completion ticks, outcome banner. | Best screen in the app — but an island: no breadcrumb up, and Prev/Next **dead-ends at the path boundary** with no "next path" handoff. |
| 6 | **Lesson viewer** (`learn/lessons/[lessonId]/page.tsx`) | Chapter rail (grouped by lesson level), Prev/Next within one path. | Header breadcrumb is URL-derived and strips IDs → shows "Learn › Lessons", never Technology/Domain/Path names. No cross-path continuation. |
| 7 | **Roadmap** (`roadmap/page.tsx`) | Week accordion, task lists, journey %, Continue CTA, week locking. | Richest guidance in the app, built on the flattened stream (RC-2): weeks mix domains/frameworks; the only labels are free-string `tag` chips (= lesson level, not path/domain). Customize modal's "track" = Technology only. |
| 8 | **Progress** (`progress/page.tsx`) | Global ring, XP, streak, achievements. | No per-domain/per-path breakdown — backend `framework_progress` (per-path completion incl. technology name) **exists** but is only used internally for an email, never surfaced. |
| 9 | **Search** (`search/page.tsx`) | Flat cross-curriculum lesson list, level tag only. | Results carry no path/domain context (RC-3 — schema has nothing to show). |
| 10 | **Nav shell** (`(dashboard)/layout.tsx`) | Sidebar: Dashboard, Search, Lucy, Messages, Roadmap. | **No "Learn/Library" entry in the persistent nav** — the curriculum browse tree is reachable only via dashboard cards. |

**Journey affordances absent everywhere:** no prerequisites model (roadmap "locking" is purely
positional), no cross-path "what's next", no server-side resume, no per-area progress, no
recommendation surface (the Mentor OS planner exists but is skill-graph-based and dormant until
exercises are skill-tagged).

## 5. What already exists to build on (do NOT rebuild these)

The fix is far smaller than it looks — most raw material is already in place:

- **`FrameworkOut.domain_id` + `domain_name`** already reach the client on the flat list — client-side
  domain grouping is possible with zero backend change (candidate first slice).
- **`list_frameworks_for_domain`** (repo) + full admin domain-tree machinery — a learner catalog-tree
  endpoint is mostly composition, not new queries.
- **Ordering columns on every tier** (`Technology.order_index`, `Domain.order_index`,
  `Framework.display_order`, `ContentItem.order_index`) — the journey's order is already authored;
  learner queries just ignore `Domain.order_index`.
- **`LearningLevel`** (Foundation/Intermediate/Professional) on Framework — the owner's level bands
  exist as data.
- **`progress_repository.framework_progress`** — per-path completion %, ready to power per-area
  progress and "continue".
- **Onboarding state on the user** (`goal`, `learning_track`, `experience_level`, `focus_areas`,
  `target_timeline_weeks`, `onboarding_completed`) — personalization inputs already captured.
- **Admin UI patterns** (DomainBreadcrumb/DomainTree) — interaction patterns to adapt, not invent.

**Known holes** (no quick reuse exists): no prerequisites model; no server-side last-position/resume
state; no "next uncompleted lesson" query; `ContentSummaryOut` carries no upward hierarchy.

## 6. Prod data-shape caveat (affects any grouping UI)

Per the canonical doc's appendix, live data has known placement gaps: **FastAPI sits in a flat leaf
domain directly under Python** (missing the Web Development branch), same for ASP.NET Core; React is
correctly under JavaScript ▸ Frontend Development ▸ React. So a naive "group by domain" on today's
data yields Python → {Core/Fundamentals, fastapi} — better than flat, but not yet the canonical
picture. The LX design must render **whatever the tree is** faithfully; fixing placements stays a
separate data-migration task
([`hierarchy-canonical-migration-plan.md`](../plans/hierarchy-canonical-migration-plan.md)), not an
LX task. LX must not hardcode around the gap (no invented mappings — canonical doc §3).

## 7. PROPOSED navigation model (for owner review — no code until approved)

Design principle: **the learner sees a journey; the admin sees entities.** The learner IA is a
*projection* of the canonical model, not a mirror of the DB.

### 7.1 The journey projection (matches the owner's sketch)

```
/learn                       → pick a Technology (unchanged)
/learn/technologies/python   → THE JOURNEY PAGE (redesigned):
                                sections = DOMAINS (areas), ordered by Domain.order_index,
                                grouped under level bands (Foundation / Intermediate / Professional)
                                📘 Fundamentals        [n paths · x% done]   ← Foundation
                                🌐 Web Development     [FastAPI · …]         ← Intermediate
                                🤖 AI / ML (coming)                          ← Intermediate
/learn/…/domains/web-development → domain page: its frameworks (FastAPI) → each framework's
                                    ordered paths (Path 1..N) with per-path progress
/learn/frameworks/{path}     → path timeline (keep — already the best screen)
/learn/lessons/{id}          → lesson viewer (keep) + REAL breadcrumb
                                (Python › Web Development › FastAPI › Path 2 › Lesson 7)
```

Simple cases collapse gracefully: a domain holding paths directly (Fundamentals) skips the
framework hop; a technology with one domain shows one section — the projection never *adds* clicks
where the tree is shallow.

### 7.2 Journey affordances (the "guided" part)

1. **Server-side "continue learning"** — one endpoint returning the learner's next uncompleted
   lesson per active path (+ last-position), replacing the localStorage pointer; surfaced on
   Dashboard, Learn home, and each journey page.
2. **Per-area progress** — surface the existing `framework_progress` data on journey/domain pages
   and on `/progress` (per-domain and per-path bars, not just a global ring).
3. **Cross-path continuation** — finishing a path's last lesson offers the next path in
   `display_order` instead of dead-ending.
4. **Real breadcrumbs** — name-based (Technology › Domain › Framework › Path), replacing the
   URL-segment breadcrumb on all learn surfaces.
5. **"Learn" restored to the persistent nav** (sidebar + mobile).

### 7.3 Roadmap: contain, don't rebuild (recommendation)

The `/roadmap` week-slicer is the loudest complaint but the *product question* ("is a week-based
AI schedule the right guidance model, vs the journey itself being the roadmap?") deserves its own
decision. Recommendation for slice 1: make roadmap weeks **path-aware** (never straddle a path; week
titles = path names) — a contained backend change to the sort/chunk logic — and defer the bigger
"roadmap vs journey" question to its own review.

### 7.4 Suggested slices (each independently shippable, owner reviews each)

- **Slice 1 — stop the bleeding, zero schema change:** journey page grouped by domain (client-side
  on existing `domain_id/domain_name`, or a thin catalog-tree endpoint), real breadcrumbs, "Learn"
  nav item, path-aware roadmap weeks.
- **Slice 2 — journey state:** continue-learning endpoint + per-area progress surfacing +
  cross-path continuation.
- **Slice 3 — onboarding alignment:** track selection gains an area/domain step (from the catalog,
  not hardcoded chips); dashboard becomes journey-aware.
- **Later / separate decisions:** prerequisites model, roadmap-vs-journey product decision,
  recommendations (waits for Mentor OS skill tagging — do not duplicate it in LX).

### 7.5 Open decisions for the owner

1. **Where do level bands live?** `learning_level` exists on Framework (path), not Domain. Options:
   (a) derive a domain's band from its paths' min level; (b) add a `learning_level` to Domain
   (schema change — needs its own proposal); (c) curate band membership per technology in the
   journey config. Recommendation: **(a) derive** for slice 1; revisit only if it mislabels.
2. **Client-side grouping vs new catalog-tree endpoint** for slice 1 (fastest vs cleanest).
   Recommendation: thin endpoint (`GET /content/technologies/{slug}/journey`) — the projection
   logic belongs server-side, and search/lesson schemas will want the same hierarchy context.
3. **Roadmap scope** — accept the "contain, don't rebuild" recommendation (§7.3)?
4. **Naming** — learner-facing labels for domains ("Web Development") come straight from Domain
   names, with icons/copy curated where? (Suggest: a display-metadata field later; hardcode nothing.)

## 8. Explicitly out of scope

- Any change to curriculum content, the content pool, CCSS, lesson/exercise data.
- Any change to the canonical model or admin hierarchy.
- Fixing the FastAPI/ASP.NET placement gaps (separate migration plan).
- Mentor OS / recommendations engine work (frozen; LX must not fork it).
