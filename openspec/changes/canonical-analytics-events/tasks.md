## 1. `AnalyticsEvent` model + migration

- [x] 1.1 Add `AnalyticsEvent` model (`backend/app/models/analytics_event.py`) — `id, user_id
      (FK users, CASCADE), event_type, lesson_id (no FK), exercise_id (no FK), payload (JSONB,
      nullable), occurred_at` — per design.md §2. Import it in `main.py` so `create_all` sees it.
- [x] 1.2 Add the has_table-guarded Alembic migration (mirror
      `c4e6a8b0d2f4_mentor_os_learner_events.py`'s template exactly) creating `analytics_events`
      plus a composite `(user_id, occurred_at)` index and a plain `event_type` index.
- [x] 1.3 Run `alembic upgrade head` locally against the dev DB and confirm the table + both
      indexes exist.

## 2. Single-writer event service + guard test

- [x] 2.1 Add `backend/app/services/analytics_events_service.py` — event-type constants
      (`SESSION_STARTED`, `SESSION_ENDED`, `LESSON_COMPLETED`, `EXERCISE_ATTEMPTED`,
      `CHALLENGE_SUBMITTED`), an `AnalyticsEvents` class with `emit()` (best-effort — catches and
      logs, never raises to the caller) and two read helpers (`count_distinct_users`,
      `count_events`) per design.md §4. Module docstring explicitly states why this is a SEPARATE
      log from Mentor OS's `learner_events` (cross-reference design.md).
- [x] 2.2 Add `backend/app/tests/test_analytics_events.py` with
      `test_only_analytics_events_appends_the_log` — same regex-scan shape as
      `test_mentor_events.py::test_only_mentor_events_appends_the_log`, allow-listing
      `analytics_events_service.py`/`analytics_event.py`.
- [x] 2.3 Add a test proving Mentor OS's own guard test still passes unmodified (i.e. this change
      touched zero files in Mentor OS's allow-list) — run `test_mentor_events.py` as part of this
      task's verification, don't just assume it's unaffected.
- [x] 2.4 Add unit tests for `emit()`: a normal emit persists a row with the right fields; an emit
      that raises internally (e.g. bad DB state) is swallowed and logged, never propagated.

## 3. Emission at the five canonical write points

- [x] 3.1 `session_started` — `backend/app/api/v1/auth.py`'s `login_user`, immediately after the
      existing `UserSession(...)` construction. Wrap in try/except per design.md's best-effort
      rule.
- [x] 3.2 `session_ended` — `backend/app/api/v1/activity.py`'s `end_session`
      (`POST /activity/session/end`), after `session.ended_at = now`.
- [x] 3.3 `lesson_completed` — `backend/app/repositories/progress_repository.py`'s
      `record_completion_side_effects` (the ONE method both completion flip-paths already call
      for the Mentor OS event + spaced-repetition scheduling) — add the new emit call alongside
      the existing `mentor_events.emit` call, same try/except.
- [x] 3.4 `exercise_attempted` — `progress_repository.record_attempt` (the one method that
      constructs every `ExerciseAttempt`).
- [x] 3.5 `challenge_submitted` — `backend/app/repositories/challenge_repository.py`'s
      `record_attempt` (the one method that constructs every `ChallengeAttempt`).
- [x] 3.6 Add an integration test per call site (5 total) asserting: the underlying action (login,
      session end, lesson completion, exercise attempt, challenge submission) still succeeds AND
      records exactly one `analytics_events` row of the right `event_type`/`user_id`.
- [x] 3.7 Add a test proving emission failure doesn't break the underlying action — monkeypatch
      `analytics_events.emit` to raise, then confirm (for at least the lesson-completion path) the
      completion itself still commits successfully.

## 4. Canonical metrics service

- [x] 4.1 Add `backend/app/services/analytics_metrics_service.py` with `active_learner_ids(db,
      *, since)` per design.md §7 (union of lesson-completion/exercise-attempt/challenge-attempt
      user ids since a timestamp — reads EXISTING tables, not `analytics_events`).
- [x] 4.2 Add `daily_active_learners(db, date)` and `weekly_active_learners(db, week_start)` (DAU/
      WAU) built on the same `active_learner_ids` primitive.
- [x] 4.3 Add `completions(db, *, since)` and `accuracy(db, *, since)` — consolidate the existing
      inline queries from `admin_analytics.py` (lines ~68-78, ~95-99) into named, documented
      functions with no behavior change to their math, only their location.
- [x] 4.4 Unit tests: `active_learner_ids` correctly includes a completions-only learner and a
      challenge-only learner, and correctly EXCLUDES a logins-only learner (the exact defect this
      proposal fixes) — mirrors the spec's two scenarios.
- [x] 4.5 Unit tests for `daily_active_learners`/`weekly_active_learners`/`completions`/`accuracy`
      against a small constructed fixture set with known expected numbers.

## 5. Rewire the overview endpoint

- [x] 5.1 Rewrite `backend/app/api/v1/admin_analytics.py`'s `overview` handler to call
      `analytics_metrics_service` for `active_learners_7d`/`completions`/`accuracy` instead of its
      current inline queries — response shape (every key the frontend already reads) SHALL stay
      identical.
- [x] 5.2 Add/update an integration test for `GET /api/v1/admin/analytics/overview` asserting the
      returned `active_learners_7d` reflects the corrected (learning-activity) definition, using a
      fixture with a logins-only learner who must now be excluded and a completions-only learner
      who must now be included (this is the number changing on purpose — assert the NEW expected
      value, not the old one).
- [x] 5.3 Manually hit `/admin/analytics` in the running app and confirm the page renders with no
      changes needed on the frontend (same StatTiles, same charts, same shape) — only the "Active
      learners" number should differ from before.

## 6. Verification

- [x] 6.1 `cd backend && uv run pytest app/tests/ -q` — full suite green, including the existing
      `test_mentor_events.py` (proving zero collateral impact on Mentor OS) and
      `test_streak_reminder*`/`list_users_with_streak_at_risk`-adjacent tests (proving the
      untouched streak-at-risk cohort still behaves identically).
- [x] 6.2 `cd backend && python -m py_compile` on every new/edited file.
- [x] 6.3 `docker compose up -d --build backend` and confirm the migration runs clean against a
      fresh dev DB and against an already-`create_all`'d one (the CI/CD has_table-guard scenario
      CLAUDE.md warns about).
- [x] 6.4 Update `docs/project-plan.md` per this repo's maintenance rule — flip this item's
      checkbox and note the "Active learners" number's expected, intentional change, in the same
      session, before ending.
- [x] 6.5 Note explicitly in the PR/summary that drill-down UI, the Learner Activity page, Learner
      Detail timeline, Recharts, time-range selectors, and the dashboard redesign are NOT part of
      this change — they are separate, later proposals per the agreed P0/P1/P2 staging.
