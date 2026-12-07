## 1. Backend — canonical per-day aggregations

- [x] 1.1 Add `_dense_day_series(rows, days)` to `analytics_metrics_service.py` (moved from
      `admin_analytics.py`'s `_daily_counts`) — fills missing days with 0.
- [x] 1.2 Add `active_learners_by_day(db, *, days) -> list[dict]` — UNION of the same three signal
      queries behind `active_learner_ids` (lesson completion, exercise attempt, challenge
      submission), grouped by calendar day, `count(distinct user_id)`. Same filters, never a new
      definition.
- [x] 1.3 Add `completions_by_day(db, *, days) -> list[dict]` — same filter as `total_completions`
      (`completed.is_(True)`), grouped by calendar day.
- [x] 1.4 Add `attempts_by_day(db, *, days) -> list[dict]` and `signups_by_day(db, *, days) ->
      list[dict]` — moved verbatim from `admin_analytics.py`'s inline `activity_rows`/
      `signup_rows` queries, parameterized by `days` instead of the fixed `TREND_DAYS` constant.
- [x] 1.5 Refactor `analytics_overview` to call `attempts_by_day(db, days=TREND_DAYS)` /
      `signups_by_day(db, days=TREND_DAYS)` instead of its own inline queries — response shape
      unchanged; `logins_by_day` stays computed inline (untouched, not moved).

## 2. Backend — trends endpoint

- [x] 2.1 Add a `TrendsResponse` schema (`days`, `active_learners_by_day`, `completions_by_day`,
      `attempts_by_day`, `signups_by_day`, each a `list[DayCount]`).
- [x] 2.2 Add `GET /admin/analytics/trends?days=7|30|90` (admin-gated) in `admin_analytics.py`,
      rejecting any other `days` value with a validation error (fixed enum, not an open range).
- [x] 2.3 Tests: each `*_by_day` function's grouping/filter correctness (incl. a learner active
      via exercise attempt only, no login, still counted); dense-fill for days with zero activity;
      the trends endpoint's 3 valid windows + rejection of an invalid one; admin-gating;
      overview/trends agreement on signups for an overlapping day (mirrors the spec scenario).
      All 26 passing. Caught two real bugs in the process (both fixed): `Literal[7, 30, 90]`
      doesn't coerce a raw query string before checking membership (every valid window 422'd —
      replaced with `int` + an explicit membership check); `_dense_day_series`/`_daily_counts`
      keyed their fill dict by whatever `func.date(...)` returns, which is a real `date` object
      on Postgres but a plain string on SQLite — silently zeroing every count under SQLite (fixed
      by normalizing both sides to an ISO date string).

## 3. Frontend — chart component

- [x] 3.1 `npm view recharts peerDependencies` confirmed React 19 support (`^19.0.0` in range);
      installed `recharts@3.10.1` pinned exactly (`--save-exact`), no peer-dep conflicts.
- [x] 3.2 Add `frontend/src/domains/administration/components/analytics/trend-chart.tsx` — Recharts `AreaChart` under
      `ResponsiveContainer`, real `XAxis`/`YAxis`, a custom dark-themed `Tooltip` (matching this
      dashboard's card styling, not Recharts' default), single-hue/no-legend (carrying forward
      `area-chart.tsx`'s measured ΔE contrast finding), a labelled empty state, and a hero total
      in the card header.
- [x] 3.3 Add a small range-selector component (7d / 30d / 90d) — `range-selector.tsx`.
- [x] 3.4 Add `trends(params: { days })` to `admin-analytics-service.ts` + `TrendsResponse`/
      `DayCount`-derived types.

## 4. Frontend — wire the dashboard

- [x] 4.1 Replace the three existing chart cards on `/admin/analytics` with four `TrendChart`s
      (active learners, completions, attempts, signups) fed by the new `/trends` endpoint and the
      range selector; drop the "Logins per day" chart card (data still exists on `/overview`, just
      not rendered here).
- [x] 4.2 Delete `frontend/src/domains/administration/components/analytics/area-chart.tsx` (last caller replaced).

## 5. Verification

- [x] 5.1 Check for live `pytest`/`python` processes before every test run (documented
      shared-checkout constraint) — defer if found. Deferred once behind a ~10-minute concurrent
      full-suite run this round; re-checked and waited it out before running anything.
- [x] 5.2 Backend tests for all new/changed functions and endpoints green — 26/26
      (`test_analytics_trends.py`), plus 32/32 across the adjacent
      active-learners/kpi-drilldowns/analytics-events suites confirming zero regression from the
      `_daily_counts`/`_dense_day_series` refactor.
- [x] 5.3 `cd frontend && npx tsc --noEmit` clean (excluding the confirmed pre-existing, unrelated
      `DraftReadyBanner` error from a concurrent session's in-progress work, verified via
      `git status`).
- [x] 5.4 `python -m py_compile` on every new/edited backend file — clean.
- [x] 5.5 Rebuilt both Docker images (frontend: `--no-cache` full rebuild since `recharts` is a new
      dependency), confirmed healthy, live-smoke-tested `/trends` for all three windows against
      real Postgres data (confirmed real, non-zero counts, not just zeros — proving the date-key
      fix works live, not only under the SQLite test suite), confirmed a 422 on an invalid window
      with real auth, confirmed the new chart/range-selector code and the deleted `area-chart.tsx`
      are reflected in the served frontend bundle.
- [x] 5.6 Updated `docs/project-plan.md` per this repo's maintenance rule, in the same session.
