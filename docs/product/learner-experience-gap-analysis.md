# Learner Experience Gap Analysis — navigation vs. the canonical architecture

**Status:** PROPOSED for owner review — **no UI changes have been made.** This is the Track-2
("Learner Experience Review") deliverable: every learner-facing surface audited against the canonical
model in [canonical-product-decisions.md](../architecture/canonical-product-decisions.md). Every
"Current" claim below is code-verified (file:line refs from the surface sweep, 2026-07-25).

## The one root cause (shared by every gap)

The canonical model is **Technology → Domain (specialization, a tree) → Framework (library) → Learning
Path → Lesson**. But the **learner content API exposes no Domain endpoints at all** — every learner
route jumps Technology → flat framework list (`content.py`: `/technologies/{slug}/frameworks` returns
all of a technology's paths in one flat list; the Domain join is internal only). The UI was then built
on that flat shape. Result: learners see `Python → [Python Basics, FastAPI P1…P8, …]` as one mixed
list — the DB is right, the presentation collapses the architecture. React/Next.js/React Native will
hit the identical wall under JavaScript unless this is fixed at the model level, not per-screen.

## Proposed navigation model (the spine every surface adopts)

```
Technology (slug)  →  Specialization (Domain slug-path; branches expand, leaves list paths)
                   →  Learning Path (ordered within its leaf)  →  Lesson
```
- **Learner URLs express the slug path** (business identity per R1), e.g.
  `/learn/python` → `/learn/python/web-development` → `/learn/python/web-development/fastapi` →
  path page → lesson. Old UUID routes 301 to slug routes.
- **Backend additions (additive, read-only):** `GET /content/technologies/{slug}/domains`
  (published-aware domain tree: a node appears only if it transitively contains published lessons) and
  `GET /content/domains/{slug-path}/frameworks`. Nothing existing breaks; the flat endpoint stays as a
  transitional read.
- **"Track" becomes a path, not a technology.** Today `user.learning_track` is a technology slug —
  too coarse (it mixes Fundamentals with FastAPI P8). A learner's active track should identify
  Technology ▸ Domain ▸ Framework (▸ current Path), with technology-only kept as a legacy fallback.

## Per-surface gaps

### 1. Onboarding (`app/onboarding/page.tsx`)
- **Current:** step 3 shows technology cards only; saves `learning_track` = technology slug; generates a roadmap from the whole technology.
- **Problem:** "I want to learn Python" drops the learner into 48 mixed lessons; no "what for?" step.
- **Root cause:** track = technology; no domain data available to the wizard.
- **Proposed:** `I want to learn → Python → Web Development → FastAPI → roadmap starts` (tech → specialization → framework; specializations from the new domains endpoint; sensible default per goal).
- **Backend:** domains endpoint; richer track target on the profile (additive columns or a JSON target; migration needed — flag). **Frontend:** one added wizard step; card copy from domain names/icons.

### 2. Dashboard (`(dashboard)/dashboard/page.tsx`)
- **Current:** flat technology cards ("Learning Library", first 4) + aggregate progress strip.
- **Problem:** no "your track" identity; a learner mid-FastAPI sees generic technology tiles.
- **Proposed:** a primary "Continue your track" card (Python ▸ Web Development ▸ FastAPI ▸ next lesson) + library grouped by specialization.
- **Backend:** none beyond the spine. **Frontend:** dashboard card reads track + next-lesson from the unified continue source (see 5).

### 3. Roadmap (`roadmap/page.tsx` + `api/v1/roadmap.py`)
- **Current:** backend flattens ALL published lessons of the technology, sorts by (learning_level, display_order), and chunks into N weeks by ceil-division — week boundaries are count-based, not curriculum-aware. Customize modal picks a technology.
- **Problem:** the screenshot bug — Python roadmap interleaves Python Basics with FastAPI P1–P8 as one stream; week titles are arbitrary lesson titles.
- **Root cause:** roadmap is technology-scoped and count-chunked; Domain/Path structure ignored.
- **Proposed:** roadmap scoped to the learner's **framework track**; weeks align to **Learning Path boundaries** (a path = a curriculum-designed unit; long paths may span weeks but never mix two paths in one week). Technology-level view becomes a "specialization picker", not a lesson stream.
- **Backend:** `_published_lessons_for_track` gains domain/framework scoping; week-builder groups by path. **Frontend:** week headers show Path names; Customize picks specialization/framework.

### 4. Browse / Learn library (`learn/*`)
- **Current:** `/learn` technologies → `/learn/technologies/[slug]` **flat framework list grouped only by hardcoded learning_level buckets** (Domain tier skipped; nested domains never surfaced) → lessons timeline.
- **Problem:** same mixed-list failure; also two hardcoded level vocabularies (Foundation/Intermediate/Professional vs basic/intermediate/advanced).
- **Proposed:** insert the specialization level: technology page lists **domains** (branch → children, leaf → its paths); path list ordered by `order_index` within its leaf.
- **Backend:** the two new endpoints. **Frontend:** one new route level + breadcrumbs from `FrameworkOut.domain_name` (already served, currently unread).

### 5. Continue Learning
- **Current:** three independent mechanisms — localStorage `LAST_LESSON_KEY` (device-local), roadmap's first-incomplete-task, progress page routing to `/roadmap`.
- **Problem:** inconsistent resumes across devices/surfaces.
- **Proposed:** ONE server-derived source ("resume point" = latest `LessonProgress` activity, falling back to track's next lesson); localStorage only as an offline hint.
- **Backend:** small `GET /progress/resume` (derivable — no new state). **Frontend:** dashboard/learn/roadmap all read it.

### 6. Recommendations
- **Current:** none surfaced; a spaced-repetition review-queue endpoint exists and is consumed by no page.
- **Proposed (later, low priority):** surface the review queue on the dashboard; defer anything smarter to the Mentor OS workstream. No changes now.

### 7. Search (`search/page.tsx`)
- **Current:** flat lesson rows (title/topic/level) with no hierarchy context or filters.
- **Problem:** "FastAPI" returns look-alike lessons with no clue which path/specialization each belongs to.
- **Proposed:** each result shows a `Technology ▸ Specialization ▸ Path` breadcrumb; optional filter chips by technology/specialization.
- **Backend:** search response enriched with the (already-joinable) ancestry. **Frontend:** row layout + chips.

### 8. Deep links / URLs
- **Current:** frameworks and lessons addressed by **UUID**; no URL can express a Domain; slug is only used for technologies.
- **Problem:** violates "business identity is the slug path" (R1); links are opaque and unstable across environments (UUIDs differ per DB rebuild — the pool imports by slug!).
- **Proposed:** slug-path URLs as in the spine; UUID routes kept as 301 redirects.
- **Backend:** slug-path resolvers. **Frontend:** route restructure + link generation helpers.

### 9. Progress (`progress/page.tsx`)
- **Current:** single global aggregates (completion %, XP derived client-side, streak, achievements).
- **Problem:** a learner can't see "FastAPI: 40/48 · Fundamentals: done".
- **Proposed:** per-track breakdown grouped Technology ▸ Specialization ▸ Path (completion per path), above the existing gamified aggregates.
- **Backend:** summary endpoint gains a grouped breakdown (derivable). **Frontend:** grouped section.

### 10. Completion flow
- **Current:** "next" is computed from siblings within the SAME framework (viewer + practice both); when a path's lessons end, navigation dead-ends. Completion happens in practice workspace; roadmap syncs by lesson_id.
- **Problem:** finishing FastAPI P1 never suggests P2; path/track completion is celebrated nowhere.
- **Proposed:** at path end → "Path complete → start {next path in this leaf}" (by `order_index`); at leaf end → specialization-complete moment; wire the same into roadmap's unlock.
- **Backend:** tiny "next path" resolver (derivable). **Frontend:** end-of-path card in viewer/practice.

## Sequencing (per the two-track plan — curriculum pipeline untouched)

```
1. Owner reviews/approves this analysis + navigation model   ← we are here
2. Backend read endpoints (additive; no learner-visible change)
3. Navigation redesign per surface (design pass on 1–10, priority: Browse → Roadmap → Onboarding → Continue → Search → Progress → Completion)
4. UI implementation behind normal review; UUID→slug redirects last
```

**Out of scope for this workstream:** curriculum content, CCSS, publishing, Mentor OS recommendations.
