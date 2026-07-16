## MODIFIED Requirements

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

## ADDED Requirements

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
