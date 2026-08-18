## Why

`admin-active-learners-drilldown` (P0 tier 2, shipped) proved the KPI → list → learner workflow
for one metric. A follow-up audit of the learner detail page found most of what a "complete
learner activity" ask would want is ALREADY built (per-learner activity timeline, recent lesson
completions, exercise attempts via `AttemptCard`, `current_lesson`) — so this change is
deliberately narrow: it closes the three genuinely missing gaps rather than rebuilding anything
that already works.

**Genuinely missing** (confirmed via full audit, not assumption):
1. `current_lesson_for_users` resolves technology + lesson title only — no domain/framework
   ("path") name, even though the query already joins through both to reach Technology.
2. There is no platform-wide "recent completions across all learners" list anywhere — the
   "Completions" KPI on `/admin/analytics` is a bare count with no drill-down, and the only
   existing completions query is per-learner (`recent_completions`) or a grouped
   most-completed-lessons count (`top_lessons`) — neither is an individual-event feed across
   learners.
3. There is no platform-wide "recent exercise attempts across all learners" list either — the
   "Exercise accuracy" KPI is a bare percentage, and the only existing attempts query is
   per-learner (`GET /admin/users/{id}/attempts`).

**Already built and NOT touched by this change** (confirmed via audit, explicitly called out so
nobody re-proposes rebuilding them): the per-learner activity timeline
(`admin/users/[userId]/page.tsx`'s "Activity timeline" section, sourced from
`activity.timeline`), the per-learner "Recent lesson completions" list, the per-learner
"Recent exercise attempts" list (`AttemptCard`), and "New learners" drill-down (the existing
"Latest signups" list on `/admin/analytics` already links each row to `/admin/users/{id}`).
At-risk/inactive cohort drill-downs are out of scope because those metrics are not currently
exposed on the analytics dashboard at all.

## What Changes

- Extend `current_lesson_for_users` (and the `CurrentLesson` schema/type it returns) to also
  resolve the domain and framework ("path") name — additive fields, same one query, same two
  existing callers (the active-learners list, the learner report) automatically gain path
  information with no new query.
- Add a platform-wide "recent completions" list function + `GET
  /admin/analytics/recent-completions` endpoint + a new frontend page, wired from the
  "Completions" StatTile.
- Add a platform-wide "recent exercise attempts" list function + `GET
  /admin/analytics/recent-attempts` endpoint + a new frontend page (reusing `AttemptCard`,
  extended with a learner-name slot), wired from the "Exercise accuracy" StatTile.

## Capabilities

### New Capabilities
- `admin-learning-kpi-drilldowns`: the platform-wide recent-completions and recent-attempts
  list functions/endpoints/pages, and the `current_lesson` path extension.

### Modified Capabilities
(none — `admin-active-learners-drilldown`, the change that introduced `current_lesson_for_users`
and `CurrentLesson`, has not been archived yet, so there is no main spec to delta against; the
path extension is specified under this change's own capability, same pattern
`admin-active-learners-drilldown` itself used for `learner-report-card-v2`.)

## Impact

- **Backend**: `current_lesson_for_users` query extended (2 more SELECTed columns, same join);
  `CurrentLesson` schema gains `domain`/`framework` fields; two new list functions in
  `analytics_metrics_service.py`; two new schema modules/additions; two new routes in
  `admin_analytics.py`.
- **Frontend**: `CurrentLesson` TS type extended; two new pages
  (`admin/analytics/recent-completions`, `admin/analytics/recent-attempts`); `AttemptCard` gains
  an optional learner-name slot; "Completions" and "Exercise accuracy" StatTiles become links.
- **Explicitly out of scope**: rebuilding the per-learner activity timeline/completions/attempts
  sections (already built, already correct); "New learners" drill-down (already adequately
  served by the existing linked "Latest signups" list); at-risk/inactive cohort drill-downs (not
  currently exposed as metrics at all); Recharts, time ranges, dashboard redesign (P1, later).
