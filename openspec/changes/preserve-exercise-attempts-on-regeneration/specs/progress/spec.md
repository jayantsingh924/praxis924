## ADDED Requirements

### Requirement: Attempt history survives the deletion or rewrite of its exercise

Learner attempt history SHALL NOT be destroyed by any content-authoring action. `exercise_attempts.exercise_id` SHALL be nullable with `ON DELETE SET NULL`, so that deleting an `Exercise` row orphans the attempt rather than cascading into learner history.

No admin action — regeneration, fill-gaps, exercise deletion, syllabus restructure, or trash purge — SHALL result in the loss of an `exercise_attempts` row.

#### Scenario: Regenerating a lesson preserves attempts

- **GIVEN** a learner has recorded 12 attempts across a published lesson's exercises
- **WHEN** an admin regenerates that lesson
- **THEN** all 12 `exercise_attempts` rows still exist afterwards

#### Scenario: Deleting an exercise orphans rather than destroys

- **GIVEN** an exercise with recorded attempts
- **WHEN** an admin deletes that exercise via `DELETE /admin/content/exercises/{exercise_id}`
- **THEN** the attempt rows remain with `exercise_id` set to null

#### Scenario: Aggregates tolerate orphaned attempts

- **GIVEN** a learner with attempts whose `exercise_id` is null
- **WHEN** the progress summary, accuracy stats, or achievement sync run
- **THEN** those attempts are counted correctly and no query drops them via an inner join

### Requirement: Attempts reference an immutable snapshot of what was answered

Each `exercise_attempts` row SHALL reference an immutable `exercise_revisions` row capturing the question, options, and correct answer as they stood at submission time. Revisions SHALL be deduplicated by content hash so that regenerating a slot without a real content change creates no new revision.

Snapshots are stored once per revision, not once per attempt: attempt volume scales with learners, while content churn does not.

#### Scenario: Attempt records the question actually answered

- **GIVEN** a learner submits an answer to slot `mcq:03`
- **WHEN** the attempt is recorded
- **THEN** the row references the `exercise_revisions` row matching that slot's current content

#### Scenario: History stays readable after a rewrite

- **GIVEN** a learner attempted slot `mcq:03` and the lesson was later regenerated with new wording
- **WHEN** that attempt is read back
- **THEN** the original question and answer are still retrievable from the referenced revision

#### Scenario: Unchanged content creates no new revision

- **GIVEN** a lesson is regenerated and slot `mcq:03` produces byte-identical content
- **WHEN** the exercise is persisted
- **THEN** the existing revision is reused and no new `exercise_revisions` row is created

#### Scenario: Pre-migration attempts are honest about missing snapshots

- **GIVEN** an attempt recorded before this change shipped
- **WHEN** it is read back
- **THEN** it reports that the question is no longer available rather than presenting a reconstructed or fabricated snapshot

## MODIFIED Requirements

### Requirement: Record an exercise attempt per submission

The system SHALL record each exercise submission as its own `exercise_attempts` row via
`POST /api/v1/progress/exercises/{exercise_id}/attempt`, storing the learner, exercise,
optional lesson, the `is_correct` flag, the submitted `answer`, and a reference to the
`exercise_revisions` row capturing the exercise content as submitted against. The exercise
(and the optional `lesson_id`, when provided) SHALL be validated to exist, returning a 404
otherwise. Recording an attempt SHALL also trigger an achievement sync for the learner.

#### Scenario: Answering an exercise stores an attempt

- **GIVEN** a learner answers an exercise in a lesson
- **WHEN** the frontend POSTs `{ is_correct, answer, lesson_id }` to
  `/progress/exercises/{exercise_id}/attempt`
- **THEN** a new `exercise_attempts` row is inserted (one per submission, never updated)
- **AND** the row references the exercise's current revision
- **AND** the endpoint returns `{ "ok": true }`

#### Scenario: Attempt against a missing exercise is rejected

- **GIVEN** an `exercise_id` that does not exist
- **WHEN** an attempt is posted for it
- **THEN** the system responds with a 404 and stores no row

#### Scenario: Recording an attempt triggers an achievement sync

- **GIVEN** a learner whose recorded attempts newly satisfy `sharp_shooter` (accuracy >= 80%
  with at least 5 attempts)
- **WHEN** the qualifying attempt is recorded
- **THEN** `achievement_service.sync_achievements` runs for that learner in the same request,
  unlocking `sharp_shooter` if newly met
