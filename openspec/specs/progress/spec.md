# Progress Tracking Specification

## Purpose

Learner progress is tracked per user so the platform can show completion, exercise
accuracy, and daily-streak stats and drive timeline checkmarks. It records one
`lesson_progress` row per (learner, lesson) capturing completion and challenge-passed
state, and one `exercise_attempts` row per submission. Aggregated stats are served from
`GET /api/v1/progress/summary` and feed the Dashboard and Progress pages, while the
completed-lessons list feeds the per-framework lesson timeline. Completing a lesson also
seeds a spaced-repetition `review_schedules` entry.
## Requirements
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

### Requirement: Auto-schedule the first review on completion

The system SHALL, when a lesson is marked complete, ensure a `review_schedules` entry
exists for that (user, lesson), setting its `next_review_date` to today (UTC) plus the
first spaced-repetition interval and leaving any pre-existing schedule untouched.

#### Scenario: Completing a lesson seeds a review schedule

- **GIVEN** a learner completes a lesson that has no review schedule yet
- **WHEN** the completion is persisted
- **THEN** a `review_schedules` row is created with `interval_index = 0` and
  `next_review_date` = today (UTC) + the first interval (1 day)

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

### Requirement: Mark a lesson's challenge passed

The system SHALL expose `POST /api/v1/progress/lessons/{lesson_id}/challenge-passed` and
SHALL set `challenge_passed = true` on the (user, lesson) `lesson_progress` row, creating
the row with `completed = false` if none exists. This is also invoked server-side when a
learner's coding-challenge submission passes grading, so challenge-passed is independent
of lesson completion.

#### Scenario: Passing the challenge sets the flag without completing the lesson

- **GIVEN** a learner with no existing progress row for a lesson
- **WHEN** the challenge-passed endpoint is called (directly or after a passing grade)
- **THEN** a `lesson_progress` row is created with `challenge_passed = true` and
  `completed = false`

### Requirement: Progress summary stats

The system SHALL compute a progress summary at `GET /api/v1/progress/summary` containing
lessons completed, total published lessons, completion percent, exercises attempted,
exercises correct, exercise accuracy percent, active days, and day streak. Completion
percent SHALL be `round(100 * completed / total_published)` (0 when no published lessons)
and accuracy percent `round(100 * correct / attempted)` (0 when no attempts). Active days
SHALL be the distinct calendar dates having any completion or attempt, and the streak the
count of consecutive activity days ending today or yesterday (UTC).

#### Scenario: Summary aggregates completion and accuracy

- **GIVEN** a learner with completed lessons and recorded attempts
- **WHEN** they GET `/progress/summary`
- **THEN** `completion_pct` reflects completed lessons over total published lessons
- **AND** `accuracy_pct` reflects correct attempts over total attempts

#### Scenario: Streak counts consecutive active days

- **GIVEN** a learner active today and the two prior days (UTC)
- **WHEN** the summary is computed
- **THEN** `streak_days` is 3 and `active_days` counts every distinct activity date
- **AND** a learner with no activity gets `streak_days = 0` and all stats 0

### Requirement: Completed-lessons list

The system SHALL expose `GET /api/v1/progress/lessons/completed` returning the list of
lesson IDs (as strings) that the learner has marked complete.

#### Scenario: Listing completed lesson IDs

- **GIVEN** a learner has completed several lessons
- **WHEN** they GET `/progress/lessons/completed`
- **THEN** the response is an array of the string lesson IDs whose
  `lesson_progress.completed` is true

### Requirement: Progress drives Dashboard and timeline checkmarks

The system SHALL surface progress to learners: the Dashboard and Progress pages read
`/progress/summary` to render completion, accuracy, active-days and streak stats (and
derive XP/level and achievement badges from those numbers), and the per-framework lesson
timeline reads `/progress/lessons/completed` to mark completed lessons with a checkmark.

#### Scenario: Dashboard renders summary stats

- **GIVEN** a signed-in learner opens the Dashboard or Progress page
- **WHEN** the page loads
- **THEN** it fetches `/progress/summary` and displays lessons-done, completion percent,
  exercise accuracy, and day streak from the returned fields

#### Scenario: Timeline marks completed lessons

- **GIVEN** a learner viewing a framework's lesson timeline
- **WHEN** the timeline loads
- **THEN** it fetches `/progress/lessons/completed` and shows a completion checkmark on
  each lesson whose ID is in that list

### Requirement: Own achievements endpoint
The system SHALL expose `GET /api/v1/progress/achievements` (authenticated) that first
re-syncs the caller's achievements and then returns the full 9-item catalog annotated with
`unlocked` and `unlocked_at` for the calling user.

#### Scenario: Fetching one's own achievement catalog
- **GIVEN** an authenticated learner
- **WHEN** they `GET /api/v1/progress/achievements`
- **THEN** the response contains all catalog achievements, each marked `unlocked: true`
  (with `unlocked_at`) or `unlocked: false`, reflecting the state after a fresh sync

