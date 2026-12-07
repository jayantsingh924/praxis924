## Why

The admin-facing learner report (dashboard tiles + downloadable PDF) is not trustworthy: the
PDF's "At Risk" engagement grade is computed in exactly one place (`computeRating()` inside the
client-side jsPDF builder) and is invisible everywhere else, so the dashboard and the PDF answer
"is this learner at risk?" and "when were they last active?" differently for the same learner —
e.g. the dashboard shows "Last active: never" while the PDF, for the same account, shows both
"Logged in 7/25/2026" and "No activity in 20 days" side by side. The report also drops the
learner's real avatar (already stored on the user record) in favor of initials on both surfaces,
mislabels 0%-complete curriculum as "PENDING 100%", and renders `0s` for untracked time. Fixing
this requires one canonical, server-computed report model that every consumer reads from — not
another round of PDF template patches.

## What Changes

- Introduce a canonical `LearnerReport` data model, assembled once server-side, that separates
  four previously-conflated concepts: **account status** (enabled/disabled), **presence**
  (online now), **engagement** (risk grade/score), and **learning progress** (curriculum
  completion, practice, consistency) — plus **recent activity**, split into *learning* activity
  (lesson/exercise events) and *account* activity (login/session events), which must never be
  silently merged into one "last active" figure again.
- Move the engagement/risk grade (today: `computeRating()`, frontend-only, PDF-only) server-side,
  formalizing its existing weighting (completion 40% / accuracy 30% / recency 20% / streak 10%)
  as a named, documented calculation reused by every consumer.
- Add `GET /api/v1/admin/users/{user_id}/report` returning the canonical `LearnerReport`, built
  from existing `progress_repository.summary()` and `/activity` totals rather than duplicating
  those queries.
- Surface engagement/risk on the admin learner-detail dashboard itself (today only visible after
  downloading a PDF).
- Rewrite the PDF generator to render from `LearnerReport` instead of independently recomputing
  a grade from raw `progress`/`activity` payloads.
- Thread the learner's real `avatar_url` (already on the user record, already used by the
  learner's own profile page) through to both the dashboard header and the PDF; initials render
  only as a fallback when no photo exists.
- Fix presentation defects driven by the same underlying data confusion: no more "PENDING 100%"
  for 0%-complete curriculum (render as "X / Y lessons · Z% completed · N remaining"); no more
  bare `0s` for untracked time (distinguish "not tracked" from a real zero); recent-activity
  section explicitly separates learning events from account events instead of blending them.
- Make the canonical engagement/risk data available to the existing re-engagement email flow
  (`POST /admin/users/{user_id}/send-reengagement-email`) so a future personalization pass has
  something to read — this proposal does not change who triggers the email or its copy.

## Capabilities

### New Capabilities
- `learner-report`: the canonical `LearnerReport` data model, the engagement/risk grading
  calculation, the `GET /admin/users/{user_id}/report` endpoint, and the contract that both the
  admin dashboard and the PDF export must render from this one source.

### Modified Capabilities
- `activity-tracking`: the "Admin per-learner activity report" requirement's scenario currently
  states "the frontend can export the report as a PDF client-side" as an implementation-agnostic
  aside — this is tightened to require that the PDF (and any future consumer) render from the
  canonical `LearnerReport` (new `learner-report` capability) rather than deriving a grade or a
  merged "last activity" figure ad hoc from the raw `/activity` totals.

## Impact

- **Backend**: new `LearnerReport` Pydantic schema (`schemas/user.py` or a new
  `schemas/learner_report.py`); new service function (e.g.
  `services/learner_report_service.py`) formalizing the engagement grade and the
  account-activity/learning-activity split; new route in `api/v1/admin_users.py`
  (`GET /{user_id}/report`); reuses `progress_repository.summary()` and the existing
  `/activity` session/lesson-time aggregation — no new tables, no migration.
- **Frontend**: `admin-users-service.ts` gains a `report()` call and a `LearnerReport` type
  (including `avatar_url`, currently missing from `ManagedUser`); `admin/users/[userId]/page.tsx`
  gains an on-screen engagement/risk display and a real avatar in the header;
  `domains/identity/lib/user-activity-report.ts` is rewritten to render from the fetched `LearnerReport` instead
  of independently calling `computeRating()`.
- **Explicitly untouched**: the PWA streak-lapse "at risk" push-reminder feature
  (`progress_repository.list_users_with_streak_at_risk`, `streak_reminder_workflow.py`) is a
  separate concept with separate thresholds and is not touched or renamed by this change; the
  re-engagement email's trigger (admin-clicked) and copy are not changed, only given access to
  the canonical engagement data.
