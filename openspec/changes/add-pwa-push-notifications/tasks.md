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

- [~] 5.1 Generate a real VAPID keypair locally, set in `.env`, confirm subscribing from the
      browser and triggering a follow produces both an in-app notification and an OS push.
      PARTIAL (2026-07-17): a real VAPID keypair WAS generated (`py_vapid`) and injected into
      the running backend — `GET /push/vapid-public-key` returns it and the `/profile` toggle
      renders. The server-side send path was exercised end-to-end (task 5.3): a follow triggered
      `notify_follow` → `push_service.send_to_user` → `pywebpush`. The remaining gap is the
      actual browser `pushManager.subscribe()` grant + on-screen OS notification, which headless
      Chromium refuses ("permission denied" even with notifications granted) — needs a real
      browser session. Also: the generated keypair must still be pasted into `.env` by the user
      (the harness could not write the git-ignored `.env`); see the PR description.
- [x] 5.2 Confirm push delivery silently no-ops when `VAPID_PUBLIC_KEY` is unset — verified:
      `GET /push/vapid-public-key` returns an empty string with VAPID unset in this environment,
      and `push_service.send_to_user` logs instead of raising in that branch (by inspection;
      not exercised via an actual follow/achievement request this pass).
- [x] 5.3 Confirm an expired/invalid subscription is deleted after a failed send. Verified
      2026-07-17: with real VAPID keys configured, stored a subscription pointing at a dead FCM
      endpoint (valid P-256 keys so `pywebpush` could encrypt), triggered a follow → the send
      got a 404 from FCM and the `push_subscriptions` row was deleted (`select count(*)` where
      endpoint like the dead one → 0).
- [ ] 5.4 Confirm clicking a delivered notification focuses an already-open tab, or opens a new
      one if none is open. NOT verified — needs a real push delivery + browser session (headless
      Chromium won't grant `pushManager.subscribe`); logged as remaining manual device QA in
      `docs/features/pwa.md`.
