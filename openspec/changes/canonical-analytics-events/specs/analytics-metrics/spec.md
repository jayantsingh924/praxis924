## ADDED Requirements

### Requirement: Canonical active-learner definition is learning activity, not login
The system SHALL define "active learner" as a learner with at least one learning-activity event
(a completed lesson, an exercise attempt, or a challenge submission) within the requested window.
A login or session alone SHALL NOT count toward this definition — account activity and learning
activity are distinct concepts, and every consumer of "active learner" (the admin analytics
overview, and any future drill-down surface) SHALL read this single definition rather than
computing its own.

#### Scenario: A learner who only logs in does not count as active
- **GIVEN** a learner who logged in within the requested window but has zero lesson completions,
  exercise attempts, and challenge submissions in that window
- **WHEN** the active-learner count is computed
- **THEN** that learner is NOT included in the count

#### Scenario: A learner who only completes lessons (no exercises) counts as active
- **GIVEN** a learner with a lesson completion in the window but zero exercise attempts
- **WHEN** the active-learner count is computed
- **THEN** that learner IS included in the count — this corrects the prior definition, which
  counted only exercise-attempt users and excluded this learner

### Requirement: A new, separately-named append-only analytics event log
The system SHALL append analytics events to a table distinct from Mentor OS's `learner_events`
(`LearnerEvent`) — the two logs SHALL NOT share a table, a writer, or a single-writer guard test,
since they serve different consumers (AI-mentoring decisions vs. platform analytics) with
different retention and read patterns. Only one service module SHALL construct rows of this new
event type, enforced by a guard test that scans the codebase for direct construction outside that
module, mirroring the pattern already used for `learner_events`.

#### Scenario: Nothing outside the analytics-events service constructs an analytics event row
- **GIVEN** the full backend codebase
- **WHEN** a guard test scans every source file for direct construction of the analytics event
  model, excluding the single-writer service module and the model file itself
- **THEN** zero occurrences are found

#### Scenario: Mentor OS's event log is untouched
- **GIVEN** this change ships
- **WHEN** `learner_events`/`LearnerEvent`/`mentor_events.py` are inspected afterward
- **THEN** their schema, writer, and guard test are byte-for-byte unchanged from before this
  change

### Requirement: Analytics events are emitted from existing canonical write points only
The system SHALL emit an analytics event from the single existing method that already owns each
underlying fact (session creation, session end, lesson-completion side effects, exercise-attempt
recording, challenge-attempt recording) — no new, separate call sites SHALL be introduced for
emission alone. Emission SHALL be best-effort: a failure to emit an analytics event SHALL NOT
fail, roll back, or otherwise affect the learner-facing action it is attached to.

#### Scenario: An analytics-event emission failure does not break the underlying action
- **GIVEN** a lesson completion, exercise attempt, or challenge submission is being recorded
- **WHEN** the analytics-event emission for that action raises an exception
- **THEN** the underlying lesson-completion/attempt/submission is still recorded successfully,
  and the exception is logged, not propagated

### Requirement: A canonical metrics service backs the admin analytics overview
The system SHALL expose a metrics service computing active learners, daily/weekly active
learners, lesson completions, and exercise accuracy from existing progress/activity tables (not
from the new analytics event log, which has no historical backfill). `GET
/api/v1/admin/analytics/overview` SHALL read every one of these numbers from this service rather
than computing them inline in the route handler, and the endpoint's response shape SHALL remain
unchanged so existing frontend consumers require no changes.

#### Scenario: The overview endpoint's active-learner count matches the canonical definition
- **GIVEN** a mix of learners with logins-only, exercise-attempts-only, and lesson-completions-only
  activity in the last 7 days
- **WHEN** an admin calls `GET /api/v1/admin/analytics/overview`
- **THEN** the returned `active_learners_7d` count matches exactly what the canonical
  `active_learner_ids` function (learning activity only) would compute for the same window —
  never the old exercise-attempts-only count
