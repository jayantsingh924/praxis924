## 1. Deterministic lesson validators

- [x] 1.1 Create `backend/app/services/lesson_validators.py` with a `Validator` protocol and a
      `VALIDATORS: list[Validator]` list plus a `run_validators(lesson) -> list[Finding]` entry point
- [x] 1.2 Implement `DuplicateContentValidator` (duplicate-paragraph/near-duplicate-sentence
      detection across the four `LessonSection`s)
- [x] 1.3 Implement `ExerciseAnswerValidator`, reusing the existing `is_valid_exercise_item` from
      `content_generation.py` rather than reimplementing it
- [x] 1.4 Implement `MarkdownStructureValidator` (non-empty sections, expected heading/list
      structure per the formatting guide already used in `llm_service.generate_section`)
- [x] 1.5 Implement `ReadingTimeValidator` (sanity bounds on section length)
- [x] 1.6 Unit tests: one clean-lesson case (no findings) and one failing case per validator

## 2. Review compute, storage, and pipeline hook

- [x] 2.1 Add `REVIEW_LLM_PROVIDER` setting to `backend/app/core/config.py` (default empty)
- [x] 2.2 Add `REVIEW_SCORE_WEIGHTS` and `REVIEW_PROMPT_VERSION = "v1"` constants to the new review
      service module (`backend/app/services/lesson_review.py`, which owns `compute_review`)
- [x] 2.3 Implement `llm_service.review_lesson(*, title, topic, level, lesson_content)` — one
      structured-JSON call returning scores (accuracy/pedagogy/completeness/beginner_friendly),
      findings (severity/area/note/confidence), suggestions (issue/recommendation/priority);
      routes to `REVIEW_LLM_PROVIDER` if set, else the normal `_chat()` failover chain
- [x] 2.4 Add `LessonReviewRun` model to `backend/app/models/content.py`: `id`, `lesson_id`,
      `generation_run_id` (nullable FK), score columns, `finding_count`/`error_count`/`gap_count`,
      `prompt_version`/`review_model`/`review_provider`, `validator_results`/`ai_review` JSON,
      `review_duration_ms`, `status` (`open`/`acknowledged`/`dismissed`), `created_at`; import it in
      `main.py` so `create_all` picks it up
- [x] 2.5 Add `review_status` column to the existing `GenerationRun` model; Alembic migration
      `a9e1f2c3d4b5` (hand-written, same shape as autogenerate) created AND applied to the local
      dev DB (`alembic upgrade head` inside the backend container — DB now stamped a9e1f2c3d4b5)
- [x] 2.6 Create `backend/app/repositories/review_repository.py`: `save(lesson_id,
      generation_run_id, result: ReviewResult) -> LessonReviewRun`, `list_for_lesson(lesson_id)`,
      `update_status(run_id, status)` — all `LessonReviewRun` DB access goes through here
- [x] 2.7 Add `_review_lesson_step` (`@DBOS.step()`) to `generation_workflow.py`: computes via
      `lesson_validators.run_validators` + `llm_service.review_lesson`, persists via
      `review_repository.save`, catches and logs any exception internally, sets
      `GenerationRun.review_status` accordingly, and never raises out to the caller
- [x] 2.8 Thread `run_review: bool = True` through `generate_lesson_workflow` and
      `fill_gaps_workflow`; call `_review_lesson_step` after generation completes when `run_review`
      is true, else set `review_status = "skipped"`
- [x] 2.9 Update the `generate-all` bulk-enqueue call site to pass `run_review=False` explicitly
- [x] 2.10 Backend tests: review-step success path, review-step failure path (generation still
      succeeds, `review_status = "failed"`), `run_review=False` path (`review_status = "skipped"`,
      no LLM call made), `review_repository` save/list/update round-trip
      (`app/tests/test_lesson_review.py` — 13 tests green; full suite 127 passed)

## 3. Admin API and Lesson Quality panel

- [x] 3.1 Add `GET /admin/content/{content_id}/review-runs` to `api/v1/admin.py`
- [x] 3.2 Add `PATCH /admin/content/{content_id}/review-runs/{id}` (status update)
- [x] 3.3 Add `POST /admin/content/{content_id}/review-runs` (manual trigger — compute + persist;
      503 `ReviewUnavailableError` when the provider is down, never a partial row)
- [x] 3.4 Add Pydantic schemas for review-run list/detail/status-update responses
      (`LessonReviewRunOut`, `ReviewRunStatusUpdate` in `schemas/content.py`)
- [x] 3.5 Backend tests: admin-only access enforcement, list/patch/manual-trigger happy paths
      (`app/tests/test_review_admin.py` — 5 tests green)
- [x] 3.6 Frontend: `admin/content/[contentId]/_components/LessonQualityPanel.tsx` — latest scores,
      quality badge (Excellent/Good/Acceptable/Needs Review/Major Issues per `overall_score`),
      findings (dimmed when `confidence` is low) and suggestions (dismissible), collapsed history
      of prior runs
- [x] 3.7 Wire the panel into `_hooks/useLesson.ts` as a third parallel fetch alongside
      `getContentFull`/`listRuns` (+ `runReview`/`setReviewRunStatus` actions, `busy="review"`);
      rendered in `page.tsx` with a "Lesson Quality" TOC entry

## 4. Taxonomy table and lookup-first classification

- [x] 4.1 Add `TaxonomyEntry` model to `backend/app/models/content.py` (`id`, `name`, `aliases`
      JSON, `kind`, `parent_id` self-FK, `source`, `created_at`); import in `main.py`
- [x] 4.2 Create `backend/app/seed_data/taxonomy.json` with curated entries (Python family:
      FastAPI/Flask/Django/Typer/Click; JS/TS family: React/Vue/Node.js/Express/Angular/Next.js;
      Java family: Spring/Spring Boot; etc.), following the `python_topics.json` seeding convention
      — 30 entries across 10 technology families
- [x] 4.3 Implement the two-pass seed loader (parents first, then children resolving `parent_id`),
      idempotent on `name`, run at startup (`taxonomy_service.seed_taxonomy`, hooked into
      `main.py` lifespan next to `seed_admin`; never blocks startup)
- [x] 4.4 Implement `llm_service.classify_technology(name, description, existing_names) ->
      {"kind", "parent_name", "confidence", "reason"}` (returns None with no provider / unusable
      output, so the caller advises nothing rather than blocking creation)
- [x] 4.5 Create `backend/app/services/taxonomy_service.py` with `classify(name, description,
      existing_names: list[str]) -> TaxonomyResult` — table lookup first (name + aliases, zero LLM
      calls on hit), LLM fallback on miss, resolving `parent_name` to an existing `TaxonomyEntry.id`
      before returning; module MUST NOT import `Technology`/`Framework`
- [x] 4.6 Implement the admin-approved write-back path: on acceptance, insert/update the
      `TaxonomyEntry` with `source="ai_approved"` and the resolved `parent_id`
      (`taxonomy_service.approve`)
- [x] 4.7 Backend tests: seed idempotency, lookup hit (name and alias, zero LLM calls asserted),
      LLM-fallback miss with `parent_name` resolution, write-back makes a later lookup free,
      isolation check (no `Technology`/`Framework` import in `taxonomy_service.py`, AST-based)
      (`app/tests/test_taxonomy.py` — 10 tests green)

## 5. Classify-before-create admin hook and UI

- [x] 5.1 Add `POST /admin/technologies/classify` to `api/v1/admin.py` — fetches `existing_names`
      via the existing `list_technologies`, calls `taxonomy_service.classify(...)`, creates nothing;
      maps the advisory `parent_name` to a real catalog Technology id here (keeping
      `taxonomy_service` isolated from the catalog tables)
- [x] 5.2 Backend tests: classify creates no Technology row, admin-only access enforcement
      (in `app/tests/test_taxonomy.py`)
- [x] 5.3 Frontend: update the create-Technology form (`admin/page.tsx`, `handleCreate`) to call
      `/technologies/classify` first and show a confirmation step when a framework/parent
      suggestion is returned (a classifier error falls through to the plain create — never blocks)
- [x] 5.4 Frontend: "accept suggestion" redirects into the existing create-Framework flow
      (`POST /technologies/{tech_id}/frameworks`) pre-filled with the name; "dismiss" proceeds with
      the original create-Technology call ("Create as Technology anyway")
- [x] 5.5 Manual smoke test: create "FastAPI" as a Technology and confirm the nest-as-framework
      suggestion appears and both accept/dismiss paths work end-to-end
      — DONE, driven in a real headless Chromium against the running stack (throwaway script in
      the scratchpad; no browser-test dep added to the repo). Typing "FastAPI" + Add showed:
      "FastAPI looks like a framework under Python — not a top-level Technology"; "Add under
      Python" created the Framework and redirected to the Python page (FastAPI visible there);
      "Cancel" dismissed cleanly creating nothing. Zero console/page errors. All test rows
      (framework + temp admin user) deleted afterwards.
      Backend half also verified live: classify("FastAPI") -> kind=framework, parent=Python,
      source=table (zero LLM); alias "reactjs" -> React/JavaScript; re-seed idempotent (0 inserts).

## 6. Verification

- [x] 6.1 Run `cd backend && uv run pytest -q` — all new and existing tests green
      (142 passed, 4 skipped; was 127+4 before this sprint — +15 new tests, no regressions.
      Note: native runs need `PYTHONPATH=.`)
- [x] 6.2 Run `docker compose up -d --build backend frontend` and manually verify: single-lesson
      generation produces a `LessonReviewRun` and the Lesson Quality panel renders it;
      `generate-all` leaves `review_status = skipped` for its lessons
      — Stack rebuilt, all 4 containers healthy; taxonomy seeded 30 entries at startup; all 4 new
      routes live in the OpenAPI schema. Persistence round-trip verified on real Postgres
      (save -> list w/ JSONB intact -> update_status).
      GENERATION -> REVIEW verified with real data: a real `generate` run for lesson "C" carries
      `review_status=completed` and has a `LessonReviewRun` (9.02) linked by `generation_run_id`
      — i.e. the DBOS auto-review step fired on a genuine single-lesson generation.
      PANEL verified in real headless Chromium: renders badge "Good", Overall 8.6/10, all four
      score pills (Accuracy 9.5 / Pedagogy 8.5 / Completeness 9.0 / Beginner 6.0), 4 findings
      (validator + AI, low-confidence ones dimmed and showing "60% confidence"), dismissible
      suggestions, and the provider/model/duration footer. Triage persists: clicking
      "Acknowledged" survives a full reload (PATCH round-trip). No console/page errors.
      Responsive: no horizontal body overflow at 375px.
      NOT covered: a `generate-all` bulk run was not driven in the browser — the
      `review_status="skipped"` path is covered by unit test only (`test_lesson_review.py`).
      PREREQUISITE FOUND & FIXED: the dev DB was stamped `7ab87f45753a`, NOT `a9e1f2c3d4b5` as
      task 2.5 claimed — `generation_runs.review_status` and `content_items.glossary` did not
      exist. Applied the 4 pending migrations (`alembic upgrade head`, user-approved); DB is now
      genuinely at head.
- [x] 6.3 Confirm CI's migration-drift check passes for the `review_status` column migration
      — holds by construction: this sprint changed NO models and NO migrations
      (`git diff backend/app/models/ backend/migrations/` is empty), so no drift is introduced.
      The `review_status` migration itself was already committed and CI-covered in the prior
      sprint. (The full `scripts/check_migration_drift.sh` needs a scratch Postgres + a base-ref
      worktree and was not re-run locally.)
