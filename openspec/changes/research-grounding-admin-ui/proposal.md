## Why

The research-augmented-generation engine is built and its admin API is complete — pack build,
status, runs, enable/disable, and per-lesson provenance all exist and are tested. But **no admin
surface reaches most of it**: `SetupPanel` ("Setup & sources") offers syllabus generation, dataset
upload and lesson ingest, and nothing else, so an admin cannot build a Research Pack, see whether
one is ready, or tell that a path is grounded in one. The capability is unreachable from the product
it was built for — engine installed, steering wheel not connected.

Two adjacent gaps make the same workflow unusable end-to-end: a Learning Path's lesson list has no
**Add Lesson** affordance at all (lessons arrive only via syllabus generation or the ingest form
buried in the setup drawer), and there is no way to insert a lesson **between** two existing ones,
so correcting a syllabus means regenerating it. And because generation silently auto-selects any
ready pack, an admin who wants one lesson generated without research has no way to say so.

## What Changes

- **Learning Path → Setup & sources gains a Research & Grounding section.** Pack status
  (`ready` / `building` / `failed` / disabled / stale), pinned version, sources discovered vs
  admitted, evidence chunk count, and a Build/Refresh Research action. Reads
  `GET /admin/frameworks/{fw_id}/research`; builds via `POST /admin/frameworks/{fw_id}/research`.
- **A path-level "Use external trusted sources" toggle**, implemented as the existing pack
  enable/disable kill switch (`POST /admin/research/packs/{id}/{enable,disable}`) — not a new
  setting. When `RESEARCH_ENABLED` is off globally, the section renders read-only and says so,
  because no pack can ground anything in that state.
- **Research is built ONCE per Learning Path.** No admin action ever triggers a fetch per lesson;
  Generate / Regenerate / Improve Missing Parts / Revise all read the existing pack.
- **Lesson list gains Add Lesson, including insert-between.** A create affordance in the lesson
  outline plus per-gap insertion, using `order_index` on `POST /admin/frameworks/{fw_id}/content`
  followed by the existing `PATCH /frameworks/{fw_id}/content/reorder` to renumber successors.
- **Create Lesson offers a grounding choice**: Research-backed (default when the path's pack is
  usable) vs Standard. When no usable pack exists the control explains *why* research is
  unavailable and falls through to standard — it never blocks creation or generation.
- **A per-lesson research opt-out** (`use_research`) is threaded through generate / regenerate /
  fill-gaps and **persisted on the lesson**, so Regenerate honours the original choice instead of
  silently re-acquiring research. This is the only behavioural change outside the frontend.
- **Graceful fallback everywhere.** Research disabled, missing, not-yet-`ready`, failed, or opted
  out ⇒ standard grounding, surfaced as an explanation rather than an error.
- **Lesson-detail provenance (badge + sources panel) is already built** — `GroundingPanel` and
  `LessonHeader`'s `groundingMode`, fed by `GET /admin/content/{id}/provenance`. In scope for
  **verification only**, not reimplementation.

Explicitly **not** changing: `research_workflow.py`, `research_service.py`,
`research_providers.py`, `source_registry.py`. Ranking, licence policy, the fail-open rule, the
`MAX_SOURCE_CHARS` contract and per-consumer retrieval are all untouched. Draft-first/publish
behaviour is untouched.

## Capabilities

### New Capabilities
- `research-grounding-admin-ui`: admin surfaces for the research pack lifecycle on a Learning Path
  (status, provenance counters, build/refresh, path-level enable/disable) and the grounding choice
  presented at lesson creation, including every unavailable-research fallback state.

### Modified Capabilities
- `admin-content`: lesson creation gains an in-outline **Add Lesson** affordance and
  insert-between-two-lessons positioning, which the current create paths do not offer.
- `content-generation`: generation accepts an optional per-lesson `use_research` opt-out, persisted
  on the lesson so regeneration and fill-gaps preserve the choice. Absent ⇒ today's behaviour
  exactly (auto-select a usable pack).

## Impact

**Frontend (most of the work)**
- `app/admin/frameworks/[fwId]/_components/SetupPanel.tsx` — new Research & Grounding section.
- New `ResearchPanel.tsx` (+ a `useResearch` hook alongside `useDataSources.ts`) — pack status,
  counters, build/refresh, enable/disable, build polling.
- `LessonOutline.tsx` / `LessonRow.tsx` / `useFrameworkLessons.ts` — Add Lesson + gap insertion.
- New create-lesson modal built on `shared/ui/modal.tsx` with the grounding choice.
- `domains/curriculum/api/admin-service.ts` — research client fns (none exist today) + `use_research` on the
  generate/fill-gaps calls.

**Backend (narrow, additive)**
- `schemas/content.py` — optional `use_research` on the generate/fill-gaps request bodies.
- `models/content.py` — one nullable `ContentItem.use_research` column ⇒ **Alembic migration**
  (an ALTER; `create_all` cannot do it) with a matching `server_default` on the model, per the
  hybrid-schema rule.
- `api/v1/admin.py` + `services/generation_workflow.py` — guard the `_usable_research_pack()` call
  site on the flag. No other generation logic moves.

**Risk**
- The `create_all` vs Alembic race on the new column is the known deploy hazard here — the column
  must be declared with `server_default` on the model, not only in the migration.
- A pack build is long-running and network-bound; the UI must poll `ResearchRun` status and never
  assume synchronous completion.
