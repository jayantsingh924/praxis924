## ADDED Requirements

### Requirement: Real chart rendering with axes, tooltip, and empty state
The system SHALL render the four headline trend charts (daily active learners, lesson
completions, exercise attempts, signups) using a real charting library with labelled axes, dated
x-values, an exact-value hover tooltip, responsive sizing, and a distinguishable empty state —
never a flat zero-line indistinguishable from a rendering failure.

#### Scenario: Hovering a chart shows the exact value and date
- **GIVEN** a trend chart with at least one non-zero day in its series
- **WHEN** an admin hovers over a point on the chart
- **THEN** a tooltip shows that day's exact date and count

#### Scenario: A chart with no data in the window shows an explicit empty state
- **GIVEN** a trend chart whose series is all zero for the selected window
- **WHEN** the chart renders
- **THEN** it shows a labelled empty state instead of a flat line at zero

### Requirement: A 7d/30d/90d range selector refetches real data for the window
The system SHALL expose a range control (7, 30, or 90 days) for the four trend charts, backed by
a dedicated endpoint that returns real per-day data for the selected window — not a client-side
slice of a fixed-length payload.

#### Scenario: Selecting 90 days shows 90 real days of data
- **GIVEN** the range selector defaults to 30 days
- **WHEN** an admin selects the 90-day option
- **THEN** each of the four charts re-renders with up to 90 real daily data points, fetched for
  that window, not truncated from a 30-day payload

#### Scenario: An out-of-range window is rejected
- **WHEN** the trends endpoint is called with a `days` value other than 7, 30, or 90
- **THEN** it responds with a validation error, not a silently-clamped or arbitrary window

### Requirement: New per-day aggregations reuse existing canonical definitions, never redefine them
`active_learners_by_day` SHALL use the exact same three signal tables and filters as the existing
`active_learner_ids`/`active_learners_count` (lesson completion, exercise attempt, challenge
submission — never a bare login), grouped by calendar day instead of by a single window.
`completions_by_day` SHALL use the exact same filter as the existing `total_completions`
(`LessonProgress.completed.is_(True)`), grouped by calendar day. Neither introduces a second,
independently-defined notion of "active" or "completed".

#### Scenario: The daily-active-learners chart and the Active Learners KPI never disagree about who counts
- **GIVEN** a learner whose only activity in a day is an exercise attempt (no login)
- **WHEN** that day is included in both the "Active learners" KPI's window and the daily
  active-learners chart
- **THEN** both count that learner as active for that day, and neither counts a learner whose only
  activity was logging in

### Requirement: Existing trend series are moved into the canonical metrics service, not duplicated
`attempts_by_day` and `signups_by_day` SHALL be computed by a single function in
`analytics_metrics_service.py`, parameterized by the requested number of days, and called by BOTH
the existing `/admin/analytics/overview` endpoint and the new trends endpoint — no query duplicated
across the two endpoints.

#### Scenario: Overview and trends never disagree about signups on an overlapping day
- **GIVEN** a given calendar day within both `/overview`'s fixed 30-day window and a `/trends?days=30`
  request
- **WHEN** both endpoints are queried
- **THEN** they report the identical signup count for that day, because both call the same function

### Requirement: Logins-per-day data is retained but no longer a headline trend chart
The system SHALL continue to compute and expose `logins_by_day` on the existing `/overview`
endpoint unchanged. It SHALL NOT be one of the four charts rendered by the new range-controlled
trend section, since a bare login is explicitly not learning activity under the canonical
active-learner definition.

#### Scenario: Logins data still exists but isn't a headline chart
- **WHEN** an admin loads `/admin/analytics`
- **THEN** the four range-controlled trend charts are active learners, completions, attempts, and
  signups — not logins — while `/overview`'s response still includes `logins_by_day`
