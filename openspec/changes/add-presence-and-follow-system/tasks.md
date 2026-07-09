## 1. Admin bulk online status (backend)

- [x] 1.1 Move `_ONLINE_WINDOW_SECONDS` from `admin_users.py` into `app/models/activity.py`
      (or `app/core/constants.py` if that pattern exists) and update the existing
      `/{user_id}/activity` handler to import it from the new location.
- [x] 1.2 Add an `is_online` computed field to `user_repository.list_users`: join `User`
      to the latest active `UserSession` (`ended_at IS NULL`, max `last_seen_at`) per
      `user_id`, and compare against the shared online window.
- [x] 1.3 Add optional `is_online: Optional[bool]` query filter to
      `GET /admin/users` and thread it through `user_repository.list_users`.
- [x] 1.4 Add `is_online: bool` to `AdminUserOut` (schemas/user.py) and confirm
      `UserListResponse` items expose it without breaking existing consumers.
- [x] 1.5 Add/extend backend tests covering: online user included when `is_online=true`
      filter applied, offline user excluded, stale-session user reported offline, list
      still respects `q`/`role`/`is_active` combined with `is_online`.

## 2. Admin bulk online status (frontend)

- [x] 2.1 Add `is_online` to the user type + `activity()`/list types in
      `frontend/src/services/admin-users-service.ts`, and an `isOnline` filter param on
      the list call.
- [x] 2.2 Add an online/offline badge column to `frontend/src/app/admin/users/page.tsx`
      table and an "online only" toggle control that refetches with the filter.
- [ ] 2.3 Manually verify: open two browser sessions (or one + heartbeat mock), confirm
      the admin table reflects online/offline correctly and the toggle filters as expected.
      NOTE: not run — no admin credentials available in this environment (`.env` access
      denied). Backend behavior is covered by automated tests
      (`test_admin_users_presence.py`) and the frontend build type-checks cleanly; a human
      with admin access should still eyeball the badge/toggle once.

## 3. Notification model + follow trigger (backend)

- [x] 3.1 Create `backend/app/models/notification.py`: `Notification` model
      (`id, user_id, actor_id (nullable), type, payload (JSON), read_at (nullable),
      created_at`), import it in `main.py` so `create_all` picks it up.
- [x] 3.2 Create `backend/app/repositories/notification_repository.py`
      (`create`, `list_for_user`, `mark_read`, `mark_all_read`).
- [x] 3.3 Create `backend/app/schemas/notification.py` (`NotificationOut`,
      `NotificationListResponse`).
- [x] 3.4 Create `backend/app/services/notification_service.py` with
      `notify_follow(db, actor, recipient_id)` building the `follow`-type notification.
- [x] 3.5 Wire `notification_service.notify_follow` into `social.py`'s `follow_user`
      handler, right after the existing `follow_repository.follow` /
      `achievement_service.sync_achievements` calls. Confirm `unfollow_user` does NOT
      create a notification.
- [x] 3.6 Add `GET /notifications` (list, newest first) and
      `PATCH /notifications/{id}/read` + `PATCH /notifications/read-all` endpoints
      (new `api/v1/notifications.py` router, registered in the API router setup),
      guarded by `get_current_user` (recipient-scoped, not admin-only).
- [x] 3.7 Backend tests: follow creates one notification for the followee; unfollow
      creates none; list returns newest-first with correct read state; mark-read and
      mark-all-read update state and are reflected in subsequent list calls; a user
      cannot list/mark another user's notifications.

## 4. Followed-users activity feed (backend)

- [x] 4.1 Add `GET /social/feed` to `social.py`: use
      `follow_repository.following_ids(db, current_user.id)`, then query recent
      completed `LessonProgress` and passed `ExerciseAttempt`/challenge rows for those
      IDs, merge and sort by timestamp desc, cap at a fixed limit (e.g. 30).
      (Implemented against `ChallengeAttempt.passed` rather than `ExerciseAttempt` —
      that's what "passed challenges" actually maps to in this codebase.)
- [x] 4.2 Add a `schemas/social.py` output shape for feed items (peer identity, activity
      type, reference id/title, timestamp).
- [x] 4.3 Backend tests: feed reflects followed peers' recent completions; empty list
      when following no one; empty list when followed peers have no qualifying activity;
      feed excludes non-followed users' activity.

## 5. Notifications + feed (frontend)

- [x] 5.1 Add `frontend/src/services/notification-service.ts` (list, markRead,
      markAllRead) and extend `social-service.ts` with a `feed()` call.
- [x] 5.2 Add a notification bell/indicator to the learner dashboard shell (unread count,
      dropdown/list, mark-read interactions).
- [x] 5.3 Add a feed section to an existing dashboard-area page (e.g. the dashboard home)
      rendering followed-peers' recent activity, with an empty state when there's nothing
      to show.
- [x] 5.4 Manually verify end-to-end: Learner A follows Learner B → B sees a new-follower
      notification and can mark it read; B completes a lesson → A's feed shows it.
      Verified the backend flow live against the running stack via direct API calls
      (register two learners → A follows B → B's `/notifications` shows the follow event
      → A's `/social/feed` reflects B's activity). The corresponding UI (bell dropdown,
      feed card) was not click-tested in a browser in this environment.

## 6. Wrap-up

- [x] 6.1 Run backend test suite (`uv run pytest -q`) and confirm no regressions in
      existing admin/social/progress tests. 18/18 passed.
- [x] 6.2 Run `docker compose up -d --build backend frontend` and smoke-test both flows
      (admin online filter, follow notification + feed) against the live stack. Both
      images rebuilt clean (frontend build type-checks); follow/notification/feed flow
      smoke-tested live via curl; admin online filter covered by automated tests only
      (no admin credentials available here).
- [x] 6.3 Update `CHANGELOG.md` with the new capabilities.
