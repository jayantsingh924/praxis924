## Why

Praxis924 already creates in-app `Notification` rows for events like a new follower or an
achievement unlock (`notification_service.notify_follow`,
`achievement_service.sync_achievements_and_notify`), but a learner only sees these if they
happen to open the app. Now that the app is installable as a PWA (`add-pwa-support`), those
same trigger points can also push a real OS-level notification (streak reminder, new follower,
achievement unlocked) so learners come back without needing to already have a tab open — the
single biggest lever for re-engagement this app can add cheaply on top of infrastructure that
already exists.

## What Changes

- Add Web Push subscription storage: a new `push_subscriptions` table
  (`user_id`, `endpoint`, `p256dh`, `auth`, `created_at`), one row per browser/device a user has
  opted into push on.
- Add VAPID key configuration (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`) and a
  `push_service.py` using `pywebpush` to deliver a push message to all of a user's stored
  subscriptions, with the same silent-skip dev-fallback pattern already used for SMTP/LLM
  providers when keys are unset.
- Add `POST /api/v1/push/subscribe`, `DELETE /api/v1/push/subscribe`, and
  `GET /api/v1/push/vapid-public-key` endpoints.
- Extend `notification_service.notify_follow` and `achievement_service.sync_achievements_and_notify`
  to also call `push_service.send_to_user(...)` after creating the in-app `Notification` row —
  same trigger points, an additional delivery channel.
- Add a new streak-reminder trigger: a scheduled check (reusing the existing DBOS
  durable-workflow infrastructure already used for lesson generation) that pushes a reminder to
  learners whose `streak_days` is about to lapse.
- Frontend: request `Notification` permission and call `pushManager.subscribe(...)` with the
  VAPID public key from a new opt-in control (e.g. in `/profile` settings), POST the
  subscription to the backend; add `push` and `notificationclick` handlers to `public/sw.js`
  (the existing service worker from `add-pwa-support`) to display incoming pushes and focus/open
  the app on click.

## Capabilities

### New Capabilities
- `push-notifications`: subscription storage, VAPID-based delivery, and the service-worker
  `push`/`notificationclick` handling.

### Modified Capabilities
- `pwa`: the existing service worker (`public/sw.js`) gains `push` and `notificationclick`
  event handlers.

## Impact

- Backend: new `backend/app/models/push_subscription.py`; new
  `backend/app/repositories/push_subscription_repository.py`; new
  `backend/app/services/push_service.py`; new `backend/app/api/v1/push.py`; modifies
  `notification_service.py` and `achievement_service.py` to also call push delivery; adds
  `pywebpush` to `pyproject.toml`; adds `VAPID_PUBLIC_KEY`/`VAPID_PRIVATE_KEY`/`VAPID_SUBJECT`
  to `config.py`/`.env.example`.
- Database: new table `push_subscriptions`, created via `create_all` (new table, per the
  hybrid schema-change rule in `CLAUDE.md`).
- Frontend: modifies `public/sw.js`; new opt-in control (likely in `/profile`); new
  `push-service.ts` for subscribe/unsubscribe API calls.
- No breaking changes; push delivery silently no-ops (matching the SMTP/LLM dev-fallback
  pattern) when VAPID keys are unset, so this is safe to ship without production keys
  configured yet.
