# Lesson Quality Review Specification

## Purpose

After a lesson has finished generating, Praxis924 independently assesses its quality in two layers: zero-token deterministic validators (`lesson_validators.VALIDATORS`) that check structure, duplication, exercise-answer validity, and reading-time bounds, followed by a single structured AI review (`llm_service.review_lesson`) that scores accuracy, pedagogy, completeness, and beginner-friendliness. This capability is deliberately independent of the per-section self-review loop that runs *during* generation. Every review is persisted as a new `LessonReviewRun` row so quality history accumulates across regenerations, is queryable by score, and is surfaced to admins in a Lesson Quality panel.
## Requirements
### Requirement: Deterministic lesson validators run before any review LLM call
The system SHALL run a pluggable list of zero-token deterministic validators
(`lesson_validators.VALIDATORS`) against a lesson's persisted `LessonSection` and `Exercise` rows
before any AI review call is made. Each validator SHALL be a small callable/object taking the
lesson data and returning a list of findings; adding a new validator SHALL require only appending
to `VALIDATORS`, not editing the entry-point function. At minimum the system SHALL include:
duplicate-content detection across the four sections, exercise-answer validity (every `Exercise`
has an `answer`, and for `mcq` it matches one of `options`), markdown-structure checks (non-empty
sections, expected heading/list structure), and reading-time sanity bounds.

#### Scenario: Duplicate content across sections is flagged
- **GIVEN** a generated lesson whose `practical_explanation` section repeats a paragraph verbatim
  from `main_explanation`
- **WHEN** the deterministic validators run
- **THEN** a finding is produced identifying the duplicate content, with zero LLM calls made

#### Scenario: An MCQ exercise with no matching answer is flagged
- **GIVEN** a generated `mcq` Exercise whose `answer` does not match any entry in `options`
- **WHEN** the deterministic validators run
- **THEN** a finding is produced for that exercise

#### Scenario: A clean lesson produces no validator findings
- **GIVEN** a lesson whose sections are non-duplicated, well-structured, and within reading-time
  bounds, and whose exercises all have valid answers
- **WHEN** the deterministic validators run
- **THEN** no findings are produced and review proceeds to the AI review layer

### Requirement: Independent AI review of a finished lesson
The system SHALL provide `llm_service.review_lesson(*, title, topic, level, lesson_content)`,
a single structured-output LLM call independent of the per-section self-review loop already used
during generation, returning scores for `accuracy`, `pedagogy`, `completeness`, and
`beginner_friendly` (each 0-10), a list of findings (each with `severity`, `area`, `note`, and a
`confidence` between 0 and 1), and a list of suggestions (each with `issue`, `recommendation`,
`priority`). The overall score SHALL be computed from a single named constant
`REVIEW_SCORE_WEIGHTS` (not scattered inline). The provider used SHALL be `REVIEW_LLM_PROVIDER`
if configured, otherwise the normal `_chat()` failover chain.

#### Scenario: A completed lesson is scored across four dimensions
- **GIVEN** a lesson that has finished section and exercise generation
- **WHEN** `review_lesson` is called
- **THEN** it returns scores for accuracy, pedagogy, completeness, and beginner_friendly, and an
  `overall_score` computed via `REVIEW_SCORE_WEIGHTS`

#### Scenario: Findings carry confidence for UI de-emphasis
- **GIVEN** a review response containing at least one finding
- **WHEN** the response is parsed
- **THEN** each finding includes a `confidence` value between 0 and 1

### Requirement: Review runs are persisted as queryable history
The system SHALL persist every review (Layer 1 + Layer 2 combined) as a new `LessonReviewRun` row
via `review_repository.save(...)`, never overwriting a prior run, mirroring how `GenerationRun`
already accumulates history across regenerations. Each row SHALL store `overall_score`,
`accuracy_score`, `pedagogy_score`, `completeness_score`, `beginner_score`, `finding_count`,
`error_count`, `gap_count` as queryable columns (not only inside JSON), plus `prompt_version`,
`review_model`, `review_provider`, `review_duration_ms`, the raw `validator_results` and
`ai_review` JSON, a `status` (`open`/`acknowledged`/`dismissed`), and `created_at`. Computing a
review result (Layer 1 + Layer 2) SHALL remain separate from persisting it: `llm_service` and
`lesson_validators` produce a plain result with no DB access, and only `review_repository`
reads/writes `LessonReviewRun`.

#### Scenario: A regeneration produces a new review run, not an overwrite
- **GIVEN** a lesson with an existing `LessonReviewRun` from a prior generation
- **WHEN** the lesson is regenerated and reviewed again
- **THEN** a new `LessonReviewRun` row is created and the prior row is left unchanged

#### Scenario: Score fields are queryable without JSON-path queries
- **GIVEN** at least one persisted `LessonReviewRun`
- **WHEN** a query filters on `pedagogy_score < 6`
- **THEN** the query succeeds using a plain column filter, not a JSON-path expression

### Requirement: Review trigger is controlled per generation call
The system SHALL thread a `run_review: bool = True` parameter through
`generate_lesson_workflow` and `fill_gaps_workflow`. The bulk `generate-all` admin action SHALL
explicitly pass `run_review=False`. `GenerationRun` SHALL carry a `review_status` column
(`pending`/`completed`/`failed`/`skipped`) reflecting the outcome of this lesson's review step,
readable from the same fetch the admin UI already uses for generation status. A failure in the
review step SHALL be caught and logged, setting `review_status="failed"`, and SHALL NOT cause the
overall generation workflow to fail or leave the lesson unpublishable for that reason alone.

#### Scenario: Bulk generation skips review by default
- **GIVEN** an admin triggers `generate-all` for a framework
- **WHEN** each lesson's generation completes
- **THEN** `review_status` is set to `skipped` and no review LLM call is made for those lessons

#### Scenario: Single-lesson generation runs review by default
- **GIVEN** an admin triggers generation for a single lesson without specifying `run_review`
- **WHEN** generation completes
- **THEN** the review step runs and `review_status` becomes `completed` (or `failed` if the review
  step itself errors)

#### Scenario: A failing review step does not fail generation
- **GIVEN** the review LLM call raises an error
- **WHEN** the review step catches it
- **THEN** `GenerationRun.review_status` is set to `failed`, the error is logged, and the overall
  generation workflow still completes successfully

### Requirement: Admin API for review runs
The system SHALL expose, restricted to admin users via `require_admin`:
`GET /admin/content/{content_id}/review-runs` (list a lesson's review runs, newest first),
`PATCH /admin/content/{content_id}/review-runs/{id}` (update a run's `status`), and
`POST /admin/content/{content_id}/review-runs` (manually trigger a review — same
compute-then-persist call the pipeline hook makes — for a lesson whose generation skipped or
failed review).

#### Scenario: Admin lists review history for a lesson
- **GIVEN** a lesson with 2 prior `LessonReviewRun` rows
- **WHEN** an admin calls `GET /admin/content/{content_id}/review-runs`
- **THEN** both runs are returned, ordered newest first

#### Scenario: Admin manually triggers a review for a skipped lesson
- **GIVEN** a lesson whose `GenerationRun.review_status` is `skipped`
- **WHEN** an admin calls `POST /admin/content/{content_id}/review-runs`
- **THEN** a new `LessonReviewRun` is computed and persisted, and `review_status` becomes
  `completed`

#### Scenario: Non-admin is rejected from review-run endpoints
- **GIVEN** an authenticated user whose `role` is not `admin`
- **WHEN** the user calls any `/admin/content/{content_id}/review-runs` endpoint
- **THEN** `require_admin` raises `AuthorizationError` and the request is denied

### Requirement: Admin Lesson Quality panel

The system SHALL surface the latest `LessonReviewRun` to the admin in the
content-detail view. The *form and placement* of this surface (a Lesson Health
banner that opens an on-demand findings drawer, positioned high in the authoring
flow) are defined by the `lesson-authoring-workspace` capability. Regardless of
form, the admin quality surface SHALL convey: the latest run's per-dimension scores
and `overall_score`; a quality badge derived from `overall_score`
(9-10 Excellent, 8-9 Good, 7-8 Acceptable, 6-7 Needs Review, <6 Major Issues);
each finding, with low-`confidence` findings visually distinguishable (de-emphasized)
from higher-confidence ones; the run's suggestions; and access to the prior runs for
the same lesson. This surface SHALL remain advisory and SHALL NOT gate publishing.

#### Scenario: Quality badge reflects the latest score

- **GIVEN** a lesson's latest `LessonReviewRun` has `overall_score` of 8.4
- **WHEN** the admin opens that lesson's detail page
- **THEN** the admin quality surface shows the "Good" badge

#### Scenario: Low-confidence findings are visually de-emphasized

- **GIVEN** a review run with a finding whose `confidence` is 0.3
- **WHEN** the admin quality surface renders that finding
- **THEN** it is displayed with a de-emphasized (dimmed) style relative to
  higher-confidence findings

#### Scenario: Prior runs remain accessible

- **GIVEN** a lesson with more than one persisted `LessonReviewRun`
- **WHEN** the admin views the current review surface
- **THEN** the prior runs for that lesson are accessible from it

