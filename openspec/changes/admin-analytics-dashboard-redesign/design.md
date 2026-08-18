## Context

P0 + P1.1 made the data layer and charting real; the page itself is still a flat stack of cards in
build order. The owner's instruction for this change is explicit: **"Do not change analytics
semantics, event definitions, metric calculations, or existing drill-down endpoints. P1.2 is a
presentation/UX restructuring built on the already-verified P0 + P1.1 foundation."** Every fact on
the redesigned page must already be reachable through an existing API call.

## Goals / Non-Goals

**Goals:**
- Reorder/regroup the existing page into five named sections that match how an admin actually
  reasons about the platform: Overview → Learner Activity → Learning Outcomes → User Growth →
  Recent Activity.
- Preserve every existing capability: all four StatTile `href`s, the range selector governing all
  four trend charts, the Content KPI row's data, "most-completed lessons", "latest signups".
- Give Recent Activity a consistent shape: a short preview (5 rows) of each existing list, with a
  "View all" link to the full page that P0 tier 3 already built.

**Non-Goals:**
- No new metric, event, or endpoint. If a section in an earlier sketch of this redesign needs data
  that doesn't exist yet (see Decision 4 — "learners needing attention"), that section is cut, not
  half-built.
- No change to how any existing number is computed. `/overview` and `/trends` are called exactly
  as P0/P1.1 left them.
- Not a full visual redesign (new color system, new typography) — same dark theme tokens, same
  card styling, same `StatTile`/`TrendChart`/`RangeSelector` components. Only their arrangement and
  grouping changes.

## Decisions

### 1. Five sections, each with a clear one-line purpose, in reasoning order
```text
Platform Overview   → "How many learners are there, and the headline numbers"
Learner Activity     → "Are they actually learning, over time"
Learning Outcomes    → "What's the outcome of that activity (completions, correctness)"
User Growth          → "Is the platform growing"
Recent Activity      → "Where do I click to look at something specific right now"
```
This ordering is deliberate: overview first (orientation), then the two "is it working" trend
sections, then growth (a slower-moving, less urgent signal), then the action/drill-down section
last — an admin scans top-to-bottom and ends on "here's where to click", not the reverse.

### 2. ONE range selector governs all three trend sections, not one per section
`Learner Activity`, `Learning Outcomes`, and `User Growth` all read from the SAME `/trends`
response (one fetch, one `days` value) — P1.1 built it this way deliberately so the range control
doesn't cost 3-4x the queries. Splitting the selector per-section would require either duplicating
state (and the charts within a window could disagree about the range, which is worse UX than one
control) or N separate `/trends` calls (a backend change this proposal is explicitly scoped not to
make). The selector renders once, visually attached to the top of the trends block (before
"Learner Activity"), with a caption noting it applies to the charts below it.

### 3. Content KPI row demoted, not deleted
Technologies/Lessons/Published are legitimate, already-fetched data
(`AnalyticsOverview.content`) that an admin may still want — deleting it would be a silent feature
regression this change wasn't asked to make. It moves to a smaller, single-row strip (compact
stat pills, not full `StatTile` cards) placed after Learning Outcomes/before Recent Activity — present,
but visually secondary to the four questions the redesign centers on.

### 4. "Learners needing attention" is cut, not stubbed
An earlier sketch of this redesign's Recent Activity section included an at-risk/inactive-learners
tile. No such metric exists in `analytics_metrics_service.py` today (P0 tier 3's design.md scoped
this out explicitly, for the same reason: building a new cohort definition was out of scope then).
Building it now, under cover of "just wiring up the redesign", would violate this change's own
"no new metrics" constraint — so it's cut. Recent Activity's fourth slot instead uses the existing
"most-completed lessons" data (`AnalyticsOverview.top_lessons`), which already exists and already
needed a home in the redesign. An at-risk cohort surface is named explicitly as a P2 candidate.

### 5. Recent Activity previews reuse existing endpoints at `limit: 5`, no new backend code
```tsx
adminAnalyticsService.recentCompletions({ limit: 5 })
adminAnalyticsService.recentAttempts({ limit: 5 })
```
Both already accept `limit`/`offset` (P0 tier 3) — a preview is simply a smaller page of the same
list, not a new query shape. "Latest signups" and "Most-completed lessons" already ship inside
`/overview` capped at 5, so those two preview slots need no new fetch at all.

### 6. A shared `PreviewCard` component, not four bespoke ones
```tsx
<PreviewCard title="Recent completions" icon={<BookOpenCheck />} viewAllHref="/admin/analytics/recent-completions">
  {items.map(...)}
</PreviewCard>
```
One shell (card chrome + title + "View all" link + empty state), four different row renderers
passed as children — avoids four near-identical card components that would drift out of sync
visually over time.

## Risks / Trade-offs

- **[Trade-off]** Adding two more fetches (`recentCompletions`/`recentAttempts` at `limit: 5`) to
  the dashboard's initial load. Accepted — both are already-indexed, `LIMIT 5` queries (cheap), and
  this is exactly what the two existing full endpoints were built to serve; no new query shape.
- **[Risk]** Cutting "learners needing attention" from this round may read as a regression against
  the very-first, roughest sketch of the redesign. Mitigated by stating explicitly in the proposal
  and this design doc why it's cut (no backing metric, scope discipline), rather than silently
  omitting it.

## Migration Plan

1. Extract a `PreviewCard` shared component.
2. Add `limit: 5` preview fetches for recent completions/attempts (reusing existing service
   methods, no backend change).
3. Restructure `admin/analytics/page.tsx` into the five sections, moving existing pieces (no
   logic changes) and demoting the Content KPI row.
4. No feature flag needed — single page, additive/reorganizational only; rollback is a plain
   revert of the one file.
