## 0. Baseline

- [x] 0.1 Ran `npx tsc --noEmit` (clean, 0 errors) and `uv run pytest -q -m "not integration"`.
  **Found and cleared a stale `backend/test.db`** (leftover SQLite file from a prior run —
  `create_all` only creates missing tables, never alters existing ones, so a stale file drifts
  from current models). Runs immediately after clearing it still showed intermittent failures
  (218 failed at one point, later "database is locked") that looked at first like cross-test
  pollution from another concurrent session sharing this checkout — but every individually
  isolated test passed, and **the section 8.1 full-suite run (below), done once with no
  overlapping bash invocations, came back 100% clean.** Corrected conclusion: the instability was
  the stale/contended `test.db` file itself (recreated/relocked by my own overlapping earlier
  invocations), not code-level pollution from other work. Recorded here rather than left standing
  as the wrong diagnosis.
- [x] 0.2 Confirmed no overlap: `canonical-analytics-events` and `learner-report-card-v2` (the
  only other active OpenSpec changes) reference none of `generation_workflow.py`,
  `LessonHealth.tsx`, `LessonRow.tsx`, or the learner lesson viewer.

## 1. D1 — Lesson list research/draft indicators

- [x] 1.1 Added `research_grounded: bool = False` / `has_draft: bool = False` to
  `ContentSummaryOut` (`app/schemas/content.py`).
- [x] 1.2 `content_repository.py` — added `annotate_research_and_draft(db, items)` (public, not
  private — called from `admin.py` too, for the global list): two bulk queries
  (`LessonCitation.lesson_id IN (:ids) AND method='research'`,
  `LessonRevision.lesson_id IN (:ids) AND is_draft=true`), sets both fields on every item
  (defaulting False first so a lesson in neither set is explicit, not missing).
- [x] 1.3 Wired into `list_content` (framework-scoped, called from inside the repository method
  itself) and `list_all_content` (global search, `admin.py` — that endpoint returns hand-built
  dicts, not `ContentSummaryOut`, so it reads the two new attributes directly and adds them as
  dict keys).
- [x] 1.4 `test_lesson_list_research_draft_indicators.py` — 3 tests: per-lesson flag correctness
  (research/draft/plain, including a non-research citation NOT flipping `research_grounded`),
  query-count ceiling via a SQLAlchemy `before_cursor_execute` listener (asserts ≤4, actual is 2),
  and empty-list no-query safety. **3 passed.**
- [x] 1.5 Added `research_grounded?`/`has_draft?` to the `ContentSummary` TS interface.
- [x] 1.6 `LessonRow.tsx` — violet "Research grounded" (`BrainCircuit`) / amber "Draft pending"
  (`PenLine`) badges, matching `GroundingPanel`/`DraftReadyBanner`'s established color language.
- [x] 1.7 `npx tsc --noEmit` clean; 1.4's test file passes.

## 2. D2 — Sections collapsed by default on the lesson detail page

- [x] 2.1 `page.tsx` — Sections header is now a `ChevronDown` toggle (`sectionsOpen` state,
  default `false`) matching "Additional Learning"/"Advanced / Details"'s existing pattern, shown
  only once `lesson.sections.length > 0` (plain, non-toggleable heading otherwise).
- [x] 2.2 Empty state ("No sections yet…") renders unconditionally — it's in the same ternary as
  the section list but on the branch that doesn't depend on `sectionsOpen`.
- [x] 2.3 Auto-expand via a mount-only `useEffect` checking `window.location.hash` against
  `/^#section-/` — matches the existing `sectionAnchor()` helper's output shape.
- [x] 2.4 Manual reasoning (structural, not a live browser check this session): Health/Workspace
  now render before the Sections block unconditionally, so they're above the fold regardless of
  `sectionsOpen`; a `#section-<id>` URL still auto-expands and `SectionCard`'s own anchor id is
  unchanged, so existing Compare/Fix-with-AI "jump to section" links keep working.
- [x] 2.5 `npx tsc --noEmit` clean.

## 3. D3 — Cooperative cancel generation

- [x] 3.1 Migration `b2c4e6a8d1f3` — two `Column(Boolean, nullable=False, server_default=sa.false())`
  columns. **The `alembic revision --autogenerate` invocation was discarded**: the running
  backend container's live dev DB carries another concurrent session's uncommitted schema
  (subscriptions, analytics_events, admin_audit_logs, ai_calls, feature_flags, and ~10 more
  tables not in this session's currently-loaded models), so autogenerate proposed DROPPING all
  of them — exactly the shared-checkout hazard CLAUDE.md warns about. Hand-wrote the migration
  instead, containing only the two intended `ADD COLUMN`s; applied to the live dev DB
  (`alembic upgrade head`, `f1a3b5c7d9e0 → b2c4e6a8d1f3`) and verified via `psql \d generation_runs`
  — no other table touched.
- [x] 3.2 Added both columns to `GenerationRun`, with Python-side `default=False` in addition to
  `server_default`.
- [x] 3.3 Added `was_cancelled: bool = False` to `GenerationRunOut`.
- [x] 3.4 New endpoint `POST /admin/content/{id}/generation/cancel` — finds the lesson's current
  `queued`/`generating` `GenerationRun`, sets `cancel_requested = True`. New coded exception
  `NoActiveGenerationError` (409, `NO_ACTIVE_GENERATION`) when nothing is running — no silent
  no-op success.
- [x] 3.5 `generation_workflow.py`: added `_check_cancelled(run_id)` (plain function, fresh
  query, explicitly NOT a `@DBOS.step()` — the check must read live state on every call,
  including a resumed/replayed workflow) and `GenerationCancelledError`. Called between step
  boundaries in all three workflows: after grounding, after `_persist_sections_step`, after
  `_persist_exercises_step` in `generate_lesson_workflow`; after planning and after persisting in
  `fill_gaps_workflow`; per-section (tighter granularity — it's the longest-running loop) in
  `revise_lesson_workflow`. `_fail_run_step` gained a `was_cancelled` kwarg; each workflow's
  `except` block detects `GenerationCancelledError` and passes it through — reuses the existing
  failure path completely, no parallel mechanism.
- [x] 3.6 `test_generation_cancel_cooperative.py` — 5 tests: cancel-before-grounding (zero
  sections persisted), cancel-after-sections-persist (4 sections survive, matching "partial
  output stays"), an ordinary `LLMUnavailableError` is NOT mislabeled `was_cancelled`, the cancel
  endpoint sets the flag on a real `generating` run, and the endpoint's 409 refusal when nothing
  is running. **5 passed** (plus 21 pre-existing generation tests re-run alongside, unaffected).
  Note: encountered the SAME stale/contended `test.db` SQLite file issue from the 0.1 baseline
  twice more mid-session (overlapping bash invocations) — cleared it each time; not a code defect.
- [x] 3.7 `admin-service.ts` — added `cancelGeneration(contentId)`. `useLesson.ts` — new
  `"cancel"` busy state + `cancelGeneration()` action.
- [x] 3.8 `page.tsx` — Cancel button in the "generating" banner; failed banner branches copy on
  `runs[0]?.was_cancelled`.
- [x] 3.9 `npx tsc --noEmit` clean; `py_compile` clean on all 5 modified backend files; 3.6's test
  file + related generation tests (26 total) pass. Full-suite L2 run deferred to section 8 per
  the section 0 baseline note (pre-existing cross-test pollution makes a mid-implementation full
  run uninformative — the delta comparison happens once, at the end).

## 4. D4 — Explicit success state

- [x] 4.1 `useLesson.ts`: `prevGenerationStatusRef` tracks the previous status; on the observed
  `generating → generated` transition, computes `completionNotice: CompletionNotice | null`
  (`kind: "draft" | "direct"`, `researchGrounded`, `sections`, `exercises`, `citations` — all from
  data already loaded via `lesson`/`draftRevision`/`provenance`, zero new API calls). Cleared
  whenever a NEW `generating` phase starts (folded into the same effect that resets
  `generationPhase`/`cancelRequested`), and via an explicit `dismissCompletionNotice()`.
- [x] 4.2 New component `_components/CompletionToast.tsx` — kept SEPARATE from
  `DraftReadyBanner` per the design note (transient/dismissible vs persistent), with the two
  copy variants from design.md D4 (draft vs direct, research-grounded vs not).
- [x] 4.3 Wired into `page.tsx` right after the error banner; dismiss clears `completionNotice`.
- [x] 4.4 Structural reasoning (no live browser this session): the notice is set ONLY inside the
  `prevStatus === "generating" && status === "generated"` branch, which by construction cannot
  re-fire on a plain reload (the ref starts at `null` on mount, and a reload's first `load()`
  goes straight to whatever `generation_status` already is — there is no synthetic
  "was generating" prior state to transition from).
- [x] 4.5 `npx tsc --noEmit` clean.

## 5. D7 — Generation phase heuristic

- [x] 5.1 Implemented in `useLesson.ts`, NOT page-level as originally sketched: a plain
  `sections.length === 0` check breaks for REGENERATION (an already-generated lesson has
  non-empty sections the INSTANT "generating" starts, which would misread as "still preparing"
  for the whole run). Fixed by capturing a content-signature baseline
  (`contentSignature`: `id:content-length` per item) the moment `generating` begins, and
  comparing the CURRENT signature against that baseline on every poll tick — correctly detects
  "this run's sections landed" even when the section count is unchanged from before.
- [x] 5.2 Generating banner now shows `${generationPhase} This can take 1–2 minutes…` instead of
  the old static string, same styling/spinner.
- [x] 5.3 Verified by reasoning through the real step ordering (not a live timed run this
  session): `_persist_sections_step` batch-writes before exercise planning/generation begins, so
  the signature comparison genuinely changes at two distinct points during a real run, matching
  the 3s poll's granularity. Flagged as approximate/heuristic in the code comments themselves —
  no finer-grained phase (research retrieval, review round N) is claimed.
- [x] 5.4 `npx tsc --noEmit` clean.

## 6. D5 — Fix the preview-exit bug

- [x] 6.1 Added `setPreviewing(false)` + `setPreviewLabel("Previewing a saved version")` in the
  plain (non-preview) load branch, right before `setLesson(l)` — the preview branch's own
  `setPreviewing(true)`/catch path is untouched.
- [x] 6.2 Structural reasoning: "Exit preview" navigates to the same route without `?preview=`,
  which makes `previewRevisionId` fall through to the plain branch on the next effect run — that
  branch now unconditionally resets `previewing`, so the banner cannot outlive a URL that no
  longer requests a preview, on first load or any subsequent reload.
- [x] 6.3 `npx tsc --noEmit` clean.

## 7. D6 — Findings survive their own fix

- [x] 7.1 Renamed the raw `useMemo` output to `allFindings`; `findings` is now
  `allFindings.filter((f) => !dismissed.has(f.key))` — `dismissed: Set<string>` already held
  `s-*` suggestion keys, now also holds `v-*`/`a-*` finding keys, same shape, no new state.
- [x] 7.2 `acceptFix` adds `f.key` to `dismissed` right after `onAcceptFix` succeeds, same call
  site that already sets `justFixed(true)`.
- [x] 7.3 Every remaining `findings.length`/`findings.map` call site (banner button label, count
  span, drawer heading, drawer list) already reads the filtered `findings`, not `allFindings` —
  verified via grep, all 5 sites consistent.
- [x] 7.4 Reworded both `justFixed` nudges: the banner line ("Fix applied. **Review again** any
  time for a verified score.") and the drawer button ("Review again for a verified score") — both
  now frame it as optional confirmation, not a requirement blocking a "done" drawer.
- [x] 7.5 Structural reasoning (no live browser this session): `findings`/`allFindings` are
  derived every render from `dismissed`, so a fixed finding's key entering that Set removes it
  from BOTH the drawer list and the banner count in the same render; other findings' keys are
  untouched, so they remain exactly as before; `overall_score`/`badge` are read straight from
  `latest` (the stored review run) and are never written to by `acceptFix` or `dismissed`.
- [x] 7.6 `npx tsc --noEmit` clean.

## 8. Regression + documentation

- [x] 8.1 Full backend suite, one clean run, no overlapping processes: **1282 passed, 2 skipped,
  4 deselected, 0 failed.** This is strictly better than section 0's confused baseline reading —
  see the corrected note there. The `Duplicate registration of function` DBOS warnings
  (`_start_run_step`/`_finish_run_step`/`_fail_run_step`) are pre-existing (DBOS registers
  workflow functions at import time and some test files import `generation_workflow` more than
  once per session) and not introduced by this change; they are warnings, not failures, and the
  suite is fully green.
- [x] 8.2 `npx tsc --noEmit` across the whole frontend — clean, run repeatedly throughout
  implementation (after every section) and once more here.
- [x] 8.3 `docs/project-plan.md` updated: this change flipped from OPEN to CLOSED with a full
  summary; "Last reconciled" bumped.
- [x] 8.4 Confirmed: no task in sections 1-7 touched `pool_service.py`, `content_sync.py`,
  `content_serialization.py`, `content_hash.py`, `research_workflow.py`, `research_control.py`,
  or any production-authoring-governance code. F2, F4, and bulk regeneration remain exactly as
  scoped — untouched.
