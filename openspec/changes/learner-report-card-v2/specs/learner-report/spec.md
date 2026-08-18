## ADDED Requirements

### Requirement: Canonical learner report endpoint
The system SHALL expose `GET /api/v1/admin/users/{user_id}/report` (admin-only) returning a
single `LearnerReport` composed of `learner`, `account`, `presence`, `engagement`,
`learning_progress`, `practice`, `consistency`, `sessions`, `recent_activity`, and
`recommendation` sections, computed from the existing progress and activity data without
duplicating those queries. Every consumer that needs a grade, an activity summary, or a
"last active" figure for a learner SHALL read it from this endpoint rather than deriving its own.

#### Scenario: Admin fetches a learner's canonical report
- **WHEN** an admin `GET`s `/api/v1/admin/users/{user_id}/report` for a learner with progress and
  activity history
- **THEN** the response includes all named sections, and both the admin dashboard and the
  downloadable PDF render their grade/activity/avatar content from this one response

### Requirement: Account status, presence, and engagement are independently computed
The system SHALL represent account status (enabled/disabled), presence (currently online), and
engagement (a risk grade derived from completion, accuracy, recency, and streak) as three
separate report fields, and SHALL NOT infer, default, or overload one field's value from another.

#### Scenario: Learner is account-active, offline, and at risk
- **GIVEN** a learner whose account is enabled, who has no active session, and whose engagement
  score is low
- **WHEN** the report is generated
- **THEN** `account.status` is `"active"`, `presence.is_online` is `false`, and
  `engagement.grade` reflects the low score — each computed independently, with no field's
  value implied by either of the other two

### Requirement: Recent activity is split into learning activity and account activity
The system SHALL report `recent_activity.learning` and `recent_activity.account` as two separate
lists (lesson completions/exercise attempts vs. login/session events), each rendered as an empty
array — never `null` — when there is no history for that class of activity. Login/session events
SHALL NOT be counted toward learning-progress activity, and lesson/exercise events SHALL NOT be
counted toward account activity.

#### Scenario: Learner has logged in but never started a lesson
- **GIVEN** a learner with one login session and zero lesson or exercise history
- **WHEN** the report is generated
- **THEN** `recent_activity.learning` is `[]` and `recent_activity.account` contains the login
  event, and the rendered report shows "No learning activity recorded" as a statement distinct
  from the account-activity login entry, not a single blended activity line

### Requirement: Engagement verdict text is never contradicted by recent activity data
When the engagement section's verdict describes a gap in activity, the system SHALL name the
class of activity (learning vs. account) the gap refers to, and SHALL NOT present an unqualified
"No activity" claim when `recent_activity.account` contains an event more recent than, or within,
the stated gap.

#### Scenario: Learner has a recent login but no learning history
- **GIVEN** a learner whose only `recent_activity.account` event is a login N days ago and whose
  `learning_progress` and `practice` sections show zero history
- **WHEN** the report is generated
- **THEN** `engagement.verdict` reads a qualified phrase such as "No learning activity in N
  days", not a bare "No activity in N days" that the login entry shown elsewhere in the same
  report would contradict

### Requirement: Avatar renders with an explicit fallback, never a manufactured identity element
The system SHALL render the learner's stored `avatar_url` in both the admin dashboard's learner
header and the generated PDF report when present. When `avatar_url` is absent, the system SHALL
fall back to initials (in the PDF) or the existing generic role icon (on the dashboard) — the
fallback SHALL be visually legible as a placeholder, not presented as if it were a second,
unrelated identity (e.g. a single unexplained letter standing alone inside an unrelated section
such as the engagement/risk display).

#### Scenario: Learner has an uploaded avatar
- **WHEN** `report.learner.avatar_url` is non-null
- **THEN** both the dashboard header and the generated PDF display that image, not initials or a
  generic icon

#### Scenario: Learner has no avatar
- **WHEN** `report.learner.avatar_url` is null
- **THEN** the PDF falls back to initials and the dashboard falls back to its existing generic
  icon, and the engagement/risk section of the PDF contains no separate avatar-like element at all

### Requirement: Curriculum completion is labeled unambiguously
The system SHALL present `learning_progress` as a completed-count / total-count pair, a percent-
completed figure, and a percent- or count-remaining figure. The system SHALL NOT use the label
"Pending" for a remaining-percentage figure, since it is ambiguous with a percent-complete figure
of the same visual weight.

#### Scenario: Learner has completed 0 of 227 lessons
- **WHEN** the report is rendered
- **THEN** it reads "0 / 227 lessons · 0% completed · 227 lessons remaining" (or equivalent
  explicit phrasing), and does not render an unlabeled or ambiguously-labeled percentage such as
  "PENDING 100%"

### Requirement: Untracked session time is distinguished from a measured zero
`sessions.total_time_seconds` and `sessions.avg_session_seconds` SHALL be `null` when
`sessions.login_count` is `0`, and SHALL render as an explicit "not tracked" state rather than a
bare "0s" figure in that case. When `login_count` is greater than zero and a real duration of
zero seconds was measured, the system MAY render `0s`/`0 min` as an actual measured value.

#### Scenario: Learner has never logged in
- **WHEN** `sessions.login_count` is `0`
- **THEN** `sessions.total_time_seconds` and `sessions.avg_session_seconds` are `null`, and the
  PDF/dashboard render a "Not tracked" state rather than "0s"

### Requirement: Recommendation is derived from engagement, independent of the re-engagement email trigger
The system SHALL derive `recommendation.action` (e.g. `"re_engage"`) and a human-readable
`recommendation.reason` from the `engagement` section, and expose both in the report. This SHALL
NOT change who triggers, or how, the existing `POST /admin/users/{user_id}/send-reengagement-email`
endpoint — the recommendation informs an admin viewing the report; it does not replace or
automate that action.

#### Scenario: At-risk learner's report includes a recommendation
- **GIVEN** a learner whose `engagement.grade` is the lowest tier ("At Risk") AND who has made
  real progress in the past (`learning_progress.status` is `"in_progress"`)
- **WHEN** the report is generated
- **THEN** `recommendation.action` is `"re_engage"` with a non-empty `reason`, and the existing
  manual "Send come back email" action remains admin-triggered and unaffected by this field

### Requirement: A never-started learner is a distinct, factual state — never a computed grade
The system SHALL expose `learning_progress.status` as `"not_started"` when
`lessons_completed == 0 AND exercises_attempted == 0`, and `"in_progress"` otherwise, computed
independently of the engagement grade/score. `recommendation` SHALL check `learning_progress.status`
BEFORE the engagement grade: a `"not_started"` learner SHALL always receive
`recommendation.action == "encourage_start"` with factual copy (e.g. "no learning activity has
been recorded yet"), even when the engagement formula's score would otherwise classify them as
the lowest tier ("At Risk"/`re_engage`). The PDF and dashboard SHALL render a distinct "Learning
Status" presentation (not the scored "Engagement" grade/headline) whenever
`learning_progress.status == "not_started"`.

#### Scenario: A learner who logged in once but never opened a lesson
- **GIVEN** a learner who joined more than 3 days ago, has one login session, and has zero lesson
  completions and zero exercise attempts
- **WHEN** the report is generated
- **THEN** `learning_progress.status` is `"not_started"`, `recommendation.action` is
  `"encourage_start"` (never `"re_engage"`) regardless of what the engagement score computes to,
  and the rendered report shows a factual "Not Started" status rather than a scored "At Risk"
  grade — because a never-started learner and a lapsed one are different facts and must not share
  one presentation

### Requirement: An analytics section with no data to show is omitted, not rendered empty
A section that exists purely to rank or surface records (e.g. "Top Lessons by Time") SHALL be
omitted entirely from the PDF when it has zero records, rather than rendering its header and an
empty-state row. This is distinct from the learning/account activity feeds, whose absence IS
meaningful and MUST still render an explicit empty-state message (per the recent-activity
requirement above) — the distinguishing test is whether the section's own absence needs
explaining to the reader.

#### Scenario: A learner with no lesson-time records
- **GIVEN** a learner with an empty `top_lessons` list
- **WHEN** the PDF is rendered
- **THEN** no "Top Lessons by Time" header or empty-state row appears anywhere in the document

### Requirement: A real but negligible measured value renders the same as untracked
The PDF and dashboard SHALL render the same "not enough activity to report" presentation for
`sessions.total_time_seconds`/`sessions.avg_session_seconds` whether the value is `null` (never
tracked) or a real, measured `0` — never a bare "0s" in either case. A human reading the report
cannot distinguish "never measured" from "measured as zero" as meaningfully different facts, and
both must not look like a broken metric.

#### Scenario: A learner who logged in but generated no measurable session time
- **GIVEN** `sessions.login_count` is `1` and `sessions.total_time_seconds` is `0`
- **WHEN** the report is rendered
- **THEN** "Time on platform" reads a phrase such as "Not enough activity", never "0s"
