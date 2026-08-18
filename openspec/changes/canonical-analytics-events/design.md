## Context

Admin analytics today is one endpoint (`GET /api/v1/admin/analytics/overview`,
`backend/app/api/v1/admin_analytics.py`, 183 lines) that inlines every metric as its own one-off
SQL query directly in the route handler — no service layer, no rollup, no canonical definition of
anything. This produces THREE independent, disagreeing notions of "is this learner
active/at-risk" in the codebase today:

1. **Admin analytics "active learner"** (`admin_analytics.py:79-83`) — distinct `ExerciseAttempt`
   users in the last 7 days. Ignores sessions, lesson completions, and challenge submissions
   entirely; a learner who reads and completes lessons without ever hitting a graded exercise
   counts as inactive.
2. **Streak-at-risk "active"** (`progress_repository.list_users_with_streak_at_risk`) — a
   day-bucketed union of lesson-completion and exercise-attempt users, used only to find
   yesterday-active-but-not-yet-today-active learners for the push-reminder cron
   (`streak_reminder_workflow.py`). Narrower purpose, different shape, not exposed as a metric.
   **Left untouched by this proposal** — different feature, different threshold, must stay
   independent (same rule `learner-report-card-v2` already established for this exact table).
3. **Per-learner engagement/risk grade** (`learner-report-card-v2`, a sibling in-flight change) —
   a weighted score (completion 40% / accuracy 30% / recency 20% / streak 10%), a different
   concept (per-learner risk classification vs. platform-wide cohort counting).

Every metric is also a dead end: a number with no way to see which learners it counts, because
there is no reusable "who counts and why" function underneath any of them — a future drill-down
page (a separate, later proposal) would otherwise have to reinvent the same counting logic a
fourth time. This proposal builds the ONE canonical layer everything else — the current overview
endpoint, and future drill-down/Learner-Activity/Learner-Detail pages — reads from.

**Naming collision that must not happen:** `learner_events` / `LearnerEvent`
(`backend/app/models/learner_event.py`) already exists — Mentor OS's append-only Observe log (ADR
0020), single-writer via `mentor_events.MentorEvents.emit`, enforced by a regex-based AST-adjacent
guard test (`test_mentor_events.py::test_only_mentor_events_appends_the_log`, which scans every
`.py` file outside `mentor_events.py`/`learner_event.py` for a literal `LearnerEvent(` construction
and fails the build if found). This new proposal's event table gets a **different name**
(`AnalyticsEvent` / `analytics_events`) and its own single-writer guard, mirroring the pattern
exactly rather than touching Mentor OS's table, writer, or guard test.

## Goals / Non-Goals

**Goals:**
- One documented, canonical "active learner" definition: **learning activity** (lesson progress
  write, exercise attempt, or challenge submission) in a window — explicitly NOT satisfied by a
  bare login, matching the account-vs-learning split `learner-report-card-v2` already established
  for the per-learner report.
- A canonical metrics service (`services/analytics_metrics_service.py`) computing active
  learners, DAU/WAU, completions, and accuracy — used by `admin_analytics.py` and by every future
  drill-down surface, so none of them can compute a different answer to the same question.
- A new, append-only `analytics_events` table + single-writer emission service, seeded going
  forward at existing completion/attempt/session write points — the foundation a later
  drill-down/Learner-Activity/timeline proposal reads from, without this proposal building that
  UI itself.
- Zero risk to Mentor OS: `learner_events`/`LearnerEvent`/`mentor_events.py` are untouched.

**Non-Goals:**
- Drill-down navigation on any KPI, the "Learner Activity" page, the redesigned "Learner Detail"
  timeline, replacing the hand-rolled `AreaChart` with Recharts, time-range selectors, or the
  5-section dashboard redesign — all separate, later proposals (per the agreed P0/P1/P2 staging).
- Backfilling historical activity into `analytics_events`. The event log only needs to cover
  activity from the point this ships forward; existing aggregate metrics (this proposal's actual
  deliverable) are computed directly from the existing tables (`LessonProgress`, `ExerciseAttempt`,
  `ChallengeAttempt`, `UserSession`), which already hold the full history — no backfill needed for
  those to be correct on day one.
- Consolidating or renaming the streak-at-risk cohort or the `learner-report-card-v2` engagement
  grade. Both are explicitly out of scope and left exactly as they are.
- A generic, fully-instrumented event-sourcing system with dozens of event types
  (`lesson_opened`, `lesson_progressed`, etc.). This proposal seeds five event types matching
  what CURRENT metrics need (`session_started`, `session_ended`, `lesson_completed`,
  `exercise_attempted`, `challenge_submitted`) — enough for a future timeline/drill-down page to
  build on, without speculative event types nothing consumes yet.

## Decisions

### 1. `analytics_events` is a NEW table, not a repurposed `learner_events`
**Alternative considered:** add new event types (`session_started`, `exercise_attempted`, etc.) to
the existing Mentor OS registry and let admin analytics read `LearnerEvent` rows filtered by type.
**Rejected** — `LearnerEvent`'s single-writer invariant is enforced by a guard test that assumes
exactly one appender (`mentor_events.emit`) for exactly one consumer relationship (Lucy's delivery
layer, gated by the Restraint mechanism). Admin analytics needs a DIFFERENT consumption pattern
(high-volume counting/aggregation across all learners, no delivery/gating semantics, no
`mode: ambient|push` concept) and a different retention posture (Mentor OS events feed AI-mentor
decisions; analytics events feed dashboards/reports). Widening the existing guard test to allow a
second appender defeats the point of having a single-writer invariant at all. A same-shaped but
separately-named table (`AnalyticsEvent`/`analytics_events`) with its OWN guard test costs nothing
extra and keeps both invariants intact.

### 2. Schema — lean, mirroring `LearnerEvent`'s shape
```python
class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"
    id = Column(UUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False, index=True)
    lesson_id = Column(UUID, nullable=True)      # no FK — same reasoning as LearnerEvent:
    exercise_id = Column(UUID, nullable=True)    # outlives content, never blocks a delete
    payload = Column(JSONB, nullable=True)
    occurred_at = Column(DateTime(timezone=True), nullable=False, default=..., index=True)
```
No `technology_id` column — deriving "accuracy by technology" (a P1+ drill-down concern, not this
proposal) can join through `lesson_id` → `ContentItem` → `Framework` → `Domain` → `Technology` at
read time; storing a denormalized `technology_id` on every event row is speculative for a proposal
that builds no technology-scoped view yet. Composite index on `(user_id, occurred_at)` for the
per-learner timeline queries a future Learner Detail page will run; a plain index on `event_type`
for the metrics service's per-type counts.

**Alternative considered:** copy `LearnerEvent`'s `mode` field. **Rejected** — `mode` encodes
Mentor OS's ambient/push delivery-gating concept, which has no meaning for a pure analytics log;
carrying it over would imply a relationship to the Restraint gate that doesn't exist.

### 3. Migration — has_table-guarded, following the `learner_events` migration exactly
New table via a dedicated Alembic revision (not `create_all`, even though CLAUDE.md's hybrid
convention allows `create_all` for brand-new tables) — because this repo's actual precedent for
the sibling table (`c4e6a8b0d2f4_mentor_os_learner_events.py`) used an explicit, has_table-guarded
migration, and matching that precedent means both event-log tables are provisioned the same way
for anyone auditing the schema history later.
```python
def upgrade() -> None:
    bind = op.get_bind(); insp = sa.inspect(bind)
    if not insp.has_table("analytics_events"):
        op.create_table("analytics_events", ...)
        op.create_index("ix_analytics_events_user_occurred", "analytics_events", ["user_id", "occurred_at"])
        op.create_index("ix_analytics_events_type", "analytics_events", ["event_type"])
def downgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if insp.has_table("analytics_events"):
        op.drop_table("analytics_events")
```
Also add `AnalyticsEvent` to `create_all`'s import list in `main.py` per the hybrid convention (so
a fresh dev DB without ever running `alembic upgrade` still gets the table) — guarded identically
to how `learner_event.py`'s model is both `create_all`-visible AND has a real migration.

### 4. Single-writer service + guard test, mirroring `mentor_events.py`/`test_mentor_events.py`
`services/analytics_events_service.py`:
```python
SESSION_STARTED = "session_started"
SESSION_ENDED = "session_ended"
LESSON_COMPLETED = "lesson_completed"
EXERCISE_ATTEMPTED = "exercise_attempted"
CHALLENGE_SUBMITTED = "challenge_submitted"

class AnalyticsEvents:
    def emit(self, db, *, user_id, event_type, lesson_id=None, exercise_id=None,
             payload=None, occurred_at=None) -> AnalyticsEvent: ...
    def count_distinct_users(self, db, *, event_types, since) -> int: ...
    def count_events(self, db, *, event_types, since) -> int: ...

analytics_events = AnalyticsEvents()
```
New guard test `test_analytics_events.py::test_only_analytics_events_appends_the_log` — same
regex-scan shape as Mentor OS's, allow-listing `analytics_events_service.py` +
`analytics_event.py`, failing the build on any `AnalyticsEvent(` construction elsewhere. Two
single-writer logs, two independent guards — no shared invariant to accidentally weaken.

### 5. Emission is added at existing canonical write points, not scattered ad hoc
Each of the five event types is emitted from the ONE place that already canonically owns that
fact, matching this repo's existing "one method, every caller routes through it" pattern (the
lesson-completion side effects method literally says in its own docstring "a third path some day
must do the same" — this proposal is that third path):
- `session_started` — `api/v1/auth.py`'s `login_user`, right after the existing
  `UserSession(...)` construction (line ~143).
- `session_ended` — `api/v1/activity.py`'s `end_session` (`POST /activity/session/end`), after
  `session.ended_at = now`.
- `lesson_completed` — `progress_repository.record_completion_side_effects` (the SAME method that
  already emits the Mentor OS `LESSON_COMPLETED` event and schedules spaced repetition) — both
  flip-paths (`set_lesson_complete` and the modern `sync_legacy_completed` derivation path)
  already route through this one method, so one new line here covers both without touching
  `lesson_state_service.py` at all.
- `exercise_attempted` — `progress_repository.record_attempt` (the one method that constructs
  every `ExerciseAttempt` row).
- `challenge_submitted` — `challenge_repository.record_attempt` (the one method that constructs
  every `ChallengeAttempt` row).
Five call sites, all pre-existing canonical single-owner methods — no new call sites invented,
no risk of missing a duplicate write path.

### 6. Current metrics are computed from EXISTING tables, not from the new event log
The metrics service's `active_learners`/`dau`/`wau`/`completions`/`accuracy` functions query
`LessonProgress`/`ExerciseAttempt`/`ChallengeAttempt`/`UserSession` directly (same tables
`admin_analytics.py` already queries, just consolidated into named, documented, reusable
functions) — NOT `analytics_events`, because the event log has no historical data yet (Non-Goal:
no backfill) and would report a false near-zero "active learners" count for weeks after deploy.
The event log exists so a FUTURE per-learner timeline/drill-down page has a real, chronological,
cross-event-type stream to read (which today requires manually merging `UserSession`,
`LessonProgress`, `ExerciseAttempt` queries and sorting — as `admin_users.py`'s
`_build_activity_data` already does for one learner at a time); it is not required for
platform-wide aggregate correctness, which the existing tables already provide in full.

**Alternative considered:** dual-write metrics from both old tables and the new event log,
reconciling if they disagree. **Rejected** — needless complexity for zero benefit when the old
tables are already complete and correct; the event log's job here is forward-looking foundation,
not a second source of truth for numbers the existing tables already answer correctly.

### 7. Canonical "active learner" definition — the actual fix for point 3
```python
def active_learner_ids(db, *, since: datetime) -> set[UUID]:
    """Learning activity ONLY — lesson progress, exercise attempt, or challenge
    submission. A bare login does NOT make a learner "active"; see
    learner-report-card-v2's account-vs-learning-activity split for the same
    distinction applied per-learner instead of platform-wide."""
    completed = db.query(LessonProgress.user_id).filter(
        LessonProgress.completed.is_(True), LessonProgress.completed_at >= since)
    attempted = db.query(ExerciseAttempt.user_id).filter(ExerciseAttempt.created_at >= since)
    challenged = db.query(ChallengeAttempt.user_id).filter(ChallengeAttempt.created_at >= since)
    return {r[0] for r in completed} | {r[0] for r in attempted} | {r[0] for r in challenged}
```
This REPLACES `admin_analytics.py`'s current exercise-attempts-only definition. The number on
`/admin/analytics` will change (almost certainly upward) the moment this ships — expected and
correct; documented in the migration plan below so it isn't mistaken for a regression.

## Risks / Trade-offs

- **[Risk]** The "Active learners" number on the dashboard will change (likely increase) the
  moment this ships, since it now also counts lesson completions and challenge submissions, not
  just exercise attempts. → **Mitigation:** call this out explicitly in the PR description and in
  `docs/project-plan.md`'s entry for this change, so it reads as an intentional correction, not an
  unexplained metric shift an admin has to investigate.
- **[Risk]** Adding emission calls to five hot write paths (login, every exercise attempt) could
  add latency or a new failure mode to critical flows. → **Mitigation:** wrap every `emit()` call
  in the same best-effort try/except pattern `record_completion_side_effects` already uses for the
  Mentor OS event ("completion is the source of truth; the event is re-derivable") — an analytics
  emit failure must never fail the learner-facing action it's attached to.
- **[Risk]** Two near-identical single-writer event logs (`learner_events`, `analytics_events`) in
  the same codebase could confuse a future contributor into writing to the wrong one, or merging
  them "for simplicity." → **Mitigation:** the module docstrings on both services state explicitly
  why they're separate (mentoring decisions vs. analytics counting) and cross-reference each
  other; this design doc is the canonical explanation to link back to.
- **[Trade-off]** Metrics don't read from the new event log yet, so shipping this proposal alone
  doesn't yet give a future Learner Activity page anything more than the existing per-learner
  `_build_activity_data` merge already provides for one learner — the event log's payoff is
  deferred to whichever later proposal builds the drill-down UI. Accepted: seeding the log now
  (rather than waiting until the UI proposal needs it) means that UI ships with real historical
  data from day one of ITS build, instead of needing its own backfill/warm-up period.

## Migration Plan

1. Add `AnalyticsEvent` model + Alembic migration (additive, has_table-guarded) — safe to ship
   alone, no behavior change.
2. Add `analytics_events_service.py` + its guard test — safe to ship alone (nothing calls `emit`
   yet).
3. Add the five emission calls at the five canonical write points, each wrapped best-effort — the
   event log starts filling from this point forward. Independently verifiable per call site.
4. Add `analytics_metrics_service.py` with the canonical `active_learner_ids`/`dau`/`wau`/
   `completions`/`accuracy` functions, computed from EXISTING tables (not the new event log).
5. Rewrite `admin_analytics.py`'s `overview` handler to call the metrics service instead of its
   inline queries — same response shape, so `admin/analytics/page.tsx` needs no changes. The
   "Active learners" number changes as documented above.
6. No feature flag needed — additive schema change + a route-handler internal refactor with an
   unchanged response contract; rollback is a plain revert of steps 3-5 (steps 1-2 are safe to
   leave in place even if reverted).

## Verified finding: the composite index shipped broken on the first attempt

Live verification against the running dev stack (rebuild → `create_all` on backend startup →
`alembic upgrade head`) caught a real instance of the exact CD race CLAUDE.md warns about: the
backend container's `create_all` created the bare `analytics_events` table on startup BEFORE
`alembic upgrade head` was run by hand, so the migration's `has_table` guard skipped its entire
`op.create_table`/`op.create_index` block — including `ix_analytics_events_user_occurred`, which
was declared ONLY in the migration, not at the SQLAlchemy model level. `psql \d analytics_events`
confirmed the single-column indexes existed (from the model's `index=True` fields, which
`create_all` DOES produce) but the composite one did not.

**Fix, mirroring CLAUDE.md's existing rule for column defaults ("declare DB-level defaults on the
model, not only in the migration") applied to indexes:** the composite index is now ALSO declared
in `AnalyticsEvent.__table_args__` (so `create_all` produces it on a fresh DB going forward), and
the migration checks the index's existence independently of the table's existence (so it can
backfill the index onto a DB where `create_all` already won the race and created the bare table
without it) rather than nesting the index creation only inside the `if not has_table` branch.
Verified by hand on the dev DB (the migration revision was already marked applied, so a code fix
without a new revision doesn't replay automatically in dev — the index was added manually via
`CREATE INDEX IF NOT EXISTS` to match, and the fixed model+migration code is what a fresh
environment or the next real deploy will actually run).
