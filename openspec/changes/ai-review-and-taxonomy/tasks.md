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

- [ ] 3.1 Add `GET /admin/content/{content_id}/review-runs` to `api/v1/admin.py`
- [ ] 3.2 Add `PATCH /admin/content/{content_id}/review-runs/{id}` (status update)
- [ ] 3.3 Add `POST /admin/content/{content_id}/review-runs` (manual trigger — compute + persist)
- [ ] 3.4 Add Pydantic schemas for review-run list/detail/status-update responses
- [ ] 3.5 Backend tests: admin-only access enforcement, list/patch/manual-trigger happy paths
- [ ] 3.6 Frontend: `admin/content/[contentId]/_components/LessonQualityPanel.tsx` — latest scores,
      quality badge (Excellent/Good/Acceptable/Needs Review/Major Issues per `overall_score`),
      findings (dimmed when `confidence` is low) and suggestions (dismissible), collapsed history
      of prior runs
- [ ] 3.7 Wire the panel into `_hooks/useLesson.ts` as a third parallel fetch alongside
      `getContentFull`/`listRuns`

## 4. Taxonomy table and lookup-first classification

- [x] 4.1 Add `TaxonomyEntry` model to `backend/app/models/content.py` (`id`, `name`, `aliases`
      JSON, `kind`, `parent_id` self-FK, `source`, `created_at`); import in `main.py`
- [ ] 4.2 Create `backend/app/seed_data/taxonomy.json` with curated entries (Python family:
      FastAPI/Flask/Django/Typer/Click; JS/TS family: React/Vue/Node.js/Express/Angular/Next.js;
      Java family: Spring/Spring Boot; etc.), following the `python_topics.json` seeding convention
- [ ] 4.3 Implement the two-pass seed loader (parents first, then children resolving `parent_id`),
      idempotent on `name`, run at startup
- [ ] 4.4 Implement `llm_service.classify_technology(name, description, existing_names) ->
      {"kind", "parent_name", "confidence", "reason"}`
- [ ] 4.5 Create `backend/app/services/taxonomy_service.py` with `classify(name, description,
      existing_names: list[str]) -> TaxonomyResult` — table lookup first (name + aliases, zero LLM
      calls on hit), LLM fallback on miss, resolving `parent_name` to an existing `TaxonomyEntry.id`
      before returning; module MUST NOT import `Technology`/`Framework`
- [ ] 4.6 Implement the admin-approved write-back path: on acceptance, insert/update the
      `TaxonomyEntry` with `source="ai_approved"` and the resolved `parent_id`
- [ ] 4.7 Backend tests: seed idempotency, lookup hit (name and alias, zero LLM calls asserted),
      LLM-fallback miss with `parent_name` resolution, write-back makes a later lookup free,
      isolation check (no `Technology`/`Framework` import in `taxonomy_service.py`)

## 5. Classify-before-create admin hook and UI

- [ ] 5.1 Add `POST /admin/technologies/classify` to `api/v1/admin.py` — fetches `existing_names`
      via the existing `list_technologies`, calls `taxonomy_service.classify(...)`, creates nothing
- [ ] 5.2 Backend tests: classify creates no Technology row, admin-only access enforcement
- [ ] 5.3 Frontend: update the create-Technology form (`admin/page.tsx`, `handleCreate`) to call
      `/technologies/classify` first and show a confirmation step when a framework/parent
      suggestion is returned
- [ ] 5.4 Frontend: "accept suggestion" redirects into the existing create-Framework flow
      (`POST /technologies/{tech_id}/frameworks`) pre-filled with the name; "dismiss" proceeds with
      the original create-Technology call
- [ ] 5.5 Manual smoke test: create "FastAPI" as a Technology and confirm the nest-as-framework
      suggestion appears and both accept/dismiss paths work end-to-end

## 6. Verification

- [ ] 6.1 Run `cd backend && uv run pytest -q` — all new and existing tests green
- [ ] 6.2 Run `docker compose up -d --build backend frontend` and manually verify: single-lesson
      generation produces a `LessonReviewRun` and the Lesson Quality panel renders it;
      `generate-all` leaves `review_status = skipped` for its lessons
- [ ] 6.3 Confirm CI's migration-drift check passes for the `review_status` column migration
