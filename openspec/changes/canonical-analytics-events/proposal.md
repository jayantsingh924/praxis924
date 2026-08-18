## Why

Admin analytics currently has three independent, disagreeing definitions of "is this learner
active/at risk": `admin_analytics.py`'s "active learner" (distinct exercise-attempt users in the
last 7 days — sessions, lesson completions, and challenge submissions are invisible to it),
`progress_repository.list_users_with_streak_at_risk`'s day-bucketed streak-lapse check (a
different, narrower "active"), and the separate per-learner engagement/risk grade being built in
`learner-report-card-v2`. Every metric on the admin analytics dashboard (`/admin/analytics`) is
also a dead end — a number with no way to see which learners it counts — because there is no
canonical, reusable "who counts and why" layer underneath it: each metric is one inline SQL query
written directly in the route handler, so a future drill-down page would have to reinvent the same
counting logic a fourth time. This is the same class of defect `learner-report-card-v2` fixed for
the per-learner report (one canonical DTO instead of each surface computing its own numbers) — this
proposal does the equivalent for platform-wide analytics.

## What Changes

- Introduce ONE canonical, documented "active learner" definition — learning activity (lesson
  progress, exercise attempt, or challenge submission) in a given window — explicitly distinct from
  "account activity" (login/session), matching the same account-vs-learning split
  `learner-report-card-v2` established for the per-learner report. Existing, narrower cohort logic
  (`list_users_with_streak_at_risk`, the report's engagement grade) is left untouched and
  cross-referenced, not replaced — this proposal does not rename or consolidate those.
- Add a new `analytics_events` table (append-only) and its single-writer emission service, seeded
  going forward at existing write points (login/session end, lesson completion, exercise attempt,
  challenge submission) — this is a **new, separate table**, not a reuse of the existing
  `learner_events`/`LearnerEvent` table, which belongs to Mentor OS's Observe log (ADR 0020),
  has its own single-writer invariant enforced by an AST test (`test_mentor_events.py`), and is
  semantically scoped to AI-mentoring decisions, not raw analytics counting.
  **BREAKING for anyone who assumed "learner_events" meant this new table — it does not; the
  Mentor OS table keeps its name and is untouched.**
- Add a canonical metrics service (`services/analytics_metrics_service.py`) computing active
  learners, DAU/WAU, completions, and exercise accuracy from existing tables (no backfill of
  historical events required — the new event log only needs to cover activity from this point
  forward), reused by `admin_analytics.py` instead of its current inline, one-off SQL.
- Refactor `GET /api/v1/admin/analytics/overview` to read from the canonical metrics service —
  same response shape, corrected "active learners" number (learning activity, not exercise
  attempts alone).

## Capabilities

### New Capabilities
- `analytics-metrics`: the canonical active-learner/DAU-WAU/completions/accuracy definitions, the
  new `analytics_events` table and its emission points, and the refactored
  `GET /admin/analytics/overview` endpoint that reads from this layer instead of ad hoc queries.

### Modified Capabilities
(none — `admin_analytics.py`/the analytics overview endpoint is not covered by any existing
`openspec/specs/*` capability today, so this is purely additive)

## Impact

- **Backend**: new `AnalyticsEvent` model + Alembic migration (has_table-guarded, following the
  `learner_events` migration's template); new `services/analytics_metrics_service.py`; new
  `services/analytics_events_service.py` (single-writer `emit()` + read helpers); small emission
  calls added at 5 existing write points (`auth.py` login, `activity.py` session end,
  lesson-completion write path, `ExerciseAttempt` creation, `ChallengeAttempt` creation);
  `admin_analytics.py`'s `overview` handler rewritten to call the metrics service.
- **Frontend**: none in this proposal — `admin/analytics/page.tsx`'s existing StatTiles/charts
  keep working unchanged against the same response shape (only the "Active learners" number's
  definition changes, no shape change).
- **Explicitly out of scope** (per the agreed P0/P1/P2 staging — separate future proposals):
  drill-down navigation on any KPI, the new "Learner Activity" page, the redesigned "Learner
  Detail" timeline, replacing the hand-rolled `AreaChart` with a charting library, time-range
  selectors, and the 5-section admin dashboard redesign. This proposal is the foundation those
  build on, not those features themselves.
