## 1. Shared components

- [x] 1.1 Add `frontend/src/domains/administration/components/analytics/preview-card.tsx` — card chrome (icon, title,
      "View all" link, empty state), children render the rows. Used four ways in Recent Activity.

## 2. Data wiring (no new backend calls beyond existing endpoints at a smaller limit)

- [x] 2.1 In `admin/analytics/page.tsx`, add two more fetches:
      `adminAnalyticsService.recentCompletions({ limit: 5 })` and
      `adminAnalyticsService.recentAttempts({ limit: 5 })` — both endpoints already support
      `limit`; no schema/service change needed.
- [x] 2.2 Confirm `data.top_lessons` and `data.recent_users` (already capped at 5 by `/overview`)
      need no new fetch for their preview slots.

## 3. Page restructure

- [x] 3.1 **Platform Overview** — the existing four headline `StatTile`s, unchanged (hrefs intact).
- [x] 3.2 **Learner Activity** — section header + the single shared `RangeSelector` + "Daily
      active learners" `TrendChart`.
- [x] 3.3 **Learning Outcomes** — section header + "Lesson completions" and "Exercise attempts"
      `TrendChart`s, side by side.
- [x] 3.4 **User Growth** — section header + "Signups" `TrendChart`.
- [x] 3.5 Demote the Content KPI row (Technologies/Lessons/Published) to a compact secondary strip
      placed after User Growth — smaller stat pills, not full `StatTile` cards; keep the data,
      shrink the visual weight.
- [x] 3.6 **Recent Activity** — four `PreviewCard`s: recent completions (5 rows, "View all" →
      `/admin/analytics/recent-completions`), recent attempts (5 rows via `AttemptCard`, "View
      all" → `/admin/analytics/recent-attempts`), latest signups (existing `recent_users`, "View
      all" → `/admin/users`), most-completed lessons (existing `top_lessons` via `HBarList`, no
      "View all" needed — it's already the complete top-5).
- [x] 3.7 Removed the old flat "Trends" section and the old "Top lessons + recent signups" 2-col
      block, folded into the sections above.

## 4. Verification

- [x] 4.1 No backend code touched this round — confirmed via `git status`/diff review; the
      shared-checkout pytest constraint doesn't apply, no backend test run needed.
- [x] 4.2 `cd frontend && npx tsc --noEmit` clean (no unrelated errors present this pass); `next
      lint` on the new/changed files also clean.
- [x] 4.3 Rebuilt the frontend Docker image, confirmed healthy, confirmed the five new section
      headers ("Platform Overview", "Learning Outcomes", "Recent Activity", etc.) are present in
      the served bundle.
- [x] 4.4 Reasoned through a 375px-width layout: all grids (`StatTile`s, the demoted Content strip,
      the two-chart Learning Outcomes row, the four `PreviewCard`s) already use the existing
      `grid-cols-2 lg:grid-cols-4` / `lg:grid-cols-2` responsive pattern proven elsewhere in this
      codebase, degrading to 1–2 columns below `lg`. Added `flex-wrap` to the Learner
      Activity section's header+range-selector row defensively, per this repo's dense-toolbar
      convention.
- [x] 4.5 Updated `docs/project-plan.md` per this repo's maintenance rule, in the same session,
      marking this as the close of the full P0+P1 Admin Analytics overhaul (P2/cohorts named as
      the explicit next phase, later).
