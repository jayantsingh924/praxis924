## Why

Lesson generation currently self-reviews: `content_generation.py`'s per-section loop asks the
same model that wrote a section to grade it, so systematic blind spots never get caught, and
nothing independently scores a finished lesson end-to-end. Separately, admins can create any
Technology by free-text name with no check against the existing catalog, so "FastAPI" or "Flask"
can end up as top-level Technologies when they should be Frameworks nested under "Python" — today
there are only 2 Technologies in the DB so this hasn't bitten, but nothing prevents it. Both gaps
are the same shape: an independent, advisory check that keeps a human in the loop rather than a
hard gate. This is Sprint 1 of the plan in `PROJECT_STATUS.md` §12 ("make generated content
trustworthy enough for an admin workflow") and has already been through 3 rounds of external
design review — see `docs/plans/ai-content-qa-and-taxonomy-check.md` — so the design is settled;
this change turns it into an implementable OpenSpec change.

## What Changes

- Add zero-token deterministic **lesson validators** (`lesson_validators.py`, a pluggable
  `VALIDATORS` list) that run against a lesson's persisted sections/exercises right after
  generation: duplicate-content detection, exercise-answer validity (reusing the existing
  `is_valid_exercise_item`), markdown-structure checks, reading-time sanity bounds.
- Add an **independent AI review layer**: one structured-output LLM call
  (`llm_service.review_lesson`) scoring a finished lesson on accuracy/pedagogy/completeness/
  beginner-friendliness, plus findings (with confidence) and suggestions — a different call from,
  and run after, the existing per-section self-review loop.
- Add a new `LessonReviewRun` model + `review_repository.py`, persisting every review as history
  (modeled on how `GenerationRun` already accumulates across regenerations): queryable score
  columns, validator results, full AI review JSON, prompt/model/provider metadata, duration.
- Add `GenerationRun.review_status` (`pending`/`completed`/`failed`/`skipped`) and thread a
  `run_review: bool = True` parameter through `generate_lesson_workflow`/`fill_gaps_workflow`;
  `generate-all` (bulk) explicitly passes `run_review=False`, single-lesson generate/regenerate
  keeps the default. Review failures never fail the overall generation workflow.
- Add admin endpoints to list a lesson's review runs, update a finding's status
  (`open`/`acknowledged`/`dismissed`), and manually trigger a review for a lesson that skipped it.
- Add an admin **Lesson Quality panel**: latest scores + quality badge (Excellent/Good/Acceptable/
  Needs Review/Major Issues), findings/suggestions, collapsed history of prior runs.
- Add a **taxonomy reference table** (`TaxonomyEntry`: name/aliases/kind/parent_id/source) seeded
  from a curated JSON file, and an isolated `taxonomy_service.classify(name, description,
  existing_names)` that looks up the table first (zero LLM calls on a hit) and falls back to an
  LLM classification (`llm_service.classify_technology`) only on a miss, self-learning by writing
  admin-approved answers back into the table.
- Add `POST /admin/technologies/classify` — a dry-run endpoint the create-Technology form calls
  before submitting, surfacing a "this looks like a Framework under X" suggestion the admin can
  accept (redirects into the existing create-Framework flow, pre-filled) or dismiss.
  `POST /admin/technologies` itself is unchanged.

## Capabilities

### New Capabilities
- `lesson-quality-review`: deterministic validators + independent AI review of finished lessons,
  persisted as queryable history, surfaced to admins as scores/findings/suggestions with a
  quality badge; never auto-applied.
- `taxonomy-classification`: a maintained Technology/Framework/Library taxonomy lookup table with
  LLM-fallback classification, used to advise (never block) admins creating a new Technology when
  it looks like it should nest as a Framework instead.

### Modified Capabilities
- `content-generation`: `generate_lesson_workflow` and `fill_gaps_workflow` gain a `run_review`
  parameter and, after finishing generation, invoke the new review step (compute via
  `lesson_validators`/`llm_service.review_lesson`, persist via `review_repository`);
  `GenerationRun` gains a `review_status` column; bulk `generate-all` explicitly skips review.
- `admin-content`: adds `GET/PATCH/POST /admin/content/{content_id}/review-runs[/{id}]` and
  `POST /admin/technologies/classify` to the existing admin API surface; existing Technology/
  Framework/ContentItem CRUD is unchanged.

## Impact

- **Backend:** new `services/lesson_validators.py`, `services/taxonomy_service.py`;
  `llm_service.py` gains `review_lesson` and `classify_technology`; `content_generation.py`/
  `generation_workflow.py` gain the review step and `run_review` threading; `models/content.py`
  gains `LessonReviewRun` and `TaxonomyEntry`; new `repositories/review_repository.py`;
  `api/v1/admin.py` gains the review-run and classify routes; `core/config.py` gains
  `REVIEW_LLM_PROVIDER`; new seed file `seed_data/taxonomy.json`.
- **Database:** two new tables (`LessonReviewRun`, `TaxonomyEntry` — both auto-created via
  `create_all`, no Alembic migration needed per the hybrid-schema convention) and one new column
  on the existing `generation_runs` table (`review_status` — an ALTER, needs an Alembic migration
  per CLAUDE.md's hybrid-schema rule).
- **Frontend:** new `admin/content/[contentId]/_components/LessonQualityPanel.tsx`; the
  create-Technology form in `admin/page.tsx` gains a classify-then-confirm step.
- **Cost/latency:** one extra LLM call per single-lesson generation/fill-gaps run (admin-side
  only, never learner-facing); taxonomy classification only calls an LLM on a lookup miss.
