## ADDED Requirements

### Requirement: A batched active-learners list, never one query per learner
The system SHALL expose a function computing, for the set of currently-active learner ids (per
the canonical `active_learner_ids` definition from `canonical-analytics-events` — this function
SHALL NOT re-derive "who is active"), each learner's completion percentage, exercise accuracy
percentage, last learning activity timestamp, and current lesson (if any) — using a FIXED number
of database queries regardless of how many learners are active, never one query per learner in a
loop.

#### Scenario: The query count does not grow with the learner count
- **GIVEN** an active-learner set of any size
- **WHEN** the active-learners list is computed
- **THEN** the number of database queries executed is constant — the same whether 4 learners or
  400 are active

### Requirement: Admin endpoint for the active-learners drill-down
The system SHALL expose `GET /api/v1/admin/analytics/active-learners` (admin-only, paginated),
returning the batched list above. The response SHALL include each learner's id (so the frontend
can link to their existing detail page), name, avatar, completion %, accuracy %, last learning
activity, and current lesson (nullable).

#### Scenario: Admin fetches the active-learners list
- **GIVEN** an admin and a mix of active learners with and without an in-progress lesson
- **WHEN** the admin `GET`s `/api/v1/admin/analytics/active-learners`
- **THEN** every returned learner has non-null completion/accuracy/last-activity fields, and
  `current_lesson` is present only for learners with an actual in-progress, time-tracked lesson

### Requirement: Current lesson is a single, shared signal — not re-derived per caller
The system SHALL compute "current lesson" (the most recently time-tracked, not-yet-completed
lesson) via ONE shared function, used by both the active-learners list and the per-learner
`LearnerReport` (`learner-report-card-v2`). Neither caller SHALL implement its own query for this
signal.

#### Scenario: The list and the learner detail page agree
- **GIVEN** a learner who appears in the active-learners list with a specific current lesson
- **WHEN** that same learner's detail page (`GET /admin/users/{id}/report`) is fetched
- **THEN** its `current_lesson` field names the exact same lesson — because both read the same
  underlying function, not two independent computations that could disagree

### Requirement: A learner with no time-tracked in-progress lesson shows an explicit absence, not a guess
`current_lesson` SHALL be `null` (or absent) when a learner has no `LessonTimeSpent` row for any
not-yet-completed lesson, and the UI SHALL render this as an explicit "—"/"Not started" state —
never a fabricated or guessed lesson.

#### Scenario: An active learner with only completed lessons
- **GIVEN** a learner who is active only because they submitted a challenge, with no in-progress,
  time-tracked lesson
- **WHEN** their row is computed for the active-learners list
- **THEN** `current_lesson` is null, and the rendered table shows an explicit placeholder, not a
  blank cell that could be mistaken for missing data

### Requirement: Existing KPI destinations are reused before new ones are built
The system SHALL link to an existing, sufficiently-featured admin page as a metric's drill-down
destination (e.g. "Total users" → the existing, filterable `/admin/users` list) rather than
building a new, redundant one, whenever such a page already exists.

#### Scenario: Total users links to the existing users page
- **GIVEN** the admin analytics dashboard's "Total users" tile
- **WHEN** an admin clicks it
- **THEN** they land on the existing `/admin/users` page (no new endpoint or page was built for
  this KPI)
