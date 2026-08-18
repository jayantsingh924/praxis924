## Context

Six concrete gaps, each investigated against the real running code (not assumed) before writing
a decision. Cross-references: `docs/project-plan.md` §"Admin lesson page: make the generate →
review → publish/discard workflow explicit" (2026-08-15, the prior pass this one continues),
G7 draft-first rule (unchanged, load-bearing throughout), `harden-forward-content-promotion`
(the other standing precondition to bulk regeneration).

## D1 — Lesson list research/draft indicators: bulk-computed, not per-row

**Investigated:** `LessonRow.tsx` renders only `<GenBadge status={item.generation_status} />` +
`<StatusBadge status={item.status} />` from `ContentSummaryOut`
(`id, framework_id, title, slug, topic, level, summary, status, generation_status, version,
order_index, created_at, updated_at` — no research/draft field). The provenance computation that
DOES exist (`GET /admin/content/{id}/provenance`) is deliberately per-lesson and reads
`lesson.citations` + `get_open_draft(db, content_id)` — calling it once per row in a 100+-lesson
list would be 100+ extra queries per page load (the exact N+1 shape the rest of this codebase
avoids, e.g. CCSS's own bulk diff endpoint).

**Decision:** add exactly two booleans to `ContentSummaryOut`:
- `research_grounded: bool` — `EXISTS(SELECT 1 FROM lesson_citations WHERE lesson_id = content_items.id AND method = 'research')`
- `has_draft: bool` — `EXISTS(SELECT 1 FROM lesson_revisions WHERE content_item_id = content_items.id AND is_draft = true)`

Computed as **one bulk query per list call**, not per row: a repository helper
`_annotate_research_and_draft(db, items)` that takes the already-fetched list of `ContentItem`
ids, runs two `SELECT lesson_id, ...` / `SELECT content_item_id, ...` queries with
`WHERE ... IN (:ids)` (or a single query with two `EXISTS` subqueries per row via a join — either
is fine, cost is the same order), and merges the two boolean sets onto the Pydantic models by id.
Applies to **both** `GET /admin/frameworks/{fw_id}/content` (what `LessonRow` actually reads) and
`GET /admin/content` (the global search list) — same DTO, same helper, called once each.

**Not doing:** a third "research pack exists for this path" indicator — that's framework-level
state already shown via `ResearchPanel`/`useResearch`, not lesson-level, and conflating the two
would recreate exactly the "0 sources" vs "not built yet" confusion the research feature already
fixed once (CLAUDE.md, "A path with no pack is UN-CONFIGURED, not broken").

**UI:** `LessonRow` gets two small badges (research: violet `BrainCircuit` icon + "Research
grounded"; draft: amber `PenLine` icon + "Draft pending") next to the existing `GenBadge`/
`StatusBadge`, matching `GroundingPanel`'s established color language (violet = research, amber =
draft) so an admin who has already learned those colors on the detail page recognizes them
instantly on the list.

## D2 — Lesson detail: Sections collapsed by default

**Investigated:** the 2026-08-15 pass already moved Lesson Health + Workspace above Sections.
What's left per the owner's complaint is that Sections itself still renders every section's full
editable `SectionCard` inline, by default, immediately below those two decision surfaces —
competing for the same fold.

**Decision:** Sections becomes a collapsed-by-default disclosure once `lesson.sections.length >
0`, mirroring the existing "Additional Learning" / "Advanced / Details" pattern already used
lower on the same page (`ChevronDown` toggle, same visual language). Two exceptions, both
existing behavior preserved:
- **Empty state stays visible, uncollapsed** — "No sections yet. Click Generate with AI…" must
  not hide behind a disclosure a first-time author doesn't know to open.
- **`SectionCard`'s own anchor links keep working** — `Workspace`'s Compare view and
  `LessonHealth`'s "Fix with AI" both eventually want a human to read the actual section text;
  the disclosure auto-expands if the URL hash targets a `section-<id>` anchor (mirrors the
  existing pattern of anchors already used by `EXERCISES_ANCHOR`/`CITATIONS_ANCHOR`).

**Not doing:** collapsing Health or Workspace themselves further, or hiding the "Revise all with
AI" control — those stay exactly as the prior pass left them.

## D3 — Cancel generation: cooperative, between-step, NOT `DBOS.cancel_workflow()`

**Investigated directly in the running backend container** (`dbos==2.23.0`,
`/app/.venv/lib/python3.14/site-packages/dbos/_core.py`):

- `DBOS.cancel_workflow(workflow_id)` → `_sys_db.cancel_workflows(...)` → one `UPDATE
  workflow_status SET status = 'CANCELLED' ...` in the DBOS system database. That's the entire
  effect at the DBOS layer.
- The ONLY code path that reacts to that `CANCELLED` status **while a workflow is actively
  executing** is `_run_preemptible_step` (`_core.py:1562`) — a poller that checks
  `get_workflow_status` every 1 second and calls `step_task.cancel()` (an `asyncio.Task`
  cancellation) if it sees `CANCELLED`. This poller only exists for steps registered with
  `preemptible=True`, and `_core.py:1647` **raises `DBOSException` at decoration time** if a
  `preemptible=True` step is not `async def`.
- **Every single step in `generation_workflow.py` is a plain synchronous `def` under
  `@DBOS.step()`** (confirmed: `grep -c "async def" app/services/generation_workflow.py` → 0).
  None can be `preemptible=True` without first becoming `async def` — itself a large, separately
  risky change (every step does synchronous SQLAlchemy `Session` I/O and calls
  `LLMService._chat`, neither of which is async today).
- Reading `invoke_step`'s non-preemptible path (`_core.py:1730-1775`): a plain sync step, once
  started, runs to completion with **no cancellation check at all** — not before it starts, not
  during, not after. The workflow function body itself would have to check.

**Conclusion:** wiring a "Cancel" button straight to `DBOS.cancel_workflow()` would satisfy the
DBOS system tables (the run would eventually report `CANCELLED` there) but would do **nothing**
to the actual in-process Python execution — the button would disappear from the UI while the
workflow kept running every remaining step, including further LLM calls, to completion. This is
precisely the "safe backend semantics, not just button hide/show" risk flagged; it is not
theoretical, it is what the current code does.

**Decision — cooperative cancellation, entirely inside the existing sync architecture:**
1. Two new plain boolean columns on `GenerationRun`: `cancel_requested` (set by the API) and
   `was_cancelled` (set by the workflow when it actually honors the request). Neither touches the
   existing native-Postgres `GenerationRunStatus` enum — see the note below on why.
2. New endpoint `POST /admin/content/{id}/generation/cancel` — sets `cancel_requested = true` on
   the lesson's current `generating` `GenerationRun` row (a plain `UPDATE`, same session pattern
   every other admin mutation here uses). Returns immediately; it does not itself stop anything.
3. Inside `generate_lesson_workflow` (and the fill-gaps/revise workflows, same pattern), a new
   tiny helper `_check_cancelled(run_id) -> bool` (an ordinary function, reads `cancel_requested`
   via a fresh query — **not** a `@DBOS.step()`, so it is never itself checkpointed/retried) is
   called **between** the existing top-level step invocations (after grounding, after sections,
   after exercises — the natural existing seams, no new ones invented). If it returns true, the
   workflow sets `was_cancelled = true` and calls the EXISTING failure-path step (the same one
   used for any other exception), which already sets `generation_status = failed` and writes
   `GenerationRun.status = failed` — reusing the exact mechanism that already exists for "this run
   didn't complete, and it's safely re-runnable," rather than inventing a parallel one.
4. **What this does and does not guarantee, stated explicitly:** a cancel takes effect at the
   NEXT step boundary — an in-flight LLM call for the CURRENT step finishes first (Python's GIL
   and the current architecture make true mid-call interruption impossible without the async
   rewrite this proposal declines to do). For a lesson, each step boundary is at most tens of
   seconds apart (a single section/exercise-slot LLM call), so worst case a cancel "takes a
   little while to land" rather than never landing — a materially different, disclosed
   limitation, not a silent one. The UI's Cancel button reflects this ("Cancelling…" state until
   `generation_status` actually flips, not an instant disappearance).
5. **Partial output on cancel:** unchanged from today's failure path. If sections were already
   persisted (`_persist_sections_step` ran) before cancellation was noticed, they stay — same as
   a mid-run crash today, and same draft-first/upsert-by-`slot_key` rules already govern what
   happens to that partial content (nothing new to build).

**Why booleans, not a new enum value:** `GenerationRun.status` is `Column(Enum(GenerationRunStatus))`
— a **native PostgreSQL enum type**. Adding `"cancelled"` as a new value would need `ALTER TYPE
generationrunstatus ADD VALUE 'cancelled'` via Alembic, which works but is exactly the kind of
enum growth this codebase's own comments say it's moving away from
(`review_status = Column(String(20), ...)  # ... Plain string, not an enum — per the
enums→strings direction in openspec/changes/standardize-db-schema`). Reusing `status = failed`
plus a new plain `was_cancelled` boolean follows that same already-established precedent in the
very same model, costs a strictly simpler migration (two `ADD COLUMN`s, no `ALTER TYPE`), and
keeps "is this run retryable the same way any failure is" trivially true by construction (it IS
the same status).

## D4 — Explicit success state: zero backend change

**Investigated:** `GenerationRunOut.result_summary` exists but is only populated by
`fill_gaps`/`revise` workflows (`generation_workflow.py:1388,1535`); the main `generate` workflow
never sets it, and no UI currently reads it anyway. Building a rich success message does NOT
need it: by the time `generation_status` flips to `generated`, `useLesson`'s existing `load()`
already has `lesson.sections.length`, `lesson.exercises.length`, and — for a published lesson
whose content landed in a draft — `draftRevision.section_count` / `draftRevision.exercise_count`
(both already returned by `GET /admin/content/{id}/revisions`) plus
`provenance.draft_citation_count` / `provenance.citation_total` (already returned by
`GET /admin/content/{id}/provenance`, shipped 2026-08-15). Every number the owner's mock asks for
("4 sections · 10 exercises · 9 sources") is already client-side.

**Decision:** a new transient toast, shown once on the specific poll tick where
`generation_status` is observed transitioning `generating → generated` (tracked via a ref of the
previous status in `useLesson`, not derived from render — so it fires exactly once per
completion, not on every subsequent reload of an already-`generated` lesson). Content:
- Published lesson, draft created: **"Research draft generated successfully"** (if
  `draft_research_citation_count > 0`) or **"Draft generated successfully"** — counts from
  `draftRevision`/`provenance` as above — **"Live lesson unchanged"** — **Review draft** button
  (same target as `DraftReadyBanner`'s).
- Unpublished lesson, content applied directly: **"Lesson generated successfully"** — counts from
  `lesson.sections`/`lesson.exercises`/`provenance.citation_total` — no "live unchanged" line
  (there's no separate draft) — a lighter-weight dismissible toast, not a persistent banner
  (the persistent `DraftReadyBanner` already covers the draft-pending case; this success toast is
  for the *moment* of completion, on both paths, and doesn't duplicate it).
- **Failure path, symmetric treatment:** the existing `failed` banner already shows a reason and
  Retry; this change adds the same distinguishing language for `was_cancelled` — **"Generation
  cancelled"** (not "Generation failed") with a **Try again** button (same action as Retry).

## D5 — Preview-exit bug: fix confirmed root cause, no redesign

**Investigated and confirmed exact root cause** in
`app/(dashboard)/learn/lessons/[lessonId]/page.tsx`:
```tsx
const [previewing, setPreviewing] = useState(false)
...
if (previewRevisionId) {
  try {
    ...
    setPreviewing(true)
    return
  } catch {
    setPreviewing(false)   // only reset here
  }
}
setLesson(l)   // <-- normal (non-preview) path: previewing is NEVER reset here
```
"Exit preview" (`router.push('/learn/lessons/{lessonId}')`, dropping `?preview=`) correctly makes
`previewRevisionId` fall through to `null` on the next render, so the effect re-runs and loads the
REAL live lesson into `lesson` — the content is already correct after exit. The bug is purely
cosmetic-but-confusing: `previewing` (and `previewLabel`) are never reset in that fall-through
path, so the amber "Previewing…" banner and its "Exit preview" button remain rendered over what
is now genuinely live content, reading as "Exit preview didn't work."

**Decision:** minimal, targeted fix — add `setPreviewing(false)` (and reset `previewLabel` to its
default) in the plain `setLesson(l)` path, guarded so it only touches state when
`previewRevisionId` is falsy (never fights the preview-branch's own state during a normal preview
load). No route change, no new state machine — the existing design (URL param drives a derived
preview state) is sound; it just has one un-set branch.

## D6 — Findings survive their own fix: extend the existing dismiss pattern

**Investigated:** `LessonHealth.tsx`'s `findings` is a `useMemo` derived solely from
`reviewRuns[0]` (`latest`). `suggestions` already has a working precedent:
`dismissed: Set<string>` filters `latest.ai_review?.suggestions` client-side, keyed `s-${i}`, and
persists only for the component's lifetime (deliberately ephemeral — dismissing a suggestion
doesn't change stored data, matching the code's own comment "Advisory only — NEVER gates
publish"). `acceptFix` already calls `onAcceptFix` (which persists the section) then
`setJustFixed(true)`, but never touches `findings` or `dismissed`.

**Decision:** give findings the exact same treatment suggestions already have, reusing the
pattern rather than inventing a second one:
- Rename/generalize the existing `dismissed` `Set<string>` to cover both `s-*` (suggestion) and
  the finding's own `key` (`v-*`/`a-*`) — already unique per `MergedFinding.key`.
- On a successful `acceptFix(f)`, add `f.key` to `dismissed` (same call site that already sets
  `justFixed(true)`) — the finding disappears from the drawer immediately, same as a dismissed
  suggestion, with zero new state shape.
- The count badge on the outer banner (`"N findings"`) recomputes from the same `findings.filter
  (f => !dismissed.has(f.key))`, so the outer banner and the drawer never disagree.
- **"Review again" reframed, not removed:** it remains available and still useful — it's the only
  way to get a genuinely fresh score/badge and to confirm a fix actually addressed the underlying
  issue (client-side dismissal is optimistic, not verified) — but it is no longer positioned as a
  requirement blocking the drawer from looking "done." The existing `justFixed` nudge text
  changes from implying an obligation ("run Review again to confirm the fix") to an invitation,
  and — matching the owner's exact ask — is shown **once per fix**, not as a persistent stale
  warning that never clears until a new review actually runs.
- **What is explicitly NOT built:** re-scoring findings client-side, or silently editing
  `overall_score`/the badge — those numbers still only come from a real `LessonReviewRunOut`; only
  the **findings list's visibility** is optimistic, never the score.

## D7 — Generation phase heuristic: client-only

**Investigated:** `_persist_sections_step` (line 725) is called once with all 4 sections already
generated+reviewed; `_persist_exercises_step` (line 906) is called once, later, with all planned
exercise slots. Between those two calls there is no persisted, pollable signal — but the
transition itself (`lesson.sections.length` 0→4, independently observable from
`lesson.exercises.length` staying 0 for some time afterward) already survives the existing 3s
poll in `useLesson`, because the two persist steps are genuinely sequential and separated by
real LLM-call time.

**Decision:** a purely client-computed label, no backend change, derived in `useLesson`/`page.tsx`
from data already polled:
- `generation_status !== "generating"` → not shown (existing generating/failed/error banners
  already cover terminal states, now including the D3/D4 cancelled/success variants).
- `generating && sections.length === 0` → **"Preparing…"**
- `generating && sections.length > 0 && exercises.length === 0` → **"Writing exercises…"**
  (sections are done, exercises aren't yet — the label describes the step actually in flight,
  not "writing sections," once sections exist)
- `generating && sections.length > 0 && exercises.length > 0` → **"Finishing up…"** (exercises
  exist but the run hasn't flipped to `generated` yet — persistence/final bookkeeping)
- Before any of the above, i.e., the very first poll tick(s) with `sections.length === 0` and no
  other signal, the label stays "Preparing…" rather than claiming a phase (research retrieval,
  section review rounds) this heuristic cannot actually observe — an approximate label that is
  honest about its own resolution, not a fabricated fine-grained one.
- **Explicitly deferred:** true per-phase visibility (research retrieval done, review round N of
  2) would need a new `GenerationRun.phase` signal written by the workflow itself — a small,
  independent follow-up if ever wanted, not built here to avoid growing this change's schema
  footprint beyond the two cancellation columns already justified in D3.

## Cross-cutting notes

- **Nothing here changes draft-first (G7) semantics.** Every decision above is additive
  visibility/control around the existing Generate → draft-or-live → Health/Workspace →
  Publish/Discard shape; no decision changes what generation writes, when, or where.
- **Nothing here is a prerequisite for `harden-forward-content-promotion`** or vice versa — they
  are independent, already-composable preconditions to bulk regeneration, per the owner's own
  sequencing across both change proposals.
- **Migration risk:** the one schema change (`cancel_requested`, `was_cancelled` on
  `generation_runs`) is two additive, defaulted, nullable-safe boolean columns on an existing
  table — `create_all` will not create them on a fresh DB race (CLAUDE.md's hybrid-migration
  warning is about NEW tables racing CD; this is an ALTER on a table that already exists in every
  deployed environment, so the existing Alembic-for-ALTERs path is exactly right and there is no
  create_all race to guard against).
