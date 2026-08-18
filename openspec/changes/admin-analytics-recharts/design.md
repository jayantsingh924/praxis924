## Context

The owner's original complaint about `/admin/analytics` was direct: the trend charts are a
hand-rolled SVG that "looks like someone placed a graph image". P0 fixed data correctness and
drill-downs; this change (P1.1) fixes the rendering — a proper chart library, real axes, an
exact-value tooltip, and a time-range control — without touching what gets plotted. The explicit
instruction from the owner going into this: **"Do not rewrite analytics calculations during P1"**
— existing canonical metrics are the source of truth; P1 changes presentation and navigation, not
numbers.

## Goals / Non-Goals

**Goals:**
- Real chart rendering (Recharts) for the four charts the owner asked for: daily active learners,
  lesson completions, exercise attempts, signups. Axes, dates, hover tooltip with exact values,
  responsive sizing, a real empty state.
- A 7d/30d/90d range selector that refetches real data for the new window, not a client-side
  slice of a fixed 30-day payload (so 90d is actually possible).
- Reuse existing canonical filters/definitions for every series; where a series is genuinely new
  (active learners per day, completions per day), it must use the SAME underlying signal
  tables/filters as the existing canonical KPI, aggregated differently — never a second,
  independently-invented definition of "active" or "completed".

**Non-Goals:**
- Redefining any metric. "Active learner" stays the three-signal union from
  `canonical-analytics-events`; "completion" stays `LessonProgress.completed.is_(True)`.
- The dashboard layout/section redesign — that's P1.2, a separate change, deliberately sequenced
  after this one so it can build on a working chart component rather than both changing at once.
- Cohorts, retention, forecasting — P2.
- Removing "logins per day" data — it stays computed and available on `/overview`; it just stops
  being promoted onto the headline dashboard as one of the four trend charts (see Decision 4).

## Decisions

### 1. `recharts`, not a custom D3/Chart.js build
Recharts is a thin, declarative wrapper (`<AreaChart><Area/><XAxis/><YAxis/><Tooltip/></AreaChart>`)
that composes cleanly with React 19 function components and needs no imperative canvas/DOM
management — matching this codebase's existing all-React-components style better than Chart.js
(imperative, canvas-based) or raw D3 (a bigger, lower-level API surface than this dashboard needs).
`npm view recharts peerDependencies` confirms React 19 support before install; if the installed
version's peer range doesn't yet cover 19, `--legacy-peer-deps` for that one install is acceptable
(same category of pin already tolerated elsewhere in this repo for fast-moving deps) — pin the
exact resolved version in `package.json`, don't leave it floating.

### 2. New `TrendChart` component carries forward the existing, MEASURED chart house-rules
`area-chart.tsx`'s header documents a real constraint, not a stylistic preference: running this
product's palette validator against the card surface (`#18221d`) shows mint↔teal at ΔE 8.2 (hard
fail, floor 15) and mint↔sand at ΔE 5.7 under protanopia — so no two of this product's brand hues
can safely carry two series by colour alone. `TrendChart` keeps that rule: **one series, one hue,
named in the card title** — never a multi-series/legend chart. Also keeps: a real empty state
(dashed border + label) instead of a flat zero-line reading as broken, and a hero total in the
card header so the reader doesn't have to sum the plot themselves.
```tsx
<ResponsiveContainer width="100%" height={180}>
  <AreaChart data={series}>
    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
    <XAxis dataKey="date" tickFormatter={fmtDate} stroke="#7d8a83" tick={{ fontSize: 10 }} />
    <YAxis stroke="#7d8a83" tick={{ fontSize: 10 }} allowDecimals={false} width={28} />
    <Tooltip content={<TrendTooltip unit={unit} />} />
    <Area type="monotone" dataKey="count" stroke={hue} fill={hue} fillOpacity={0.15} />
  </AreaChart>
</ResponsiveContainer>
```
A custom `<Tooltip content>` (not the Recharts default) so the tooltip matches this dashboard's
existing dark card styling (`#0a100d` background, `#3a4a40` border) rather than Recharts' default
white box, which would be the one visibly foreign element on the page.

### 3. Range selector backed by a real endpoint, not a client-side slice
`GET /admin/analytics/trends?days=7|30|90` (rejecting any other value with a 422 — a fixed enum,
not an open integer range, because these are the only three windows any UI control offers) returns:
```json
{
  "days": 30,
  "active_learners_by_day": [{"date": "2026-07-18", "count": 3}, ...],
  "completions_by_day": [...],
  "attempts_by_day": [...],
  "signups_by_day": [...]
}
```
Kept separate from `/overview` (which still returns its own headline totals + the unrelated
`logins_by_day`/`top_lessons`/`recent_users` payload) so flipping the range selector re-runs only
the four trend queries, not the whole dashboard's headline computation. `/overview`'s own
`activity_by_day`/`signups_by_day` fields are unchanged in shape and now call the same
(moved, parameterized-by-`TREND_DAYS`) functions internally — one computation, two callers.

### 4. `active_learners_by_day` — same three signals, grouped by day, not re-defined
```python
def active_learners_by_day(db: Session, *, days: int) -> List[dict]:
    start = datetime.now(timezone.utc) - timedelta(days=days)
    completed = db.query(
        LessonProgress.user_id.label("user_id"), func.date(LessonProgress.completed_at).label("day"),
    ).filter(LessonProgress.completed.is_(True), LessonProgress.completed_at >= start)
    attempted = db.query(
        ExerciseAttempt.user_id.label("user_id"), func.date(ExerciseAttempt.created_at).label("day"),
    ).filter(ExerciseAttempt.created_at >= start)
    submitted = db.query(
        ChallengeAttempt.user_id.label("user_id"), func.date(ChallengeAttempt.created_at).label("day"),
    ).filter(ChallengeAttempt.is_submit.is_(True), ChallengeAttempt.created_at >= start)
    union_sub = completed.union(attempted, submitted).subquery()
    rows = (
        db.query(union_sub.c.day, func.count(func.distinct(union_sub.c.user_id)))
        .group_by(union_sub.c.day).all()
    )
    return _dense_day_series(rows, days)
```
This is the literal same three queries `active_learner_ids` already runs (same tables, same
`completed.is_(True)`/`is_submit.is_(True)` filters) — a UNION grouped by day and counted distinct,
instead of a single window counted once. Any future change to "what counts as active" changes both
in one place only if it's made to the shared filters, not duplicated logic to keep in sync by hand
— accepted here as a one-time definition duplication (three `.filter()` calls, not a decision)
rather than threading a callback through both call shapes, since the two aggregation shapes
(window-count vs. day-grouped-count) genuinely can't share one query.

### 5. `completions_by_day`, `attempts_by_day`, `signups_by_day` — parameterized, not rewritten
`completions_by_day` mirrors `total_completions`'s exact filter
(`LessonProgress.completed.is_(True)`), just `GROUP BY func.date(completed_at)`. `attempts_by_day`
and `signups_by_day` are `admin_analytics.py`'s existing `activity_rows`/`signup_rows` queries,
moved verbatim into the metrics service and given a `days` parameter (replacing the hardcoded
module constant `TREND_DAYS`) — not re-derived, not changed in what they count.

### 6. Shared dense-series helper moves into the metrics service
`admin_analytics.py`'s `_daily_counts` (fills missing days with 0 so a chart never has a gap) moves
into `analytics_metrics_service.py` as `_dense_day_series(rows, days)` and is used by all four
`*_by_day` functions internally — they each return a ready-to-plot `List[{"date", "count"}]`, no
shaping left for the endpoint or the frontend to do.

## Risks / Trade-offs

- **[Risk]** `recharts`'s peer-dependency range may lag a few weeks behind a fresh React 19 —
  mitigated by checking `npm view recharts peerDependencies` before install and pinning the exact
  version that resolves cleanly.
- **[Trade-off]** `active_learners_by_day`'s three-table UNION is a heavier query than a single
  `GROUP BY` — accepted, since it's bounded by the `days` window (max 90) and runs once per range
  change, not per page-view of the whole dashboard.
- **[Trade-off]** Introducing a `/trends` endpoint distinct from `/overview` is one more endpoint
  to maintain — accepted because it avoids re-running the (unrelated, heavier) headline
  computation on every range-selector click, and keeps `/overview`'s existing, already-tested
  response shape completely unchanged.

## Migration Plan

1. Add the four `*_by_day` functions + shared dense-series helper to `analytics_metrics_service.py`.
2. Add `GET /admin/analytics/trends`; refactor `analytics_overview` to call the moved
   `attempts_by_day`/`signups_by_day` functions instead of its inline queries (same response shape,
   verified byte-for-byte equivalent for a fixed 30-day window).
3. `npm install recharts` (pinned); add `TrendChart` + range-selector components.
4. Rewire the four dashboard chart cards to the new component/endpoint; delete `area-chart.tsx`
   (last caller removed in this same step).
5. No feature flag needed — additive backend, and the frontend swap is a single page's chart
   section; rollback is a plain revert.
