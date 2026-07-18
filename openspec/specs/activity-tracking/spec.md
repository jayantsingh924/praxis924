# activity-tracking Specification

## Purpose
TBD - created by archiving change document-social-achievements-activity. Update Purpose after archive.
## Requirements
### Requirement: Session created on login
The system SHALL create a `user_sessions` row on every successful login, capturing
`login_at`, `last_seen_at` (initialized equal to `login_at`), `ip_address` (preferring
`x-real-ip`/`x-forwarded-for` headers, falling back to the request's client host), and
`user_agent` (truncated to 512 characters), and SHALL return the new session's id as
`session_id` in the token response.

#### Scenario: Login creates a session and returns its id
- **GIVEN** valid login credentials
- **WHEN** the client `POST`s to `/api/v1/auth/token`
- **THEN** a `user_sessions` row is created with `login_at` = now, `last_seen_at` = now,
  and the captured `ip_address`/`user_agent`, and the token response includes `session_id`

### Requirement: Heartbeat accumulates capped elapsed time
The system SHALL expose `POST /api/v1/activity/heartbeat` accepting `{session_id, lesson_id?}`
that, for a session owned by the caller and not yet ended, computes
`elapsed = min(now - last_seen_at, 120 seconds)`, updates `last_seen_at` to now, adds `elapsed`
to the session's `active_seconds` counter, and — when `lesson_id` is provided — upserts a
`lesson_time_spent` row for `(user_id, lesson_id)` adding `elapsed` to `total_seconds` and
setting `last_heartbeat_at`. It SHALL return `{ok: false}` without side effects when the
session does not exist, does not belong to the caller, or has already ended.

`active_seconds` (added via migration `0004_session_active_seconds`) exists because deriving a
session's active duration as `last_seen_at - login_at` would silently include idle/backgrounded
gaps whenever a later heartbeat simply advances `last_seen_at` to "now" — accumulating the same
capped per-heartbeat elapsed time instead reflects genuinely active time.

#### Scenario: Heartbeat within the cap accumulates the actual elapsed time
- **GIVEN** an open session whose `last_seen_at` was 30 seconds ago
- **WHEN** the client `POST`s a heartbeat with that `session_id` and a `lesson_id`
- **THEN** the session's `active_seconds` increases by 30, `lesson_time_spent.total_seconds`
  for that `(user, lesson)` increases by 30, and `last_seen_at`/`last_heartbeat_at` are
  updated to now

#### Scenario: A suspended tab does not inflate tracked time
- **GIVEN** an open session whose `last_seen_at` was 10 minutes ago (tab was backgrounded)
- **WHEN** a heartbeat is sent
- **THEN** at most 120 seconds is credited to both the session's `active_seconds` and
  `lesson_time_spent.total_seconds`, not the full 10 minutes

#### Scenario: Heartbeat against an unknown or ended session is a no-op
- **GIVEN** a `session_id` that does not exist, belongs to another user, or has `ended_at` set
- **WHEN** a heartbeat is sent for it
- **THEN** the endpoint returns `{ok: false}` and makes no changes to `user_sessions` or
  `lesson_time_spent`

### Requirement: Explicit session end
The system SHALL expose `POST /api/v1/activity/session/end` accepting `{session_id}` that
sets `ended_at` and `last_seen_at` to the current time for a session owned by the caller that
has not already ended, returning `{ok: false}` if the session is missing, not owned by the
caller, or already ended.

#### Scenario: Ending an active session stamps ended_at
- **GIVEN** an open session belonging to the caller
- **WHEN** they `POST /api/v1/activity/session/end` with that `session_id`
- **THEN** `ended_at` and `last_seen_at` are set to the current time and the response is
  `{ok: true}`

### Requirement: Admin per-learner activity report
The system SHALL expose `GET /api/v1/admin/users/{user_id}/activity` (admin-only) returning:
up to the 50 most recent `user_sessions` for that user (with `duration_seconds` sourced from
`active_seconds`, and `is_online` true when the session is unended and `last_seen_at` is within
90 seconds of now); up to the 50 lesson entries with the most `lesson_time_spent`; a merged,
reverse-chronological timeline (capped at 100 events) of logins, logouts, lesson completions,
and exercise attempts; and rollup totals (`session_count`, `total_login_seconds` summed over
ALL sessions — not just the capped 50 shown — `avg_session_seconds`, `last_login_at`,
`total_lesson_seconds`).

#### Scenario: Admin views a learner's activity report
- **GIVEN** an admin and a target user with session, lesson-time, completion, and attempt history
- **WHEN** the admin `GET`s `/api/v1/admin/users/{user_id}/activity`
- **THEN** the response includes capped `sessions`/`lesson_time`/`timeline` lists plus totals
  computed over the user's full history, and the frontend can export the report as a PDF
  client-side

### Requirement: Bulk online status in admin user list
The admin user list endpoint SHALL report each returned user's online/offline status,
derived from that user's most recent active `UserSession` heartbeat, using the same
online-window definition as the per-user activity report above (a single shared constant,
not a second copy).

#### Scenario: User with a recent heartbeat is online
- **WHEN** an admin requests the user list and a user has an active session
  (`ended_at IS NULL`) whose `last_seen_at` is within the online window
- **THEN** that user's list entry has `is_online: true`

#### Scenario: User with a stale or no session is offline
- **WHEN** an admin requests the user list and a user has no active session, or their
  active session's `last_seen_at` is older than the online window
- **THEN** that user's list entry has `is_online: false`

### Requirement: Filter user list to online-only
The admin user list endpoint SHALL accept an optional `is_online` filter that restricts
results to users matching that online status, composable with the existing `q`, `role`,
and `is_active` filters.

#### Scenario: Admin filters to online users only
- **WHEN** an admin requests the user list with `is_online=true`
- **THEN** only users currently online are returned, still respecting pagination and any
  other filters supplied

### Requirement: Admin UI shows online status
The admin user management page SHALL display an online/offline indicator per user row and
SHALL provide a control to filter the table to online users only.

#### Scenario: Admin views the user table
- **WHEN** an admin opens the user management page
- **THEN** each row shows an online or offline badge consistent with the backend's
  `is_online` field, and toggling the "online only" control refetches the list filtered
  accordingly

### Requirement: Frontend fire-and-forget activity calls
The frontend SHALL call the heartbeat and session-end endpoints as fire-and-forget requests
(errors swallowed, not surfaced to the user) so that activity tracking never blocks or breaks
the learner's session.

#### Scenario: A failed heartbeat does not disrupt the learner
- **GIVEN** the heartbeat request fails (network error or non-2xx response)
- **WHEN** `activity-service.ts` sends the heartbeat
- **THEN** the error is caught and discarded, with no error surfaced in the UI

