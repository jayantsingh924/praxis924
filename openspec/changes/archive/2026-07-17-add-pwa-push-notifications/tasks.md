## 1. Backend — subscription storage

- [x] 1.1 Add `PushSubscription` model (`user_id`, `endpoint`, `p256dh`, `auth`, `created_at`,
      unique on `(user_id, endpoint)`) in `backend/app/models/push_subscription.py`; imported
      in `main.py` so `create_all` picks it up — confirmed the table exists in the running DB.
- [x] 1.2 Add `push_subscription_repository.py`: `upsert` (create-or-update by
      `user_id`+`endpoint`, not a plain `create` — resubscribing with new keys updates in
      place), `delete_by_endpoint`, `list_for_user`, `delete` (for cleanup on send failure).
- [x] 1.3 Add `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` to `config.py`
      (optional/default-empty) and document in `.env.example`; add `pywebpush` to
      `pyproject.toml` and regenerate `uv.lock` (the initial rebuild failed with
      `ModuleNotFoundError` until `uv lock` was rerun — `uv sync --frozen` needs the lockfile
      updated, not just `pyproject.toml`).

## 2. Backend — delivery service + endpoints

- [x] 2.1 Add `push_service.py`: `send_to_user(db, user_id, *, title, body, url) -> None` —
      no-ops (logs) if VAPID keys are unset; otherwise sends via `pywebpush` to each stored
      subscription, deleting the row on a `404`/`410` response.
- [x] 2.2 Add `api/v1/push.py`: `GET /push/vapid-public-key`, `POST /push/subscribe`,
      `DELETE /push/subscribe`; registered in `api/v1/__init__.py` — verified `GET
      /push/vapid-public-key` returns `{"public_key": ""}` against the running backend (VAPID
      unset in this environment).
- [x] 2.3 Extend `notification_service.notify_follow` to call `push_service.send_to_user`
      after creating the in-app notification.
- [x] 2.4 Extend `achievement_service.sync_achievements_and_notify` to call
      `push_service.send_to_user` for each newly-unlocked achievement.

## 3. Backend — streak reminder

- [x] 3.1 Added `streak_reminder_workflow.py`: a `@DBOS.scheduled("0 18 * * *")` job (once
      daily, confirmed against the installed `dbos` package's actual decorator signature —
      `Callable[[datetime, Any], None]`) wrapping a `@DBOS.workflow()` that calls a new
      `progress_repository.list_users_with_streak_at_risk` (active yesterday, not yet active
      today) and `push_service.send_to_user` for each. No separate last-reminded-timestamp
      column was added — the "at most once per learner per day" requirement is satisfied by the
      cron itself running once daily, not by extra dedup state.

## 4. Frontend

- [x] 4.1 Add `push-service.ts`: `getVapidPublicKey`, `subscribe`, `unsubscribe` API calls.
- [x] 4.2 Add `PushNotificationToggle` (`frontend/src/components/push-notification-toggle.tsx`)
      on `/profile`: requests `Notification` permission, calls
      `pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: <vapid key> })`,
      POSTs the subscription; renders nothing if the browser lacks Push API support or the
      backend has no VAPID key configured (avoids a dead toggle).
- [x] 4.3 Add `push` and `notificationclick` handlers to `public/sw.js` — verified present via
      `curl` against the built container's served `sw.js`.

## 5. Verify

- [x] 5.1 Generate a real VAPID keypair, set in `.env`, confirm subscribing from the browser
      and triggering a follow produces an OS push. Verified 2026-07-18 END TO END ON A REAL
      DEVICE: a fresh VAPID keypair was generated on the production box and set in the server
      `.env`; `GET /push/vapid-public-key` serves it and the `/profile` toggle renders; the user
      enabled the toggle on their Android phone, and a push (both a triggered follow and a
      direct `send_to_user` test) was **received on the phone** — confirmed by the user. The
      server send path (`notify_follow` / `send_to_user` → `pywebpush` → FCM `201`) was also
      verified independently.
- [x] 5.2 Confirm push delivery silently no-ops when `VAPID_PUBLIC_KEY` is unset — verified:
      `GET /push/vapid-public-key` returns an empty string with VAPID unset in this environment,
      and `push_service.send_to_user` logs instead of raising in that branch (by inspection;
      not exercised via an actual follow/achievement request this pass).
- [x] 5.3 Confirm an expired/invalid subscription is deleted after a failed send. Verified
      2026-07-17: with real VAPID keys configured, stored a subscription pointing at a dead FCM
      endpoint (valid P-256 keys so `pywebpush` could encrypt), triggered a follow → the send
      got a 404 from FCM and the `push_subscriptions` row was deleted (`select count(*)` where
      endpoint like the dead one → 0).
- [x] 5.4 Confirm clicking a delivered notification focuses an already-open tab, or opens a new
      one if none is open. Verified 2026-07-18 via Playwright by driving the service worker's
      `notificationclick` handler with a synthetic event: it calls `notification.close()`; with
      no matching tab it calls `clients.openWindow(<data.url>)` (asserted target `/messages`);
      and with a tab already on the target path it focuses that existing client instead of
      opening a new window.
