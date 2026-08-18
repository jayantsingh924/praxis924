## Why

Every metric on the admin analytics dashboard is a dead end today — "Active learners: 4" is just
a number with no way to see which four learners it counts, what they're working on, or how they're
doing. `canonical-analytics-events` (P0 tier 1, shipped) fixed the underlying definition (learning
activity, not login) and built a canonical metrics layer, but explicitly deferred drill-down
navigation as a separate change. This is that change: the first KPI → list → learner workflow,
proving the pattern before it's repeated for other metrics or generalized into a full analytics
redesign (P1/P2, later).

## What Changes

- Add a batched, N+1-free "active learners list" function to `analytics_metrics_service.py`
  (reusing tier 1's `active_learner_ids`, never re-deriving "who is active"), returning per-learner
  name/avatar, curriculum completion %, exercise accuracy %, last learning activity, and the
  lesson they're currently working on (technology + title) — mirroring
  `progress_repository.leaderboard_summaries`'s existing "fixed N queries regardless of learner
  count" batching pattern.
- Add `GET /api/v1/admin/analytics/active-learners` (paginated), admin-gated, backed by that
  function.
- Add a new admin frontend page rendering that list as a table, each row linking to the existing
  learner detail page (`/admin/users/{id}`, already comprehensive from `learner-report-card-v2`) —
  completing the `KPI → list → learner → detailed activity` workflow for this one metric.
- Make the "Active learners" StatTile on `/admin/analytics` a link to the new list page. Make the
  "Total users" StatTile a link to the existing, already-full-featured `/admin/users` list page
  (zero new backend work — that page already supports role/active/online filtering).
- Extend the existing per-learner `LearnerReport` (`learner-report-card-v2`) with a `current_lesson`
  field, computed via the SAME shared "current lesson" query the new list endpoint uses (one
  function, two callers — never a third re-derivation of "what are they working on"), and render
  it as a new "Currently Learning" section on the learner detail page.

## Capabilities

### New Capabilities
- `admin-active-learners-drilldown`: the batched active-learners list function, the new endpoint,
  the new frontend list page, and the `current_lesson` extension to the per-learner report — the
  first KPI-to-list-to-detail drill-down workflow.

### Modified Capabilities
(none — `learner-report-card-v2`, the change that introduced `LearnerReport`, has not been
archived yet, so there is no `openspec/specs/learner-report/spec.md` to delta against. The
`current_lesson` addition to `LearnerReport` is specified as part of this change's own
`admin-active-learners-drilldown` capability instead; whoever archives `learner-report-card-v2`
should fold this field in as part of that capability's eventual spec too.)

## Impact

- **Backend**: new `_current_lesson_for_users` batched helper (shared by both callers) +
  `active_learners_list` in `analytics_metrics_service.py`; new schema module
  (`schemas/active_learners.py` or added to `schemas/analytics.py`); new route in
  `admin_analytics.py`; `LearnerReport`/`build_learner_report` extended with `current_lesson`.
- **Frontend**: new `admin/analytics/active-learners/page.tsx`; new service call in
  `admin-analytics-service.ts`; two StatTiles on `admin/analytics/page.tsx` become links; a new
  "Currently Learning" section on `admin/users/[userId]/page.tsx`.
- **Explicitly out of scope** (per the agreed staging — later, separate changes): Recharts /
  real charting, time-range selectors, drill-down on any OTHER metric (completions, accuracy,
  signups), the "at-risk"/"inactive"/"new" cohort filters mentioned in the broader product
  review, and any dashboard-wide restructure. This change proves ONE workflow end-to-end
  (Active Learners), not all of them.
