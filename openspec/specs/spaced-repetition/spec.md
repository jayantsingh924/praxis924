# Spaced Repetition Specification

## Purpose

Praxis924 layers a spaced-repetition review queue on top of lesson progress so learners
revisit completed lessons on an expanding schedule (1 → 3 → 7 → 14 → 30 days). Each
(learner, lesson) that has been completed owns one `review_schedules` row whose
`interval_index` points into the fixed `SPACED_INTERVALS` ladder; recording a review
advances or resets that pointer and recomputes the next due date. This spec covers only
the review-scheduling behavior — general completion, exercise attempts, and summary stats
are covered by the Progress Tracking specification, which is cross-referenced where the
completion-triggers-first-review link matters.

## Requirements

### Requirement: Seed a review schedule when a lesson is completed

The system SHALL, when a learner marks a lesson complete (`POST /api/v1/progress/lessons/{lesson_id}/complete`
with `completed = true`), ensure a single `review_schedules` row exists for that (user,
lesson) with `interval_index = 0` and `next_review_date` set to the current UTC date plus
`SPACED_INTERVALS[0]` (1 day). If a schedule row already exists it MUST be left untouched
(the seeding is idempotent and does not reset an in-progress schedule). The row is
uniquely constrained by `uq_review_schedule_user_lesson`. (The completion write itself is
specified in Progress Tracking; this requirement covers only the review-schedule side
effect.)

#### Scenario: First completion creates a day-1 schedule

- **GIVEN** a learner who has no `review_schedules` row for a lesson
- **WHEN** they POST `{ "completed": true }` to `/progress/lessons/{lesson_id}/complete`
- **THEN** a `review_schedules` row is created with `interval_index = 0`,
  `next_review_date = today (UTC) + 1 day`, and `last_reviewed_at = null`

#### Scenario: Re-completing does not disturb an existing schedule

- **GIVEN** a learner who already has a `review_schedules` row for the lesson (possibly
  advanced past interval 0)
- **WHEN** they mark the lesson complete again
- **THEN** the existing schedule's `interval_index`, `next_review_date`, and
  `last_reviewed_at` are left unchanged

### Requirement: Return lessons due for review

The system SHALL expose `GET /api/v1/progress/review-queue` returning every
`review_schedules` row for the current user whose `next_review_date` is on or before today
(UTC) — i.e. due or overdue — joined to its `content_items` lesson and filtered to
published lessons only, ordered ascending by `next_review_date`. Each item SHALL include
`lesson_id`, `lesson_title`, `lesson_slug`, `next_review_date`, `interval_index`, and
`last_reviewed_at`.

#### Scenario: Only due or overdue published lessons appear

- **GIVEN** a learner with schedules whose `next_review_date` values are in the past,
  today, and the future
- **WHEN** they GET `/progress/review-queue`
- **THEN** only the rows with `next_review_date <= today` for published lessons are
  returned, ordered by soonest `next_review_date` first
- **AND** schedules whose `next_review_date` is in the future are omitted

### Requirement: Advance the interval when a review is remembered

The system SHALL expose `POST /api/v1/progress/lessons/{lesson_id}/review` accepting
`{ "remembered": true }` (default true). When `remembered` is true it MUST advance
`interval_index` to `min(interval_index + 1, len(SPACED_INTERVALS) - 1)` (capped at 4) and
set `next_review_date` to today (UTC) plus `SPACED_INTERVALS[new_index]` days, following
the ladder `[1, 3, 7, 14, 30]`. It MUST also stamp `last_reviewed_at` with the current UTC
time. If no schedule row exists yet, one SHALL be created starting at `interval_index = 0`
before the advance is applied.

#### Scenario: Remembering advances one rung up the ladder

- **GIVEN** a schedule at `interval_index = 1` (next interval 3 days)
- **WHEN** the learner POSTs `{ "remembered": true }` to the review endpoint
- **THEN** `interval_index` becomes 2 and `next_review_date = today + 7 days`
- **AND** `last_reviewed_at` is set to the current UTC time

#### Scenario: Advancing at the top of the ladder stays capped

- **GIVEN** a schedule already at `interval_index = 4` (the last interval, 30 days)
- **WHEN** the learner POSTs `{ "remembered": true }`
- **THEN** `interval_index` remains 4 and `next_review_date = today + 30 days`

### Requirement: Reset the interval when a review is forgotten

The system SHALL, when `POST /api/v1/progress/lessons/{lesson_id}/review` is called with
`{ "remembered": false }`, reset `interval_index` to 0 and set `next_review_date` to today
(UTC) plus `SPACED_INTERVALS[0]` (1 day), stamping `last_reviewed_at` with the current UTC
time. This returns a forgotten lesson to the start of the spacing ladder.

#### Scenario: Forgetting resets to day-1

- **GIVEN** a schedule at `interval_index = 3` (14-day interval)
- **WHEN** the learner POSTs `{ "remembered": false }` to the review endpoint
- **THEN** `interval_index` becomes 0 and `next_review_date = today + 1 day`
- **AND** `last_reviewed_at` is set to the current UTC time

### Requirement: Scope review schedules per learner

The system SHALL scope all review-schedule reads and writes to the authenticated user's
`user_id`, so the review queue and every review action affect only the requesting
learner's own `review_schedules` rows. The `uq_review_schedule_user_lesson` unique
constraint guarantees at most one schedule per (user, lesson).

#### Scenario: A learner sees only their own due reviews

- **GIVEN** two learners who both completed the same lesson on different dates
- **WHEN** each learner GETs `/progress/review-queue`
- **THEN** each sees only their own schedule rows with their own `next_review_date` and
  `interval_index`, never the other learner's
