## 1. Shared "current lesson" helper

- [x] 1.1 Add `_current_lesson_for_users(db, user_ids) -> dict[UUID, dict]` to
      `backend/app/services/analytics_metrics_service.py` per design.md §2 — one windowed query
      (`row_number()` partitioned by `user_id`, ordered by `LessonTimeSpent.last_heartbeat_at`
      desc) joined to `LessonProgress` (uncompleted only) then up through
      `ContentItem → Framework → Domain → Technology`.
- [x] 1.2 Unit tests: a learner with one in-progress, time-tracked lesson resolves correctly
      (lesson title + technology name); a learner with only COMPLETED lessons resolves to no
      entry; a learner with multiple in-progress lessons resolves to the most recently
      time-tracked one, not an arbitrary one; query count stays fixed for 1 vs. many user ids
      (assert via a query-counting fixture or by construction, mirroring how
      `leaderboard_summaries` is tested if a precedent exists).

## 2. Batched active-learners list + endpoint

- [x] 2.1 Add `active_learners_list(db, *, since, limit=50, offset=0) -> dict` to
      `analytics_metrics_service.py` per design.md §1 — reuses tier 1's `active_learner_ids` for
      the id set, batches completion/accuracy/last-activity per design's 8-query shape, calls
      `_current_lesson_for_users` once for the whole id set, sorts by last-activity desc, and
      paginates in Python (design.md §5).
- [x] 2.2 Add a schema module (`backend/app/schemas/active_learners.py` or extend
      `schemas/analytics.py` if one already exists) — `ActiveLearnerRow`
      (`user_id, full_name, email, avatar_url, completion_pct, accuracy_pct,
      last_learning_activity, current_lesson: Optional[CurrentLesson]`) and
      `ActiveLearnersResponse` (`items, total`).
- [x] 2.3 Add `GET /api/v1/admin/analytics/active-learners` to `admin_analytics.py`
      (`require_admin`-gated, `days`/`limit`/`offset` query params), calling
      `active_learners_list`.
- [x] 2.4 Integration tests: the exact query-count-is-fixed scenario from the spec (construct N
      active learners, assert the response is correct and — if feasible — assert query count
      doesn't scale with N); a learner excluded by the canonical active-learner definition
      (logins-only) does NOT appear in the list; pagination (`limit`/`offset`) returns the right
      slice and `total` reflects the full active-learner count, not the page size.

## 3. Extend `LearnerReport` with `current_lesson`

- [x] 3.1 Add `current_lesson: Optional[CurrentLesson] = None` to the `LearnerReport` schema
      (`backend/app/schemas/learner_report.py`) — reuse the `CurrentLesson` shape from task 2.2
      (import, don't redefine).
- [x] 3.2 Populate it in `learner_report_service.build_learner_report` via
      `_current_lesson_for_users(db, [user.id])` — same shared helper, single-id call.
- [x] 3.3 Add a test asserting a learner's `current_lesson` in `GET /admin/users/{id}/report`
      matches exactly what `active_learners_list` would report for the same learner (the spec's
      "list and detail page agree" scenario) — construct one learner active in both, assert
      field-for-field equality of the `current_lesson` object from each endpoint.

## 4. Frontend — active-learners list page

- [x] 4.1 Add `activeLearners(params)` to `frontend/src/domains/administration/api/admin-analytics-service.ts`
      (or wherever the existing `overview()` call lives) + matching TS types
      (`ActiveLearnerRow`, `ActiveLearnersResponse`, reusing `LearnerReportPerson`-style field
      names where they overlap, per design.md's "reuse existing DTO field names" convention).
- [x] 4.2 Add `frontend/src/app/admin/analytics/active-learners/page.tsx` — a table (Learner |
      Current learning | Progress | Last learning activity | Accuracy), each row a `<Link
      href={\`/admin/users/${id}\`}>`. A learner with no `current_lesson` shows an explicit
      "—"/"Not started" cell, never blank (per the spec's explicit-absence requirement). Reuse
      existing table/list styling conventions from `admin/users/page.tsx` rather than inventing
      new patterns.
- [x] 4.3 Add an empty state (zero active learners) and a loading state, matching existing admin
      page conventions.

## 5. Wire up the two StatTile links

- [x] 5.1 On `frontend/src/app/admin/analytics/page.tsx`, wrap the "Active learners" StatTile in
      a `<Link href="/admin/analytics/active-learners">`.
- [x] 5.2 Wrap the "Total users" StatTile in a `<Link href="/admin/users">` — no new backend or
      page work (design.md §4).
- [x] 5.3 Confirm both tiles get a visible hover/focus affordance (cursor pointer, subtle
      highlight) so they read as clickable, not just decorated — match whatever hover pattern
      `admin/users/page.tsx`'s existing clickable rows already use.

## 6. Frontend — "Currently Learning" on the learner detail page

- [x] 6.1 On `frontend/src/app/admin/users/[userId]/page.tsx`, add a "Currently Learning" section
      right after the profile header card (before the existing Learning-status/Engagement
      block), sourced from `report.current_lesson` — technology + lesson title, styled
      consistently with the adjacent cards. Absent `current_lesson` renders an explicit
      "Not currently on a lesson" state, not an empty gap.
- [x] 6.2 Update the `LearnerReport` TS type in `admin-users-service.ts` to include
      `current_lesson`.

## 7. Verification

- [x] 7.1 `cd backend && uv run pytest app/tests/ -k "active_learners or current_lesson or learner_report" -q` plus a full-suite run — green (accounting for the pre-existing SQLite/Windows
      single-process flakiness documented in `canonical-analytics-events`; confirm any failures
      are non-deterministic by re-running in isolated batches, not new deterministic regressions).
- [x] 7.2 `cd frontend && npx tsc --noEmit` — clean.
- [x] 7.3 `python -m py_compile` on every new/edited backend file.
- [x] 7.4 Rebuild both Docker images, confirm containers healthy, and live-smoke-test
      `GET /admin/analytics/active-learners` and the updated `GET /admin/users/{id}/report`
      against real Postgres data.
- [x] 7.5 Manually confirm in the running app: clicking "Active learners" reaches the list;
      clicking a learner row reaches their existing detail page; clicking "Total users" reaches
      `/admin/users`; the "Currently Learning" section renders on the learner detail page.
- [x] 7.6 Update `docs/project-plan.md` per this repo's maintenance rule — flip this item's
      checkbox and status in the same session, before ending, and note explicitly that other
      metrics' drill-downs, cohort filters, Recharts, and the dashboard redesign remain out of
      scope for future rounds.
