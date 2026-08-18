## 1. `current_lesson` gains domain/framework (path)

- [x] 1.1 Extend `current_lesson_for_users` (`analytics_metrics_service.py`) to SELECT
      `Domain.name`/`Framework.name` alongside the existing columns — same query, no new join.
- [x] 1.2 Add `domain: str`/`framework: str` to the `CurrentLesson` schema (`schemas/
      active_learners.py`).
- [x] 1.3 Update unit tests for `current_lesson_for_users` to assert the new fields; confirm the
      two existing callers' tests (active-learners list, learner report) still pass with the
      richer shape (no call-site code change expected, only response content grows).

## 2. Platform-wide recent completions

- [x] 2.1 Add `recent_completions(db, *, limit=30, offset=0) -> dict` to
      `analytics_metrics_service.py` per design.md §2 — join `LessonProgress` → `User` →
      `ContentItem`, `completed.is_(True)`, ordered by `completed_at` desc, paginated, `total`
      via `.count()`.
- [x] 2.2 Add a schema (`RecentCompletionRow`: `user_id, full_name, email, lesson_id,
      lesson_title, completed_at`; `RecentCompletionsResponse`: `items, total`).
- [x] 2.3 Add `GET /api/v1/admin/analytics/recent-completions` (admin-gated, `limit`/`offset`).
- [x] 2.4 Tests: multiple learners' completions appear individually (not grouped); pagination;
      empty state; admin-gating.

## 3. Platform-wide recent exercise attempts

- [x] 3.1 Add `recent_attempts(db, *, limit=30, offset=0) -> dict` to
      `analytics_metrics_service.py` (or a dedicated function reusing
      `resolve_attempt_content`, per design.md §3) — same shape as
      `admin_users.py`'s `user_attempts` minus the `user_id` filter, plus a `User` join for
      `full_name`/`email`.
- [x] 3.2 Add a schema mirroring `AttemptRecord` plus `learner_id`/`learner_name`/`learner_email`.
- [x] 3.3 Add `GET /api/v1/admin/analytics/recent-attempts` (admin-gated, `limit`≤100, `offset`).
- [x] 3.4 Tests: attempts from multiple learners appear with correct learner attribution;
      orphaned-lesson attempts (per ADR 0010) still appear (outer join, not inner); pagination;
      admin-gating.

## 4. Frontend

- [x] 4.1 Extend `CurrentLesson` TS type (`admin-analytics-service.ts`) with `domain`/`framework`;
      render the path on the learner detail page's "Currently learning" section and the
      active-learners list's "Current learning" column.
- [x] 4.2 Add `frontend/src/app/admin/analytics/recent-completions/page.tsx` — a list (learner,
      lesson, completed-at), each learner name linking to `/admin/users/{id}`.
- [x] 4.3 Add `frontend/src/app/admin/analytics/recent-attempts/page.tsx` — renders via the
      extended `AttemptCard`, each learner name linking to `/admin/users/{id}`.
- [x] 4.4 Extend `AttemptCard` with an optional `learnerName` prop/slot per design.md §4 — no
      visual change on existing per-learner usages (prop omitted there). Also added
      `learnerHref` so the name links out without hijacking the card's own expand/collapse
      click target.
- [x] 4.5 Wire the "Completions" and "Exercise accuracy" StatTiles on `admin/analytics/page.tsx`
      to the two new pages (reuse the `href`-enabled `StatTile` from
      `admin-active-learners-drilldown`).

## 5. Verification

- [x] 5.1 Check for live `pytest`/`python` processes before every test run (documented shared-
      checkout constraint) — defer if found, never run concurrently against the same `test.db`.
      None found at any check this round.
- [x] 5.2 Backend tests for all new/changed functions and endpoints green — 20/20 passing
      (`test_learning_kpi_drilldowns.py` + updated `test_active_learners_list.py`).
- [x] 5.3 `cd frontend && npx tsc --noEmit` — clean (excluding the confirmed pre-existing,
      unrelated `DraftReadyBanner` error from a concurrent session's in-progress work, verified
      via `git status`).
- [x] 5.4 `python -m py_compile` on every new/edited backend file — clean.
- [x] 5.5 Rebuilt both Docker images, confirmed healthy, confirmed the new backend route/service
      code and both new frontend page chunks are present in the running containers (not just
      "container healthy"), confirmed both new endpoints live and correctly gated (401
      unauthenticated). Full authenticated live-data smoke test skipped (no read access to the
      admin credentials file this session); the underlying functions are covered end-to-end by
      the 20 passing tests instead.
- [x] 5.6 Updated `docs/project-plan.md` per this repo's maintenance rule, in the same session —
      including an explicit note of what remains out of scope (New learners drill-down already
      served; at-risk/inactive not exposed; Recharts/dashboard redesign, P1).
