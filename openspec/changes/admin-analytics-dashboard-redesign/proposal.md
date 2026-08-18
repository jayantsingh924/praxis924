## Why

P0 (canonical events → active-learners drill-down → learning KPI drill-downs) and P1.1 (real
Recharts charting + range selector) gave `/admin/analytics` a correct data layer, working
drill-downs, and real charts. What's left is presentation: the page is still a flat stack of
unrelated cards in the order they happened to be built (headline KPIs, a second unrelated KPI
row for content counts, four trend charts, then "most-completed lessons" next to "latest
signups" with no shared theme). It doesn't answer the admin's actual questions in order, and nothing
ties the pieces into a narrative an admin can scan top-to-bottom.

**This change is presentation/UX only.** Per the owner's explicit constraint: it does not change
analytics semantics, event definitions, metric calculations, or any existing drill-down endpoint.
Every number, chart, and link on the redesigned page is already fetched by the existing
`GET /admin/analytics/overview` and `GET /admin/analytics/trends` calls (P1.1), or by the existing
`recentCompletions`/`recentAttempts` list endpoints (P0 tier 3) called with a smaller `limit` for a
preview — no new backend code at all.

## What Changes

Restructure `/admin/analytics` into five named sections, in the order an admin actually reasons
through the platform:

1. **Platform Overview** — the four headline KPIs (users, active learners, completions, accuracy),
   every one already clickable (unchanged from P0/P1.1).
2. **Learner Activity** — the "Daily active learners" trend chart, with the range selector.
3. **Learning Outcomes** — "Lesson completions" and "Exercise attempts" charts, side by side.
4. **User Growth** — the "Signups" chart.
5. **Recent Activity** — four small preview cards (recent completions, recent attempts, latest
   signups, most-completed lessons), each a preview of 5 rows with a "View all" link to the
   existing full page/list.

The existing "Content" KPI row (Technologies, Lessons, Published) is demoted to a smaller,
secondary strip beneath Learning Outcomes — kept (not deleted, nothing currently shown
disappears), but no longer competing for attention with the four questions an admin actually opens
this page to answer.

**Explicitly NOT built:** a "learners needing attention" / at-risk tile some earlier sketches of
this redesign included. No such metric is exposed by the analytics service today — building the
metric AND wiring it into this redesign in one change would violate the "no new metrics" rule this
change was scoped under. The fourth Recent Activity slot uses the existing "most-completed
lessons" data instead of inventing one. An at-risk cohort surface remains a P2 candidate, same as
it was scoped out of P0 tier 3.

## Capabilities

### New Capabilities
- `admin-analytics-dashboard-redesign`: the five-section layout, the Recent Activity preview
  cards (reusing existing list endpoints at a smaller `limit`), and the Content strip demotion.

### Modified Capabilities
(none — no API contract changes; this is a single page's JSX/layout.)

## Impact

- **Backend**: none. Zero new endpoints, zero new queries, zero changed response shapes.
- **Frontend**: `admin/analytics/page.tsx` restructured into five sections; four new small preview
  components (or one shared `PreviewList` used four ways); the "Content" KPI row visually demoted;
  no changes to `TrendChart`, `RangeSelector`, `StatTile`, or any service file beyond calling
  `recentCompletions`/`recentAttempts` with `limit: 5` for previews (both already support `limit`).
- **Explicitly out of scope**: any new metric, definition, endpoint, or calculation; an
  at-risk/inactive-learners tile (no backing metric exists); cohorts/retention (P2).
