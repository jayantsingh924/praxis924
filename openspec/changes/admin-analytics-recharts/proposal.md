## Why

P0 (`canonical-analytics-events` → `admin-active-learners-drilldown` → `admin-learning-kpi-drilldowns`)
closed the data-correctness and drill-down chain: every KPI on `/admin/analytics` now has a
canonical definition and a real "KPI → list → learner" path. The dashboard's trend charts,
however, are still a hand-rolled SVG (`area-chart.tsx`) — no real axes, no exact-value tooltip
beyond a custom crosshair, no time-range control, and (the owner's original complaint) it "looks
like someone placed a graph image" rather than a real analytics product's chart. This change
(P1.1 of the roadmap) replaces the rendering with Recharts and adds a 7d/30d/90d range control —
**it explicitly does not touch what a chart plots**, only how it's drawn and over what window.

## What Changes

- Add `recharts` as a frontend dependency; retire the hand-rolled `area-chart.tsx` SVG chart.
- Add a new `TrendChart` component (Recharts `AreaChart` under a `ResponsiveContainer`) with real
  axes, dates, an exact-value hover tooltip, responsive sizing, and a meaningful empty state —
  carrying forward the existing, MEASURED house rule this codebase already established (single
  hue per chart, no legend, because this product's own two-hue pairs fail a ΔE contrast check —
  see `area-chart.tsx`'s file header) rather than re-deciding chart styling from scratch.
- Add a 7d / 30d / 90d range selector, backed by a new, narrowly-scoped
  `GET /admin/analytics/trends?days=7|30|90` endpoint returning four daily series: active
  learners, lesson completions, exercise attempts, and signups.
- Two of those four series are genuinely new aggregations (`active_learners_by_day`,
  `completions_by_day`) — both reuse the EXACT SAME canonical definitions/filters already
  established in `analytics_metrics_service.py` (the same three signal tables and filters behind
  `active_learner_ids`; the same `LessonProgress.completed.is_(True)` filter behind
  `total_completions`), just grouped by calendar day instead of by a single window or a single
  day. This is a new aggregation shape, not a new or different definition of either metric.
- The other two (`attempts_by_day`, `signups_by_day`) are **moved**, not rewritten, out of
  `admin_analytics.py`'s `analytics_overview` (where they were inline, ungrouped, fixed at 30
  days) into the same canonical service, parameterized by `days` — `/overview` is updated to call
  the same functions instead of duplicating the query, so there is exactly one place either
  series is computed.
- Swap the four charts on `/admin/analytics` to the new component + range selector. "Logins per
  day" — the one existing chart not on this list — stays computed and returned by `/overview`
  (nothing is deleted), but stops being one of the four headline trend charts: promoting it back
  onto the headline dashboard would undo the exact noise-vs-signal distinction
  `canonical-analytics-events` already drew (a bare login is explicitly NOT learning activity).

## Capabilities

### New Capabilities
- `admin-analytics-recharts`: the `TrendChart` component, the range selector, the new
  `/admin/analytics/trends` endpoint, and the two new day-series aggregations.

### Modified Capabilities
(none — this is purely additive at the spec level; `/overview`'s existing response shape is
unchanged, it only changes where two of its series are computed internally.)

## Impact

- **Backend**: `analytics_metrics_service.py` gains `active_learners_by_day`,
  `completions_by_day`, `attempts_by_day`, `signups_by_day` (+ a shared dense-day-series helper);
  `admin_analytics.py` gains `GET /admin/analytics/trends` and its `analytics_overview` function
  is refactored to call the moved functions instead of its own inline queries (same output).
- **Frontend**: new `recharts` dependency; new `TrendChart` + range-selector components; the four
  chart cards on `/admin/analytics` are rewired to the new endpoint/component; `area-chart.tsx` is
  deleted (its only caller is being replaced).
- **Explicitly out of scope**: any new metric DEFINITION (active learner, completion, accuracy all
  stay exactly as `canonical-analytics-events` defined them); the dashboard layout/section
  redesign (P1.2, a separate change, next); cohorts/retention (P2).
