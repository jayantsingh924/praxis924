## Why

Admins currently have no way to see which users are online right now — the only presence
data (`UserSession`/heartbeat, already built) is exposed per-user via
`GET /admin/users/{user_id}/activity`, one click at a time. Separately, the learner follow
system (follow/unfollow, followers/following, peer progress) already ships in
`social.py` / the `/people` pages, but following someone is a silent, dead-end action: the
follower gets no notification and never sees what people they follow are actually doing.
This change closes both gaps without re-building the presence or follow foundations that
already exist.

## What Changes

- Add a bulk "who's online" capability for admins: extend the admin user list
  (`GET /admin/users`) to include each user's online/offline status (derived from the
  existing `UserSession` heartbeat data, same 90s window already used in
  `admin_users.py:167`), plus an `is_online` filter query param. Add the online/offline
  badge and an "online only" toggle to `frontend/src/app/admin/users/page.tsx`.
- Add a `Notification` model + endpoints: create one notification when a learner follows
  another learner (reusing the existing follow event in `social.py`), list/mark-read
  endpoints, and a bell/indicator in the dashboard shell.
- Add a simple activity feed for learners: a `GET /social/feed` endpoint that returns
  recent activity (lesson completions, challenge passes) from the users the current
  learner follows, reusing existing `LessonProgress`/`ExerciseAttempt` data — no new
  activity-tracking table. Render it as a feed section on an existing dashboard-area page.
- No changes to the existing presence heartbeat mechanism or the existing follow/unfollow/
  followers/following endpoints — both are reused as-is.

## Capabilities

### New Capabilities
- `admin-presence`: admin-facing bulk online/offline visibility over all users, backed by
  existing heartbeat/session data.
- `social-notifications`: notifications generated on follow events, plus a followed-users
  activity feed for learners.

### Modified Capabilities
(none — no existing spec's requirements change; `admin-content`/`progress` behavior is
only read from, not altered)

## Impact

- Backend: `admin_users.py` (list endpoint + schema), `schemas/user.py`
  (`AdminUserOut`/`UserListResponse`), new `models/notification.py`,
  `repositories/notification_repository.py`, `schemas/notification.py`, new router
  (`api/v1/notifications.py`) or extension of `social.py` for the feed endpoint,
  `social.py` (emit notification on follow).
- Frontend: `admin-users-service.ts` + `admin/users/page.tsx` (online badge/filter), new
  `notification-service.ts` + a notifications UI element in the dashboard layout, a feed
  section/page under `(dashboard)/`.
- DB: new `notifications` table (created via `create_all`, no Alembic needed since it's a
  new table, not an ALTER — per this repo's hybrid schema-change rule).
