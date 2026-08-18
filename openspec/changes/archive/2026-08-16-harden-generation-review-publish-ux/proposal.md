## Why

The 2026-08-15 UX pass (banner + reordering + LIVE/DRAFT split on the lesson **detail** page)
fixed the confusion the "Conditional Logic" investigation surfaced, but the owner's own
screenshot walkthrough afterward found **6 further, concrete gaps** in the same
Generate → Review → Publish/Discard workflow — some on pages that pass didn't touch (the lesson
**list**), some in states it didn't cover (mid-generation, the learner preview exit), and one in
a control that doesn't exist yet (Cancel). The owner's own conclusion, verbatim: *"ab
backend/generation problem se zyada UX/workflow problem hai... bulk regeneration shuru karne se
pehle ye fix karna sahi rahega, warna 100+ lessons ke review mein confusion multiply hoga."*
Bulk research-regeneration of existing lessons stays on hold until this ships — same standing
precondition as `harden-forward-content-promotion` before it.

This change is scoped to exactly the 6 issues the owner listed, investigated against the real
code (not assumed):

1. **Lesson list shows no research/draft signal.** `LessonRow.tsx` renders only
   `generation_status` / `status` badges (`GenBadge`, `StatusBadge`); `ContentSummaryOut` (the
   list DTO) carries no research or draft field at all. An admin scanning 100+ lessons cannot
   tell which are research-grounded or which have an unpublished draft without opening each one.
2. **The lesson detail page is still content-heavy above the fold.** The 2026-08-15 pass moved
   Lesson Health + Workspace above Sections, but Sections still renders every section's full
   editable card by default, competing with the decision surfaces for attention.
3. **No Cancel during "Generating…", and the obvious implementation is unsafe.** Investigated
   the actual DBOS runtime (`dbos==2.23.0`, vendored in the backend venv): `DBOS.cancel_workflow()`
   only takes effect *between* steps for **async, `preemptible=True`** steps — every step in
   `generation_workflow.py` is a plain synchronous `@DBOS.step()`. Calling `cancel_workflow()`
   against this workflow today would mark it `CANCELLED` in the DBOS system tables and unblock a
   caller `await`-ing its result, but would **not** interrupt the in-flight synchronous LLM call,
   and nothing in the workflow body currently checks for cancellation before starting its next
   step. A naive "Cancel" button wired straight to `DBOS.cancel_workflow()` would look like it
   worked (button disappears) while the run kept going to completion underneath — exactly the
   "safe backend semantics, not just button hide/show" risk the owner flagged.
4. **No explicit success state after generation finishes.** `GenerationRunOut.result_summary` is
   only populated for `fill_gaps`/`revise` runs, never the main `generate` run — and even where
   it exists, nothing renders it. An admin has to infer completion from the banner/badges
   changing quietly.
5. **"Exit preview" doesn't actually exit.** Root-caused in
   `app/(dashboard)/learn/lessons/[lessonId]/page.tsx`: `previewing` is a separate `useState`
   from `previewRevisionId` (the URL param). The load effect sets `previewing = true` inside the
   `if (previewRevisionId)` branch but **never sets it back to `false`** in the plain (non-preview)
   branch — only in that branch's own `catch`. After "Exit preview" navigates to the param-less
   URL, the effect re-runs, correctly loads the live lesson, but the stale `previewing` state
   never clears, so the amber preview banner stays on screen over live content.
6. **A Health finding survives its own fix.** `LessonHealth.tsx`'s `findings` array is derived
   purely from `latest` (the last `LessonReviewRun`) via `useMemo` — accepting a fix
   (`acceptFix` → `onAcceptFix` → save) never removes or updates the finding that fix targeted;
   only a brand-new `runReview()` call replaces `findings`. Suggestions already have a client-side
   dismiss mechanism (`dismissed` Set); findings have no equivalent, so a just-fixed finding sits
   in the drawer looking unresolved until the admin remembers to re-review.

Also requested, same investigation: **generation phase visibility** ("Generating sections" vs
"Generating exercises" vs a stalled/failed state, not just one static "Generating…" string).
Investigated `generate_lesson_workflow`: `_persist_sections_step` persists all 4 sections in one
batch, then exercise planning/persistence follows as a separate later step — so
`lesson.sections.length` genuinely transitions 0 → 4 *before* `lesson.exercises.length` starts
moving, which the existing 3s poll already observes. **No backend change is needed** for a
3-phase heuristic (`Preparing` → `Writing sections` → `Writing exercises` → `generation_status`
flips to `generated`/`failed`); finer phases (research retrieval, per-section review rounds)
would need a new backend signal and are explicitly deferred, not built here.

## What Changes

- **Lesson list research/draft indicators** — `ContentSummaryOut` gains two bulk-computed
  booleans (`research_grounded`, `has_draft`); `LessonRow` renders them as compact badges next to
  the existing status badges.
- **Lesson detail: Sections collapsed by default** once the lesson has sections and no pending
  draft is forcing a compare — the decision surfaces (Health, Workspace) stay above the fold;
  content moves to an explicit disclosure.
- **Cooperative, safe Cancel generation** — two new plain columns on `GenerationRun`
  (`cancel_requested`, `was_cancelled` — both boolean, not a new value on the existing
  `status` enum; see design.md D3 for why), set by a new admin endpoint and checked by the
  workflow **between its own step calls** (not via `DBOS.cancel_workflow()`, for the reason
  above). A cancelled run keeps `status = failed` (still re-runnable, same as any other failure)
  but `was_cancelled = true` lets the UI say "Generation cancelled" instead of "Generation
  failed" — same distinguish-by-a-plain-field pattern the codebase already uses for
  `review_status` rather than growing the native Postgres enum. Any already-persisted partial
  output is left exactly where the existing draft-first / upsert-by-slot_key rules already put
  it — no new deletion path.
- **Explicit success state** — a one-time "Draft generated / Lesson generated successfully"
  toast with real counts (sections, exercises, sources), computed client-side from data the page
  already loads (no backend change), shown on the `generating → generated` transition.
- **Generation phase heuristic** — client-only, derived from existing poll data, no backend
  change.
- **Fix the preview-exit bug** — reset `previewing`/`previewLabel` in the plain load branch.
- **Fix stale findings after a fix** — extend the existing suggestion-dismiss pattern to
  findings: accepting a fix marks that specific finding resolved in local state immediately;
  "Review again" is reframed as confirming the *whole* lesson, not required before a single
  fixed finding can be dismissed from view.

## Non-goals (explicitly out of scope)

- **No bulk research-regeneration of existing lessons** — stays on hold, per the owner's own
  standing instruction, until this ships.
- **No true mid-step (async/preemptible) cancellation** — would require converting every
  generation step to `async def` with `preemptible=True`, a large, independent refactor of
  `generation_workflow.py`'s execution model. Cooperative between-step cancellation is the
  scoped, safe alternative (see design.md D3).
- **No F2/F4 work** — research provenance-through-pool and production authoring governance are
  untouched, same boundary as the prior two changes.
- **No fine-grained generation sub-phases** (research retrieval, per-section review round
  number) — would need a new backend signal; the 3-phase client heuristic is what ships here.
- **No redesign of the Compare view, Publish/Discard semantics, or draft-first safety itself** —
  those are correct and unchanged; only their surrounding visibility/affordances change.

## Impact

- **Affected specs:** new capability `generation-review-publish-workflow` (this change's own
  delta spec); touches existing `admin-content` (list DTO) and `lesson-authoring-workspace`
  (health/workspace UX) implementations without modifying their existing specs' requirements.
- **Affected code:**
  - Backend: `app/schemas/content.py` (`ContentSummaryOut` +2 fields, `GenerationRunOut` +1 field),
    `app/repositories/content_repository.py` (bulk annotation query),
    `app/models/content.py` (`GenerationRun.cancel_requested` / `.was_cancelled` columns —
    Alembic migration, see design.md D3),
    `app/services/generation_workflow.py` (cooperative cancellation checks),
    `app/api/v1/admin.py` (new cancel endpoint).
  - Frontend: `LessonRow.tsx`, `page.tsx` (lesson detail), `LessonHealth.tsx`,
    `learn/lessons/[lessonId]/page.tsx`, `useLesson.ts`/`useFrameworkLessons.ts`, `admin-service.ts`.
- **DB/schema:** two new plain boolean columns (`generation_runs.cancel_requested`,
  `generation_runs.was_cancelled`, both default false) via Alembic — the only schema change in
  this proposal, and deliberately NOT a new value on the existing native Postgres
  `GenerationRunStatus` enum (see design.md D3). Everything else is additive to existing
  Pydantic schemas or purely client-side.
- **Provider cost:** $0 — no new LLM calls anywhere in this change.
