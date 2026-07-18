## MODIFIED Requirements

### Requirement: Exercise generation across fixed kinds

The system SHALL plan exercises via `exercise_planner.plan_exercises`, which distributes a fixed target count across the lesson's enabled exercise capabilities and maps each resulting slot round-robin across the lesson's learning objectives for coverage. For each slot it SHALL call `llm_service.generate_exercises` and persist the returned item as an `Exercise` carrying its `slot_key`, `exercise_type`, planned `objective`, `question` (defaulting to "Untitled question" when blank), JSON-encoded `options` (only when a non-empty list), `answer`, `solution`, and a monotonically increasing `order_index`.

Persistence SHALL be an upsert keyed on `(lesson_id, slot_key)`. The system SHALL NOT delete and re-insert a lesson's exercises, because `exercise_attempts` reference them.

Slots whose generation yields no valid item SHALL leave the existing exercise for that slot in place rather than removing it.

#### Scenario: Exercises are persisted per planned slot

- **GIVEN** section generation has completed for a lesson
- **WHEN** exercise generation runs
- **THEN** one exercise is persisted per planned slot, each carrying its `slot_key` and planned `objective`, with sequential `order_index` values

#### Scenario: Regeneration updates in place

- **GIVEN** a lesson with existing exercises and recorded learner attempts
- **WHEN** the lesson is regenerated
- **THEN** each slot's exercise row is updated in place
- **AND** no `DELETE` is issued against `exercises` for that lesson

#### Scenario: A failed slot does not remove existing content

- **GIVEN** slot `mcq:05` has an existing exercise
- **WHEN** regeneration produces no valid item for that slot
- **THEN** the existing exercise for `mcq:05` remains unchanged

### Requirement: Token-frugal fill-gaps regeneration

The system SHALL, on `POST /admin/content/{content_id}/fill-gaps` (via the fill-gaps workflow), generate ONLY the parts that are missing or empty — sections that are absent or blank/whitespace, and exercise slots with no existing item — while leaving existing non-empty content untouched. It SHALL make ZERO LLM calls when the lesson is already complete, SHALL filter out dev/quota fallback placeholder exercises so an outage never injects junk, and SHALL reject the request while `generation_status = generating`. When content is added and the lesson was not already `generated`, the status SHALL be set to `generated`.

Fill-gaps SHALL persist exercises by the same `(lesson_id, slot_key)` upsert used by full generation, and SHALL NOT delete existing exercises.

#### Scenario: Already-complete lesson uses no tokens

- **GIVEN** a lesson with all four sections filled and every planned exercise slot occupied
- **WHEN** fill-gaps runs
- **THEN** no LLM calls are made and the response reports `filled = false` with a "nothing to regenerate" message

#### Scenario: Only missing pieces are generated

- **GIVEN** a lesson missing one section and one exercise slot
- **WHEN** fill-gaps runs
- **THEN** only that section and that slot are generated, existing sections and exercises are kept, fallback placeholder exercises are discarded, and the lesson becomes `generated`

#### Scenario: Fill-gaps never removes learner-referenced exercises

- **GIVEN** a lesson whose exercises have recorded attempts
- **WHEN** fill-gaps runs
- **THEN** no existing exercise row is deleted and all attempts remain intact

### Requirement: Durable workflow and GenerationRun tracking

The system SHALL run per-lesson generation as a DBOS durable workflow (`generate_lesson_workflow`) whose steps are checkpointed to Postgres so an interrupted run resumes from its last completed step, and SHALL track each attempt with a `GenerationRun` row correlated to the DBOS workflow id (the workflow id is set equal to the run id). Exercise metadata extraction, validation, and planning SHALL execute inside checkpointed steps rather than in the workflow body, so a resumed run reuses its original plan. The `GenerationRun.status` SHALL follow `queued → generating → generated | failed`, and `attempt` SHALL increment per lesson. `GenerationRun` SHALL additionally carry a `review_status` column (`pending`/`completed`/`failed`/`skipped`) reflecting the outcome of that lesson's independent review step (see the `lesson-quality-review` capability). `POST /admin/frameworks/{fw_id}/generate-all` SHALL enqueue an independent workflow for every lesson currently `pending` or `failed`, serialized by the generation queue's concurrency limit, and SHALL pass `run_review=False` to each enqueued workflow so bulk generation does not incur review cost by default. If enqueue fails, the lesson and run SHALL be rolled back to `failed` so retries are not blocked.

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

#### Scenario: Resumed workflow does not re-plan exercises

- **GIVEN** a workflow that completed exercise planning and was then interrupted
- **WHEN** DBOS resumes it
- **THEN** the checkpointed plan is replayed and slot keys are unchanged from the original run
