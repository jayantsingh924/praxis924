## MODIFIED Requirements

### Requirement: Mark a lesson complete or incomplete

The system SHALL let a learner toggle lesson completion via
`POST /api/v1/progress/lessons/{lesson_id}/complete`, persisting a single
`lesson_progress` row per (user, lesson) (unique constraint
`uq_lesson_progress_user_lesson`) and stamping `completed_at` with the current UTC time
only when `completed` is true (cleared to null when false). Writing progress against a
nonexistent lesson SHALL return a 404 rather than a database error. The system SHALL also
trigger an achievement sync for the learner on every call to this endpoint, regardless of
whether `completed` is true or false.

#### Scenario: Marking complete creates or updates the row

- **GIVEN** a learner viewing a published lesson
- **WHEN** they POST `{ "completed": true }` to `/progress/lessons/{lesson_id}/complete`
- **THEN** the (user, lesson) `lesson_progress` row is created or updated with
  `completed = true` and `completed_at` set to the current UTC time
- **AND** the response returns the current `LessonProgressOut` state

#### Scenario: Marking incomplete clears the completion time

- **GIVEN** a lesson previously marked complete by the learner
- **WHEN** they POST `{ "completed": false }` to the same endpoint
- **THEN** the row's `completed` becomes false and `completed_at` is set to null

#### Scenario: Marking complete triggers an achievement sync

- **GIVEN** a learner completing a lesson that newly satisfies an achievement threshold
  (e.g. their first completed lesson)
- **WHEN** the completion is persisted with `completed = true`
- **THEN** `achievement_service.sync_achievements` runs for that learner in the same request,
  unlocking any newly-met achievement

#### Scenario: Marking incomplete still runs a sync
- **GIVEN** a learner un-completing a previously completed lesson
- **WHEN** they POST `{ "completed": false }` to `/progress/lessons/{lesson_id}/complete`
- **THEN** `achievement_service.sync_achievements` still runs for that learner (a no-op if no
  new threshold is met), since the endpoint calls it unconditionally rather than only on
  `completed = true`

### Requirement: Record an exercise attempt per submission

The system SHALL record each exercise submission as its own `exercise_attempts` row via
`POST /api/v1/progress/exercises/{exercise_id}/attempt`, storing the learner, exercise,
optional lesson, the `is_correct` flag, and the submitted `answer`. The exercise (and the
optional `lesson_id`, when provided) SHALL be validated to exist, returning a 404
otherwise. Recording an attempt SHALL also trigger an achievement sync for the learner.

#### Scenario: Answering an exercise stores an attempt

- **GIVEN** a learner answers an exercise in a lesson
- **WHEN** the frontend POSTs `{ is_correct, answer, lesson_id }` to
  `/progress/exercises/{exercise_id}/attempt`
- **THEN** a new `exercise_attempts` row is inserted (one per submission, never updated)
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

## ADDED Requirements

### Requirement: Own achievements endpoint
The system SHALL expose `GET /api/v1/progress/achievements` (authenticated) that first
re-syncs the caller's achievements and then returns the full 9-item catalog annotated with
`unlocked` and `unlocked_at` for the calling user.

#### Scenario: Fetching one's own achievement catalog
- **GIVEN** an authenticated learner
- **WHEN** they `GET /api/v1/progress/achievements`
- **THEN** the response contains all catalog achievements, each marked `unlocked: true`
  (with `unlocked_at`) or `unlocked: false`, reflecting the state after a fresh sync
