# Content Generation Specification

## Purpose
Praxis924 turns an admin-authored syllabus into fully written lessons using LLM providers. This capability covers AI syllabus design (an ordered basics→advanced outline that becomes lesson drafts), the durable per-lesson generation pipeline (4 reviewed sections + exercises, tracked as a DBOS workflow and a `GenerationRun`), and the token-frugal fill-gaps regeneration. The spec describes the current, as-built behavior of `services/content_generation.py`, `services/generation_workflow.py`, and the related admin endpoints.
## Requirements
### Requirement: Syllabus generation into ordered lesson drafts
The system SHALL, on `POST /admin/frameworks/{fw_id}/syllabus`, call `create_syllabus` which asks the LLM (`llm_service.generate_syllabus`) for an ordered basics→advanced outline and persist each entry as a `ContentItem` lesson draft under the framework. Each created lesson SHALL be given `order_index` reflecting outline position, `status = draft`, and `generation_status = pending`, with an invalid or missing `level` defaulting to `basic` and a missing `topic` defaulting to the subject. No lesson content is generated at this stage; at most `MAX_SYLLABUS_LESSONS` (30) lessons are created. The LLM prompt SHALL frame the request with a curriculum-designer persona (e.g. "You are a Senior Computer Science Professor...") rather than a bare instruction, and MAY request per-lesson `objectives`/`prerequisites` fields in the outline when the LLM supports it; these additional fields, if returned, are not currently persisted onto `ContentItem` (no schema change) and are used only to enrich the generation prompt context — this is a prompt-quality change, not a new stored field.

#### Scenario: Admin generates a syllabus
- **GIVEN** an existing framework and a non-empty subject
- **WHEN** an admin calls `POST /admin/frameworks/{fw_id}/syllabus`
- **THEN** the LLM returns an ordered outline and each valid entry becomes a lesson draft with `status = draft`, `generation_status = pending`, and a sequential `order_index`

#### Scenario: Missing subject is rejected
- **GIVEN** a request whose subject and framework name are both empty
- **WHEN** the endpoint runs
- **THEN** it raises `ValidationError` ("A subject is required to generate a syllabus") and creates no lessons

#### Scenario: Outline generation uses a persona-framed prompt
- **GIVEN** an admin requests syllabus generation for a subject
- **WHEN** `llm_service.generate_syllabus` builds its system prompt
- **THEN** the prompt establishes a curriculum-designer persona before the JSON-output instructions, and the deterministic no-provider fallback outline is unchanged in shape (a fixed 4-lesson generic outline)

### Requirement: Four-section generation with per-section review loop
The system SHALL generate exactly the four `LessonSection` types in `SECTION_PLAN` — `main_explanation`, `practical_explanation`, `key_principles`, `summary` — and for each section run an AI review/improve loop: score the content via `llm_service.score_section`, and while the score is below `SCORE_THRESHOLD` (7) and fewer than `MAX_IMPROVE_ROUNDS` (2) improvement rounds have been used, call `llm_service.improve_section` and re-score. The final score and the number of rounds used SHALL be persisted on the `LessonSection` (`score`, `rounds`).

#### Scenario: A low-scoring section is improved up to the round cap
- **GIVEN** a section that scores below 7
- **WHEN** the review loop runs
- **THEN** the section is improved and re-scored at most 2 times, and the final `content`, `score`, and `rounds` are stored on the `LessonSection`

#### Scenario: A section that already meets the threshold is not improved
- **GIVEN** a section that scores 7 or higher on first evaluation
- **WHEN** the review loop runs
- **THEN** no improvement round is performed and `rounds` is stored as 0

### Requirement: Exercises are generated against a planned set of slots
The system SHALL plan exercises dynamically rather than from a fixed per-kind quota. `exercise_planner.plan_exercises` SHALL produce **10 slots** (the count passed at both generation call sites), distributed round-robin across the lesson's `exercise_capabilities` and mapped round-robin onto its extracted learning objectives. Capabilities are currently **`mcq` only** — `fill_blank` and `calculation` remain in the enum for exercises created before this rule, and are never planned for new lessons.

Each slot SHALL carry a `slot_key` of the form `<type>.<variant>.<ordinal>` (e.g. `mcq.std.03`), derived from the slot's ordinal within its exercise type. The key SHALL depend only on plan shape, never on LLM output.

For each slot the system SHALL call `llm_service.generate_exercises` and persist the returned item as an `Exercise` with its `exercise_type`, `slot_key`, `objective`, `question` (defaulting to "Untitled question" when blank), JSON-encoded `options` (only when a non-empty list), `answer`, `solution`, and an `order_index`.

Because `slot_key` is derived from plan shape, the slot count and the capability list are a **contract**: changing either re-keys every existing exercise and requires a migration strategy. `test_exercise_identity_contract.py` enforces this.

#### Scenario: Exercises are persisted for each planned slot
- **GIVEN** section generation has completed for a lesson
- **WHEN** exercise generation runs
- **THEN** one exercise is created per planned slot, each carrying its `slot_key` and the objective it was planned against

#### Scenario: Regeneration updates slots in place rather than replacing them
- **GIVEN** a lesson whose exercises were generated previously
- **WHEN** generation runs again
- **THEN** each planned slot is upserted by `(lesson_id, slot_key)`, no `DELETE` is issued against `exercises`, and every surviving slot keeps the same `Exercise.id`

#### Scenario: A slot that generates nothing usable keeps its previous exercise
- **GIVEN** a slot whose generation returns no valid item, or returns a dev/quota placeholder
- **WHEN** persistence runs
- **THEN** the slot's existing exercise is left untouched and the lesson's live exercise count is unchanged

### Requirement: Generation status lifecycle
The system SHALL track a lesson's `generation_status` through `pending → generating → generated | failed`. On `POST /admin/content/{content_id}/generate`, the system SHALL atomically claim the lesson via a conditional UPDATE (setting `generating` only if it is not already `generating`) so exactly one concurrent caller wins, and SHALL reject the request with `ValidationError` if a generation is already in progress. On successful completion the lesson SHALL become `generated` (and its `version` incremented); on failure it SHALL become `failed`.

#### Scenario: Concurrent generate requests are de-duplicated
- **GIVEN** two `POST .../generate` requests arrive for the same lesson
- **WHEN** each attempts the conditional status claim
- **THEN** exactly one claim succeeds and enqueues the workflow, and the other is rejected with "Generation is already in progress for this lesson"

#### Scenario: A lesson with no source is rejected
- **GIVEN** a lesson whose `raw_content` is empty
- **WHEN** `POST .../generate` is called
- **THEN** it raises `ValidationError` ("This lesson has no source content to generate from") and no workflow is enqueued

### Requirement: LLM unavailability leaves the lesson re-runnable with no junk persisted
The system SHALL raise `LLMUnavailableError` when a configured provider returns no usable content mid-generation (`generate_section` or `generate_exercises` returning `None`), and SHALL NOT persist placeholder or partial junk as the finished lesson. In that case the lesson SHALL be marked `failed` (with `generation_error` recorded) so it remains re-runnable, and the matching `GenerationRun` SHALL be marked `failed`.

#### Scenario: Provider outage during section generation
- **GIVEN** the LLM provider returns `None` while generating a section
- **WHEN** the generation workflow runs
- **THEN** `LLMUnavailableError` is raised, the lesson is set to `failed` with a recorded error, and it can be generated again later

### Requirement: Grounded source capped at MAX_SOURCE_CHARS
The system SHALL build the grounding `source` for each lesson from retrieved dataset chunks when the framework has data (top-K via retrieval, K=6), falling back to the lesson's `raw_content` when no chunks are available, and SHALL truncate the assembled source to `MAX_SOURCE_CHARS` (3000) characters before sending it in section/exercise prompts. The workflow SHALL also record the retrieved chunks as `LessonCitation` rows (replaced wholesale per run) and store the retrieved chunk count on the `GenerationRun`.

#### Scenario: Large dataset is truncated before prompting
- **GIVEN** a framework with a dataset whose retrieved chunks exceed 3000 characters
- **WHEN** the grounding step assembles the source
- **THEN** the source passed to the LLM is truncated to 3000 characters and the retrieved chunks are stored as the lesson's citations

#### Scenario: No dataset falls back to raw content
- **GIVEN** a framework with no linked dataset
- **WHEN** the grounding step runs
- **THEN** the source is taken from the lesson's `raw_content`, capped at 3000 characters

### Requirement: Token-frugal fill-gaps regeneration
The system SHALL, on `POST /admin/content/{content_id}/fill-gaps` (via `fill_lesson_gaps`), generate ONLY the parts that are missing or empty — sections that are absent or blank/whitespace, and exercise kinds with zero existing items — while leaving existing non-empty content untouched. It SHALL make ZERO LLM calls when the lesson is already complete, SHALL filter out dev/quota fallback placeholder exercises so an outage never injects junk, and SHALL reject the request while `generation_status = generating`. When content is added and the lesson was not already `generated`, the status SHALL be set to `generated`.

#### Scenario: Already-complete lesson uses no tokens
- **GIVEN** a lesson with all four sections filled and every exercise kind present
- **WHEN** fill-gaps runs
- **THEN** no LLM calls are made and the response reports `filled = false` with a "nothing to regenerate" message

#### Scenario: Only missing pieces are generated
- **GIVEN** a lesson missing one section and one exercise kind
- **WHEN** fill-gaps runs
- **THEN** only that section and that exercise kind are generated, existing sections are kept, fallback placeholder exercises are discarded, and the lesson becomes `generated`

### Requirement: Durable workflow and GenerationRun tracking
The system SHALL run per-lesson generation as a DBOS durable workflow (`generate_lesson_workflow`) whose steps are checkpointed to Postgres so an interrupted run resumes from its last completed step, and SHALL track each attempt with a `GenerationRun` row correlated to the DBOS workflow id (the workflow id is set equal to the run id). The `GenerationRun.status` SHALL follow `queued → generating → generated | failed`, and `attempt` SHALL increment per lesson. `GenerationRun` SHALL additionally carry a `review_status` column (`pending`/`completed`/`failed`/`skipped`) reflecting the outcome of that lesson's independent review step (see the `lesson-quality-review` capability). `POST /admin/frameworks/{fw_id}/generate-all` SHALL enqueue an independent workflow for every lesson currently `pending` or `failed`, serialized by the generation queue's concurrency limit, and SHALL pass `run_review=False` to each enqueued workflow so bulk generation does not incur review cost by default. If enqueue fails, the lesson and run SHALL be rolled back to `failed` so retries are not blocked.

#### Scenario: Bulk generate enqueues all pending/failed lessons
- **GIVEN** a framework with several `pending` and `failed` lessons
- **WHEN** an admin calls `POST /admin/frameworks/{fw_id}/generate-all`
- **THEN** a `GenerationRun` (status `queued`) and a durable workflow are enqueued for each such lesson, and the response reports the count enqueued

#### Scenario: Enqueue failure does not strand the lesson
- **GIVEN** the durable enqueue call raises (e.g. DBOS not launched)
- **WHEN** `enqueue_lesson_generation` handles the error
- **THEN** the lesson is set to `failed` with an error message and the run is marked `failed`, so a later retry is not blocked by a stuck `generating` state

#### Scenario: Bulk generation marks review as skipped
- **GIVEN** an admin calls `POST /admin/frameworks/{fw_id}/generate-all`
- **WHEN** each enqueued lesson's generation completes
- **THEN** that lesson's `GenerationRun.review_status` is `skipped`

### Requirement: Single-lesson generation and fill-gaps invoke the review step by default
`generate_lesson_workflow` and `fill_gaps_workflow` SHALL accept a `run_review: bool = True`
parameter. When `run_review` is true, after generation (and, for fill-gaps, after any regenerated
sections/exercises are persisted) the workflow SHALL invoke the review step defined by the
`lesson-quality-review` capability. A failure raised by the review step SHALL be caught and
logged internally by the workflow and SHALL NOT cause `generate_lesson_workflow` or
`fill_gaps_workflow` to raise or mark the lesson's own generation as failed.

#### Scenario: Single-lesson generation reviews by default
- **GIVEN** an admin triggers generation for one lesson without passing `run_review`
- **WHEN** the workflow completes section and exercise generation
- **THEN** the review step runs against the finished lesson

#### Scenario: Fill-gaps regeneration reviews by default
- **GIVEN** an admin triggers `fill_gaps_workflow` for a lesson missing some sections
- **WHEN** the missing content is generated and persisted
- **THEN** the review step runs against the now-complete lesson

#### Scenario: A review-step exception does not fail the generation workflow
- **GIVEN** the review step raises an unexpected exception
- **WHEN** `generate_lesson_workflow` catches it
- **THEN** the workflow still completes with the lesson's own `GenerationRun.status` set to
  `generated`, and only `review_status` reflects the review failure

