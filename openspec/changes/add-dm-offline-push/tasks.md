## 1. Global online presence (Redis)

- [ ] 1.1 Add `PRESENCE_TTL_SECONDS` and a `_ONLINE_KEY = "messaging:online:{uid}"` constant
      to `services/messaging_events.py` (sync side), TTL comfortably above the client ping
      interval.
- [ ] 1.2 Add `mark_online(user_id)` — `INCR` the per-user key + refresh `EXPIRE`; best-effort
      (no-op when Redis is down), matching the existing helpers' fail-open style.
- [ ] 1.3 Add `mark_offline(user_id)` — `DECR`; `DEL` the key when it reaches ≤ 0.
- [ ] 1.4 Add `touch_online(user_id)` — refresh `EXPIRE` only (called on the ping heartbeat).
- [ ] 1.5 Add `is_online(user_id) -> bool` — key exists with value > 0. On a Redis error,
      return `False` (unknown ⇒ treat as offline, per design decision 6).

## 2. Wire presence into the WebSocket lifecycle

- [ ] 2.1 In `api/v1/messaging.py::messaging_ws`, call `messaging_events.mark_online(uid)`
      right after `ws_manager.connect(uid, websocket)`.
- [ ] 2.2 In the receive loop's ping branch (where it replies `pong`), call
      `messaging_events.touch_online(uid)` so an idle-but-open app stays online.
- [ ] 2.3 In the `finally` (where `ws_manager.disconnect(uid, websocket)` runs), call
      `messaging_events.mark_offline(uid)`.

## 3. Debounce helpers (Redis)

- [ ] 3.1 Add `DEBOUNCE_WINDOW_SECONDS` and a `_PUSH_DEBOUNCE_KEY =
      "messaging:pushdebounce:{cid}:{uid}"` constant to `messaging_events.py`.
- [ ] 3.2 Add `claim_push_debounce(conversation_id, user_id) -> bool` — `SET key 1 NX EX
      DEBOUNCE_WINDOW`; return `True` when the key was newly set (caller may push), `False`
      when it already existed (suppress). On Redis error, return `True` (fail-safe: allow the
      push).
- [ ] 3.3 Add `clear_push_debounce(conversation_id, user_id)` — `DEL` the debounce key.

## 4. Offline-recipient push delivery

- [ ] 4.1 Add `notify_offline_recipients(db, *, conversation_id, participant_ids, sender,
      content)` (in `messaging_service.py` or a small `messaging_push` helper): for each
      participant_id ≠ sender.id, skip if `is_online(pid)`; else if
      `claim_push_debounce(conversation_id, pid)`, build the payload and call
      `push_service.send_to_user(db, pid, title=..., body=<capped preview>, url=<conversation
      deep-link>)`. Wrap each send so one failure only logs and never aborts the loop.
- [ ] 4.2 Determine the conversation deep-link `url` from the frontend messaging route (the
      path the ChatDock uses to open a thread) and use it as the push `url`.
- [ ] 4.3 Cap/whitespace-collapse the preview body (~120 chars); for group conversations set
      `title` to the group title and name the sender in the body.

## 5. Schedule the push off the send path

- [ ] 5.1 In the send-message HTTP route, add a `BackgroundTasks` param and, after
      `messaging_service.send_message(...)` returns, schedule
      `notify_offline_recipients(...)` as a background task (so the sender's response is not
      blocked on `pywebpush`/FCM).
- [ ] 5.2 Pass the already-computed `participant_ids` (or recompute) and the persisted
      message fields into the background task; ensure the DB session used in the task is valid
      for its lifetime (use a fresh `SessionLocal()` inside the task rather than the
      request-scoped session).

## 6. Reset debounce on read

- [ ] 6.1 In `messaging_service.mark_read`, call `clear_push_debounce(conversation_id,
      actor.id)` so the next offline message after the user has read pushes again.

## 7. Verify

- [ ] 7.1 Unit-ish: with Redis up, assert `is_online` flips true on `mark_online` and false
      after `mark_offline`, and self-heals to false after the TTL expires.
- [ ] 7.2 Two-account browser test (Docker stack, real VAPID): recipient OFFLINE (no WS /
      app closed) → sender sends a DM → recipient gets exactly one OS push with sender + preview;
      clicking it opens the conversation.
- [ ] 7.3 Recipient ONLINE (app open, socket connected) → sender sends a DM → NO push; the
      live in-app toast/chatbox update arrives instead.
- [ ] 7.4 Debounce: send several DMs rapidly to an offline recipient → at most one push in the
      window; after the recipient reads the thread, a new DM pushes again.
- [ ] 7.5 Group DM with a mix of online/offline members → only offline members (≠ sender) are
      pushed.
- [ ] 7.6 Confirm no notification-center (bell) row is created for a DM (only the push).
- [ ] 7.7 Confirm `send_message` latency for the sender is unaffected (push runs in the
      background task, not inline).

## 8. Docs + ship

- [ ] 8.1 Update `docs/features/pwa.md` (Web Push section) and any messaging doc to note DMs
      now push offline recipients, with the iOS-installed-PWA-only caveat.
- [ ] 8.2 Commit on a branch, open a PR, and after merge/deploy re-run the two-account device
      test on prod.
- [ ] 8.3 Run `/opsx:archive add-dm-offline-push` to merge the `messaging-push` delta spec
      into `openspec/specs/` once verified.
