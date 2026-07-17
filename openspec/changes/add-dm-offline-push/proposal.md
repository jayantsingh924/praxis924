## Why

A direct message sent to a user whose app is closed currently produces **nothing** — no
push, no notification. Live delivery only reaches recipients with an open messaging
WebSocket (they see the in-app toast / chatbox update); everyone else finds out only if
they happen to reopen the app. This makes DMs unreliable as a way to reach someone, which
is the whole point of messaging. Web Push infrastructure already exists (VAPID,
`push_subscriptions`, `push_service.send_to_user`) and is live in production for follows /
achievements / streak reminders — this change reuses it to close the gap.

## What Changes

- **Global presence signal**: track whether a user has *any* active messaging WebSocket
  connection (i.e. the app is open somewhere), in Redis, with a TTL/heartbeat so half-open
  or crashed sockets self-heal. Today only per-conversation "who is viewing this thread"
  presence exists (`messaging:room:{cid}`); there is no "is this user connected at all"
  signal, which is exactly what offline-vs-online push gating needs.
- **Offline-only DM push**: in `messaging_service.send_message`, after the message is
  persisted and the live WebSocket event is published, send a Web Push to each recipient
  (other than the sender) **only if they are not currently online**. An online recipient
  already got the live delivery, so no push is sent to them.
- **Debounce**: cap pushes so a burst of messages to an offline recipient does not fire one
  push per message — at most one push per recipient per conversation within a short window,
  reset when they come back online or read the conversation.
- **Applies to 1-on-1 and group DMs** alike (each offline participant is evaluated).
- **Push payload**: sender name + a short, length-capped message preview, deep-linking to
  the conversation; clicking focuses an open tab or opens the thread (reusing the existing
  `notificationclick` handler).
- **No notification-center entry**: this deliberately does NOT create a general
  notification (bell) row — DMs are intentionally kept out of the notification center
  (`separate-notifications-and-messages`). This is push-only and offline-only.

## Capabilities

### New Capabilities
- `messaging-push`: Web Push delivery of direct messages to recipients who are offline
  (no active messaging WebSocket), including the global online-presence signal that gates
  it and the debounce that prevents push spam.

### Modified Capabilities
<!-- None. direct-messaging's existing requirements (persistence, mutual-follow gating,
     live WS fan-out, read receipts) are unchanged; this layers a new offline-delivery
     path on top rather than altering them. The push transport itself is the existing
     (still-active) add-pwa-push-notifications work, reused unchanged. -->

## Impact

- **Backend code**:
  - `services/messaging_events.py` (sync) + `services/ws_manager.py` (async) — add global
    online-presence set (mark on WS connect, clear on disconnect, TTL heartbeat).
  - `api/v1/messaging.py` WebSocket handler — call the presence mark/clear on connect/
    disconnect.
  - `services/messaging_service.py` `send_message` — after publishing the live event,
    evaluate each recipient's presence and call `push_service.send_to_user` for offline
    ones (with debounce).
  - Reuses `services/push_service.py`, `push_subscriptions`, VAPID config — no new push
    infra.
- **Redis**: one new key space for global presence (`messaging:online:*` or a set) plus a
  short-lived debounce key per (recipient, conversation). Best-effort, same fail-open
  posture as the existing messaging backplane (Redis down ⇒ live delivery degrades, message
  still persists; here, presence-unknown must fail safe — see design.md).
- **No schema change** (no new tables/columns): presence and debounce are ephemeral Redis
  state; push subscriptions already exist.
- **Privacy/opt-in**: a DM push shows message content in the OS notification; whether to
  show a preview vs. a generic "New message" and whether DM push should be a separate opt-in
  from the existing global push toggle are open questions resolved in design.md.
- **No frontend UI change required** for delivery (the service worker `push` /
  `notificationclick` handlers already render and route notifications); an optional
  per-category toggle is a possible follow-up, not part of this change.
