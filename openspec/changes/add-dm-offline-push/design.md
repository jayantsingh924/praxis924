## Context

Direct messaging delivers live over a WebSocket with a Redis pub/sub backplane
(`messaging_events.py` = sync publish + per-conversation room presence; `ws_manager.py` =
async subscriber + per-worker socket registry). A message is always persisted; live fan-out
reaches only recipients with an open socket. There is **no** signal for "is this user
connected at all" — only `messaging:room:{cid}` (who is *viewing a specific thread*).

Web Push already ships and is live in prod: `push_service.send_to_user(db, uid, *, title,
body, url)` sends via `pywebpush` to a user's `push_subscriptions`, no-ops without VAPID,
and deletes a subscription on 404/410. The service-worker `push` / `notificationclick`
handlers already render notifications and route clicks.

The messaging WS handler (`api/v1/messaging.py::messaging_ws`) already has the exact hooks
this change needs: `ws_manager.connect(uid, ws)` on open, a `while True` receive loop that
answers client **ping** frames with `pong` (a periodic heartbeat already flows), room
join/leave, and `ws_manager.disconnect(uid, ws)` in a `finally`.

By deliberate design (`separate-notifications-and-messages`), DMs do NOT create
notification-center rows. This change stays within that rule: it adds an offline-only push
path, not a bell entry.

## Goals / Non-Goals

**Goals:**
- A DM to an offline user (app closed) reaches them via Web Push.
- A DM to an online user sends no push (they already get live delivery).
- Reuse the existing push infra unchanged (no schema change, no new deps).
- Don't spam: a burst to one offline recipient yields at most one push per window.
- Don't slow down `send_message` for the sender.
- Fail safe: if presence is unknown, prefer a possibly-redundant push over a missed one.

**Non-Goals:**
- A per-category push preference UI (DM vs follow vs achievement) — v1 reuses the single
  global push opt-in. A toggle is a possible follow-up.
- Dismissing/clearing a delivered push when the user later reads the message.
- Reworking the notification center or adding DM rows to it.
- Read-receipt or typing pushes — only new-message pushes.
- Changing `direct-messaging`'s existing persistence / mutual-follow / fan-out behavior.

## Decisions

### 1. Global presence = per-user Redis counter key with TTL, refreshed by the existing ping
On WS connect: `INCR messaging:online:{uid}` + `EXPIRE ... PRESENCE_TTL`. On each client
**ping** in the receive loop: refresh `EXPIRE` (the client already pings, so an idle-but-open
app stays "online"). On disconnect: `DECR`; delete the key when it reaches ≤ 0.
`is_online(uid)` = key exists with value > 0.

- *Why a counter, not a plain flag*: a user can have multiple tabs/sockets; a plain SET/DEL
  would mark them offline when any one tab closes. The counter only goes offline when the
  last socket closes.
- *Why a TTL*: a crashed worker or half-open socket never runs the `DECR`; the TTL expires
  the key so presence self-heals to offline (mirrors the existing `_ROOM_TTL_SECONDS`
  pattern). `PRESENCE_TTL` is set comfortably above the client ping interval so a live
  connection is never falsely aged out.
- *Alternatives considered*: (a) a single `messaging:online` SET — rejected, no per-member
  TTL so crashed workers leave permanent stale "online". (b) Reading `ws_manager._sockets`
  directly — rejected, it's per-worker in-memory and invisible to the sync `send_message`
  path and to other workers.
- Lives in `messaging_events.py` (sync) as `mark_online` / `mark_offline` / `touch_online` /
  `is_online`, next to the existing room helpers, so both the WS handler and `send_message`
  reach it without crossing the sync/async boundary.

### 2. Presence is evaluated in the send path; the push is sent OFF the send path
`send_message` stays as-is through persist + `publish_event`. The **router**
(`api/v1/messaging.py`) then hands the offline-push work to `fastapi.BackgroundTasks` so the
sender's HTTP response is not blocked on `pywebpush` → FCM round-trips (which are blocking
and per-subscription).

- *Why background*: presence lookup is a cheap Redis `EXISTS`, but the actual push send is a
  network call per subscription; a group with several offline members would otherwise add
  hundreds of ms to `send_message`. Backgrounding keeps send latency flat.
- *Why the router schedules it (not the service)*: `BackgroundTasks` is a request-scoped
  FastAPI primitive; the thin-router→service convention already lets the router own
  request-lifecycle concerns. The router calls a service function
  `push_service`/`messaging_service` helper `notify_offline_recipients(db, *, message,
  participant_ids, sender)` inside the background task; that helper does the presence gate +
  debounce + `send_to_user`.
- *Alternative considered*: doing it inline in `send_message` — rejected for the latency
  above. A DBOS durable workflow — rejected as overkill; a missed best-effort push is
  acceptable and a durable queue adds operational weight for no real gain here.

### 3. Debounce = Redis `SET NX EX` per (conversation, recipient), cleared on read
Before sending a push to an offline recipient, `SET messaging:pushdebounce:{cid}:{uid} 1 NX
EX DEBOUNCE_WINDOW`. If the SET succeeds (key was absent) → send the push. If it fails (key
present) → skip (a push already went out this window). `mark_read` deletes the recipient's
debounce key for that conversation, so a fresh message after they read pushes again.

- *Why keyed on (cid, uid)*: debounce should be per-conversation — being quiet about chat A
  shouldn't suppress a push from chat B.
- *Why clear on read (and implicitly on reconnect)*: once the user has seen the thread, the
  next offline message is genuinely new and should push. Coming back online already suppresses
  pushes (online ⇒ no push), so no separate reconnect-clear is required, though clearing on
  read covers the "read then close app again" case.

### 4. Push payload: sender name + capped preview + conversation deep-link
`title` = sender's name (group: the group title, with the sender in the body); `body` = the
message content truncated to a small cap (e.g. ~120 chars, whitespace-collapsed); `url` =
the conversation deep-link the frontend uses to open a thread in the ChatDock. The exact
`url` shape is taken from the existing frontend messaging route during apply. Rendering and
click-routing reuse the current service-worker handlers unchanged.

- *Privacy stance*: showing a preview matches mainstream messengers and is the useful
  default. The message is already end-to-end visible to this recipient (it's their DM), so
  the preview leaks nothing they can't already read — the only exposure is the OS lock
  screen, which is the user's own device. A generic "New message" mode and a per-user
  "hide preview" setting are noted as a follow-up, not built here.

### 5. Opt-in: reuse the single global push subscription
DM push uses the same `push_subscriptions` created by the `/profile` toggle. No offline
recipient without a subscription is ever pushed (and `send_to_user` already no-ops there).
No separate DM opt-in in v1.

### 6. Fail-safe: unknown presence ⇒ treat as offline
If the presence lookup can't be completed (Redis down), treat the recipient as offline and
attempt the push (still subject to having a subscription + the debounce). Missing a real
message is worse than an occasional redundant push to someone who happened to be online.

## Risks / Trade-offs

- **iOS only delivers Web Push to INSTALLED PWAs (iOS 16.4+).** → An iPhone user who hasn't
  "Add to Home Screen"-installed the app won't get DM pushes. Documented as a known platform
  limitation; Android/desktop are unaffected. No mitigation in-scope.
- **Redundant push when presence is briefly stale/unknown** (TTL just expired, or Redis
  down). → Accepted by the fail-safe decision; the user gets one extra notification, never a
  missed message. The ping-refresh keeps the stale window small.
- **Debounce can suppress a second genuinely-distinct message** within the window. → Chosen
  trade-off vs. per-message spam; window is kept short and clears on read.
- **Background push failures are invisible to the sender.** → They're logged (like all
  best-effort messaging fan-out); the message is always persisted and delivered live, so a
  push failure never loses data.
- **Presence counter drift** if `DECR` is somehow skipped without a crash. → The TTL is the
  backstop; worst case a user shows online a bit longer and misses a push until the key ages
  out — bounded by `PRESENCE_TTL`.

## Migration Plan

- Pure additive: no DB migration, no new dependency, no config beyond the already-set VAPID.
- Ships behind the same VAPID gating as existing push — with VAPID unset it silently no-ops,
  so it's safe to deploy before/independent of any further push rollout.
- Rollback = revert the change; presence/debounce keys are ephemeral and expire on their own.

## Open Questions

- Final values for `PRESENCE_TTL`, the client ping interval headroom, and `DEBOUNCE_WINDOW`
  (proposed: TTL ~90s with pings well under that; debounce ~2–5 min) — tune during apply.
- Exact conversation deep-link `url` for the push (must match the frontend ChatDock route).
- Group-notification wording (per-sender vs. aggregated "3 new messages in <group>") — v1
  does per-message-with-debounce; aggregation is a possible refinement.
