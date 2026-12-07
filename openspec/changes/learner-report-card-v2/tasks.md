## 1. Backend — canonical `LearnerReport` schema

- [x] 1.1 Add `LearnerReport` and its nested Pydantic models (`LearnerInfo`, `AccountStatus`,
      `Presence`, `Engagement`, `LearningProgress`, `Practice`, `Consistency`, `Sessions`,
      `RecentActivity`, `Recommendation`) to `backend/app/schemas/user.py` (or a new
      `backend/app/schemas/learner_report.py` if that keeps `user.py` from growing too large) —
      per design.md §2. `sessions.total_time_seconds`/`avg_session_seconds` and
      `engagement.score` are `Optional[int]`, not defaulted to `0`.
- [x] 1.2 Add unit coverage asserting the schema serializes `None` (not `0`) for untracked
      session time when `login_count == 0`.

## 2. Backend — engagement grade calculation

- [x] 2.1 Create `backend/app/services/learner_report_service.py` with a
      `compute_engagement(progress_summary, activity_totals, joined_at, now) -> EngagementResult`
      function that ports `computeRating()`'s formula verbatim (weights: completion 40% /
      accuracy 30% / recency 20% / streak 10%; grade thresholds A>=85, B>=70, C>=50, D<50; the
      `"NEW"` and `"S"`/"Getting Started" early-account branches) — per design.md §3. Accept
      `last_learning_activity` and `last_account_activity` as two separate, explicitly-named
      timestamp inputs (never a single pre-merged value).
- [x] 2.2 Implement the verdict-text rule from the `learner-report` spec's "Engagement verdict
      text is never contradicted by recent activity data" requirement: when the recency gap is
      driven by absence of learning activity (i.e. `last_learning_activity` is null or older than
      `last_account_activity`), the verdict must say "No learning activity in N days", never a
      bare "No activity in N days".
- [x] 2.3 Add tests: NEW grade for a learner with zero history; S/"Getting Started" for a learner
      joined <=3 days ago; A/B/C/D thresholds at their boundary scores; and the specific bug
      scenario from the proposal — a learner with one login 20 days ago and zero learning
      history must get a verdict that says "learning activity", not a bare "activity" claim that
      a nearby login entry would contradict.
- [x] 2.4 Delete `computeRating()` from `frontend/src/domains/identity/lib/user-activity-report.ts` once the
      PDF is repointed at the new endpoint (see task 5.3) — do not leave a second implementation
      behind.

## 3. Backend — recent activity split

- [x] 3.1 In the report-assembly service, build `recent_activity.learning` (lesson completions +
      exercise attempts, newest first, capped e.g. at 5) and `recent_activity.account` (logins,
      same cap) as two separate lists, always `[]` (never `null`) when empty.
- [x] 3.2 Add a test asserting a login-only learner (zero lesson/exercise history) produces
      `recent_activity.learning == []` and a non-empty `recent_activity.account`.

## 4. Backend — the `/report` endpoint

- [x] 4.1 Add `GET /admin/users/{user_id}/report` to `backend/app/api/v1/admin_users.py`
      (`require_admin`-gated, matching the existing routes in that file), composing the
      `LearnerReport` from `progress_repository.summary()` and the same session/lesson-time
      aggregation `/activity` uses — no duplicated queries (design.md §1).
- [x] 4.2 Populate `account.status` from the existing `is_active` flag, `presence.is_online` from
      the existing online-presence signal (same one backing `/admin/users/stats`'s `online_now`)
      — computed independently, never derived from one another or from engagement.
- [x] 4.3 Populate `learner.avatar_url` from the existing `User.avatar_url` field (`AdminUserOut`
      already exposes it).
- [x] 4.4 Populate `learning_progress`/`practice`/`consistency` directly from
      `progress_repository.summary()`'s existing fields (`lessons_completed`, `lessons_total`,
      `completion_pct`, `exercises_attempted`, `exercises_correct`, `accuracy_pct`,
      `streak_days`, `active_days`) — no recomputation.
- [x] 4.5 Populate `recommendation.action`/`reason` from the engagement grade (e.g. `"re_engage"`
      + reason text for grade `"D"`, `"none"` otherwise) per the `learner-report` spec — do not
      change the existing `send-reengagement-email` route or its trigger.
- [x] 4.6 Add an integration test: `GET /admin/users/{id}/report` for a learner with one login and
      zero learning history returns `account.status="active"`, `presence.is_online` reflecting
      actual session state, `engagement.grade` at the low end with a "learning activity"-qualified
      verdict, `learning_progress.completion_pct == 0` (not "pending"), `sessions.login_count == 1`
      with non-null `total_time_seconds`, and `recent_activity.learning == []` /
      `recent_activity.account` containing the login.
- [x] 4.7 Add a test with a learner who has never logged in, asserting
      `sessions.total_time_seconds`/`avg_session_seconds` are `null`, not `0`.
- [x] 4.8 Run `cd backend && uv run pytest app/tests/test_admin_users_presence.py -q` plus the new
      report test file to confirm nothing regresses the existing `/admin/users` stats/presence
      contract.

## 5. Frontend — data plumbing

- [x] 5.1 Add `avatar_url: string | null` to the `ManagedUser` type in
      `frontend/src/domains/identity/api/admin-users-service.ts` (currently missing — this is why the field
      never reaches the admin page today) and add a `LearnerReport` TS type mirroring the backend
      schema, plus an `adminUsersService.report(id): Promise<LearnerReport>` call.
- [x] 5.2 Run `npx tsc --noEmit` after this step to confirm the new type doesn't break existing
      `ManagedUser` consumers (the admin users list page, the user-detail page).

## 6. Frontend — admin dashboard (learner-detail page)

- [x] 6.1 In `frontend/src/app/admin/users/[userId]/page.tsx`, fetch the new `/report` endpoint
      alongside the existing `get`/`progress`/`activity` calls.
- [x] 6.2 Replace the generic role-icon header (lines ~151-156) with the learner's `avatar_url`
      when present, keeping the existing role icon as the no-avatar fallback (per the
      `learner-report` spec's avatar requirement — not initials on this surface, to match the
      dashboard's existing convention).
- [x] 6.3 Add an on-screen engagement/risk display (grade, score, verdict) sourced from
      `report.engagement` — today this is PDF-only; the dashboard must show it too so an admin
      doesn't need to download a PDF to see risk status.
- [x] 6.4 Render `learning_progress` with the "X / Y lessons · Z% completed · N remaining"
      phrasing (no "Pending" label) and `sessions` with the "Not tracked" vs. real-value
      distinction, sourced from the new endpoint's typed nulls.

## 7. Frontend — PDF rewrite

- [x] 7.1 Rewrite `frontend/src/domains/identity/lib/user-activity-report.ts` to accept a fetched
      `LearnerReport` and render every section from it — remove the independent
      `progress`/`activity` recomputation and the `computeRating()` call (deleted in task 2.4).
- [x] 7.2 Update the PDF header to draw the real avatar image (fetched from `avatar_url`) into
      the existing circle placement when present, falling back to the current initials-circle
      logic only when `avatar_url` is null.
- [x] 7.3 Remove the standalone `D`/single-letter avatar-like element from the "At Risk" card —
      render the card as grade + score + verdict text only, no avatar-shaped element inside it
      (per the `learner-report` spec's "never a manufactured identity element" requirement).
- [x] 7.4 Replace "PENDING 100%" curriculum rendering with the "X / Y lessons · Z% completed · N
      remaining" phrasing (shared string-building logic with the dashboard where practical).
- [x] 7.5 Replace bare "0s" time-on-platform/avg-session rendering with a "Not tracked" state when
      the corresponding value is `null`.
- [x] 7.6 Split "Recent Activity" into two labeled sections — "Recent learning activity" (with an
      explicit "No learning activity recorded" when empty) and "Recent account activity" — per
      the `learner-report` spec's recent-activity requirement.
- [x] 7.7 Add a "Recommended action" section rendering `recommendation.action`/`reason` when
      `action != "none"`.
- [x] 7.8 Use the freed vertical space (today ~1/3 of the page is empty) for the learner-health
      summary and recommended-action sections added above, rather than leaving it blank.

## 8. Verification

- [x] 8.1 `cd backend && uv run pytest app/tests/ -k "learner_report or admin_users" -q`
      (or the exact new test module names from tasks 1–4) — confirm green.
- [x] 8.2 `cd frontend && npx tsc --noEmit` — confirm clean across the whole project (report type,
      `ManagedUser` avatar field, PDF rewrite, dashboard changes).
- [ ] 8.3 Manually generate a PDF for a learner with the exact repro shape from the bug report
      (1 login, 0 lessons/exercises, joined ~20 days ago) and confirm: no "Last active: never" vs.
      "Logged in 7/25" contradiction, no bare "PENDING 100%", no bare "0s", avatar or a legible
      fallback (not a lone "D") in the risk card, and "Recent learning activity: None recorded"
      distinct from "Recent account activity: Login".
- [ ] 8.4 Manually generate a PDF for a learner with a real uploaded avatar and confirm both the
      dashboard header and the PDF render the actual photo, not initials. Automated equivalent
      done: uploaded a real PNG to a test learner and confirmed via curl that
      `report.learner.avatar_url` is populated and the URL is fetchable through the frontend's
      `/uploads` proxy with `content-type: image/png` — the exact fetch the PDF's
      `loadAvatarImage()` performs. A literal in-browser visual check of the rendered circular
      photo is still recommended before calling this fully closed.
- [x] 8.5 Update `docs/project-plan.md` per this repo's maintenance rule — flip this item's
      checkbox and status once implementation starts and again once it finishes, in the same
      session, before ending.

## 9. Round 2 — adaptive layout (a learner who never started must never read as "At Risk")

Follow-up from a second manual PDF review: v1 fixed data correctness, but the PDF still read as
"dashboard cards stacked into a PDF" rather than an adaptive report, and the engagement formula
could mislabel a genuinely brand-new/inactive learner as "At Risk". See design.md's "Amendment
(round 2)" section for full rationale.

- [x] 9.1 Add `learning_progress.status: "not_started" | "in_progress"` to `LearningProgress`
      (backend/app/schemas/learner_report.py) — a plain field (not a computed_field, since it
      needs Practice's `exercises_attempted`), set by a new `_learning_status()` helper in
      `learner_report_service.py`.
- [x] 9.2 Extend `Recommendation.action` to `"encourage_start" | "re_engage" | "none"`; rewrite
      `_recommendation()` to check `learning_status == "not_started"` FIRST, before the engagement
      grade — a never-started learner always gets `encourage_start`, never `re_engage`, even when
      the score formula would otherwise land on grade "D".
- [x] 9.3 Add unit tests for `_learning_status`/`_recommendation` (both branches + the "not_started
      overrides a low grade" case) and an integration test for the lapsed-but-previously-progressing
      learner (`in_progress` + grade D → `re_engage`, to prove the override doesn't fire for
      everyone). Update the original bug-repro test's expected `recommendation.action` to
      `encourage_start` (it never started, so this is now the correct classification).
- [x] 9.4 Sync frontend `LearnerReportProgress`/`LearnerReportRecommendation` TS types with the new
      field/literal.
- [x] 9.5 PDF: adaptive status card — `learning_progress.status === "not_started"` renders a
      "LEARNING STATUS — Not Started" card (no score, factual body text) instead of the scored
      "ENGAGEMENT" card.
- [x] 9.6 PDF: move "Recommended [action|next step]" to its own section (title/color keyed off
      `recommendation.action`), no longer embedded only inside the grade-D engagement card.
- [x] 9.7 PDF: promote curriculum's primary metric ("`X / Y lessons`") to a large headline;
      demote percent-complete/remaining-count to a secondary line.
- [x] 9.8 PDF: omit "Top Lessons by Time" entirely when `top_lessons.length === 0` (was rendering
      a header + dead empty-state row, reserving space for nothing).
- [x] 9.9 PDF + dashboard: treat a real measured `0` the same as `null` for
      `total_time_seconds`/`avg_session_seconds` ("Not enough activity"/"Not available", never a
      bare "0s"); show "—" for accuracy when `exercises_attempted === 0` (0% reads as "all wrong",
      not "hasn't tried").
- [x] 9.10 Dashboard: mirror the adaptive status card and the recommendation section (both action
      types, not just `re_engage`) so it never diverges from the PDF again.
- [x] 9.11 Add the four new requirements to `specs/learner-report/spec.md` (not-started overrides
      grade, empty analytics sections are omitted, measured-zero renders as untracked, extend the
      recommendation requirement's scenario) — `openspec validate --strict` clean.
- [x] 9.12 Full backend suite green (1215 passed), `tsc --noEmit` clean, both Docker images
      rebuilt, and the real-avatar pipeline verified end-to-end via curl (upload → `/report`
      exposes `avatar_url` → URL fetchable through the frontend's `/uploads` proxy with the
      correct `image/png` content-type).
