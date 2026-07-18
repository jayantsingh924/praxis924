## Context

Presence and follow are both already built:
- Presence: `UserSession` (`backend/app/models/activity.py`) records `login_at`,
  `last_seen_at`, `ended_at`, `active_seconds`; the frontend heartbeats via
  `activity-service.ts` from `(dashboard)/layout.tsx` on an interval. Online-ness for one
  user is computed inline in `admin_users.py:167-218` (`_ONLINE_WINDOW_SECONDS = 90`,
  `is_online = ended_at is None and (now - last_seen_at).total_seconds() < 90`), but only
  as a per-session field inside the single-user `/admin/users/{user_id}/activity` payload.
- Follow: `UserFollow` (`backend/app/models/follow.py`), `follow_repository`, and the
  learner-facing `social.py` router already cover search/follow/unfollow/followers/
  following/peer progress/achievements, consumed by `(dashboard)/people/*`.

This change adds two thin layers on top without touching either foundation: (1) surface
existing per-user online logic in bulk for the admin list, (2) react to the existing
follow event with a notification and expose a feed built from existing progress data.

## Goals / Non-Goals

**Goals:**
- Admin user list shows online/offline per row and can filter to online-only, using the
  same 90s-heartbeat definition already established in `admin_users.py`.
- A learner is notified when someone follows them, and can see a feed of what people they
  follow have recently completed.

**Non-Goals:**
- No changes to heartbeat frequency, session model, or the online-window constant.
- No changes to follow/unfollow/followers/following semantics or endpoints.
- No push/email/websocket delivery for notifications — in-app, poll-on-load list only
  (matches this repo's REST-only, no-websocket convention).
- No notification types beyond "new follower" in this change (extensible later).
- No new activity-tracking table for the feed — it's a read-shaped query over existing
  `LessonProgress`/`ExerciseAttempt`, not a stored event log.

## Decisions

**1. Compute bulk online status with a subquery join, not N+1 lookups.**
`user_repository.list_users` gains an optional `is_online` filter and the list query joins
against the latest `UserSession` per user (`MAX(last_seen_at)` grouped by `user_id`, session
`ended_at IS NULL`) rather than calling the per-user activity computation in a loop. This
keeps the paginated list endpoint at one query. Alternative considered: reuse
`/{user_id}/activity` in a loop from the frontend — rejected, N+1 network calls for a list
page.

**2. Reuse `_ONLINE_WINDOW_SECONDS` — move it to a shared location.**
The 90s constant currently lives in `admin_users.py`. Move it to `app/models/activity.py`
(or a small `app/core/constants.py` if that pattern already exists) so both the existing
per-user endpoint and the new bulk field use one definition. Avoids the two views of
"online" silently drifting apart.

**3. `Notification` is a flat, polymorphic-by-type table, not per-type tables.**
Columns: `id, user_id (recipient), actor_id (nullable), type (str, e.g. "follow"),
payload (JSON, small), read_at (nullable), created_at`. One table serves "new follower" now
and future types later without a migration. Alternative considered: a dedicated
`FollowNotification` table — rejected as it doesn't generalize and this repo already avoids
speculative abstraction, but a flat `type` + `payload` table is the minimum needed to avoid
a schema change for the next notification type.

**4. Notification created synchronously in the `follow_user` request, not via an event bus.**
`social.py`'s `follow_user` handler calls `notification_service.notify_follow(db, actor=
current_user, recipient_id=user_id)` right after `follow_repository.follow(...)`, same
pattern as the existing `achievement_service.sync_achievements` call on the next line. No
message queue — this repo has no event infra and the write is cheap.

**5. Feed endpoint queries progress tables filtered by `following_ids`, capped and paginated.**
New `GET /social/feed` (in `social.py`, alongside the existing follow endpoints) reuses
`follow_repository.following_ids(db, current_user.id)` then unions recent
`LessonProgress` (completed) and `ExerciseAttempt` (passed) rows for those user IDs, sorted
by timestamp desc, capped (e.g. limit 30, no offset pagination in v1 — matches "simple" from
the proposal). If the caller follows no one, returns an empty list, not an error.

## Risks / Trade-offs

- [Risk] Moving `_ONLINE_WINDOW_SECONDS` touches an existing working endpoint.
  → Mitigation: pure constant relocation + import change, no logic change; covered by
  existing tests for `/admin/users/{user_id}/activity` plus a new test for the bulk field.
- [Risk] Bulk online join adds cost to the admin list query on large user tables.
  → Mitigation: user table is admin-scoped and small for this product; join is on an
  indexed `user_id` FK, acceptable at current/expected scale. Revisit if the users table
  grows into the tens of thousands.
- [Risk] Feed query does a `UNION`-style read across two progress tables on every load.
  → Mitigation: capped `LIMIT`, indexed on `user_id`; acceptable for an MVP feed with no
  caching. Add caching later only if it's actually slow.
- [Trade-off] No websocket/live push for notifications means the bell only updates on
  page load/poll, not instantly. Accepted per Non-Goals — consistent with the rest of the
  app's REST-only pattern.

## Migration Plan

1. Add `Notification` model → new table via `create_all` (no Alembic needed, it's a new
   table per this repo's hybrid rule) + import it in `main.py`.
2. Relocate `_ONLINE_WINDOW_SECONDS`, add bulk online join to `user_repository.list_users`
   and `is_online` to `AdminUserOut`/list filter — backward compatible additive schema field.
3. Wire `notification_service.notify_follow` into `social.py:follow_user`.
4. Add `GET /social/feed` and `GET/PATCH /notifications` endpoints.
5. Frontend: online badge/filter on `admin/users/page.tsx`; notification bell + feed
   section on the learner dashboard side.
Rollback: each step is additive (new table, new field, new endpoints) — safe to revert any
single commit without touching existing data.

## Open Questions

- Should marking a notification read happen individually (`PATCH /notifications/{id}`) or
  bulk ("mark all read")? Default to supporting both, bulk as primary since v1 has one
  notification type.
