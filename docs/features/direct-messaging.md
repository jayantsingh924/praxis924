# Direct Messaging

Real-time 1-on-1 and group conversations between learners. Messaging is also Praxis924's
**social hub** — discovering people, following, and viewing a lite profile all happen from
`/messages` (the standalone People section was retired).

Spec: [`openspec/specs/direct-messaging/spec.md`](../../openspec/specs/direct-messaging/spec.md).
API reference: [`docs/architecture/api-design.md`](../architecture/api-design.md) §Direct Messaging.

---

## Who can message whom

Two users can converse only if they **mutually follow** each other — both directions must exist
in `user_follows`. The gate is enforced on conversation start and on group add-member, not on
every send: once a conversation exists, it stays usable. There is no "message request" inbox by
design; the follow graph *is* the consent mechanism.

## Data model

| Table | Purpose |
| --- | --- |
| `conversations` | `is_group`, optional `title`, `created_by` (FK→users, `SET NULL`), timestamps |
| `conversation_participants` | membership: `role` (`member`/`admin`), **`last_read_at`**, `joined_at`; unique `(conversation_id, user_id)` |
| `messages` | `conversation_id`, `sender_id` (`SET NULL`), `content`, `created_at`; composite index `(conversation_id, created_at)` |

Starting a 1-on-1 is **idempotent** — the repository looks up an existing conversation with that
exact participant pair and returns it rather than creating a duplicate.

**Unread counts and read receipts are both derived from `last_read_at`.** There is no per-message
read table: unread = messages in the conversation newer than the participant's `last_read_at`, and
marking read advances that timestamp and publishes the receipt. One column, both features, no
fan-out write per message.

## Transport: REST for history, WebSocket for liveness

History, conversation management, and mark-read are plain REST. Live delivery — new message,
typing, read receipt, presence — rides a WebSocket at **`/api/v1/messaging/ws`**, authenticated
by the JWT offered as a subprotocol (`praxis924.v1, bearer.<JWT>`). Browsers can't set headers on a
WS handshake, and a token in the URL would end up in server logs. An invalid token closes
with `1008` instead of accepting the socket.

This is the platform's **only** two-way channel. Lucy uses AG-UI over SSE and explain-code uses
plain SSE — three transports, deliberately distinct; see [system-map.md §3](../system-map.md) before adding a fourth.

### Redis pub/sub backplane

A socket is connected to *one* worker, but the recipient may be on another. So `ws_manager.py`
doesn't broadcast locally — it publishes to Redis, and a subscriber loop on every worker pushes
received events to its own locally-connected sockets (`messaging_events.py` is the sync publish +
room-presence side).

**A message is persisted before any fan-out.** If Redis is down, the send still succeeds; delivery
degrades to same-worker sockets and logs a warning. The backplane is a delivery accelerator, never
a system of record — failing the write because a cache is unreachable would be strictly worse than
a recipient refreshing.

Typing and presence are **ephemeral**: broadcast only, never written to Postgres. There is nothing
to reconcile after a reconnect, which is why they can safely be lossy.

An app-level `ping`/`pong` heartbeat lets the client detect a half-open socket (proxies drop idle
connections silently) and force a reconnect with backoff.

## Notifications: deliberately separate

Direct messages do **not** create general notifications. An unread DM is surfaced only by the
messaging surface — the header unread badge, a live toast, and the inbox. The bell is the
*general* notification center (follows, achievements, …). Duplicating messages into it made the
bell useless once a conversation got going; this split was made in
`separate-notifications-and-messages`.

## Frontend

- **`/messages`** — the inbox: conversation list, people search, follow/unfollow, and a lite
  social profile in a `SidePanel`.
- **`domains/community/components/chat-dock.tsx`** — a floating, Messenger-style dock mounted in **both** the
  dashboard and admin layouts. It survives navigation and **owns the single app-wide socket**, so
  there is exactly one connection per tab no matter where the user is.
- **`MessagesNavBadge`** — aggregate unread, fed by the single-query `/messaging/unread-count`.
- History loads a bounded latest page and pages older via the `before` cursor — a long
  conversation never dumps its whole history into the DOM.

## Prod: nginx must proxy the upgrade

`docs/ops/nginx/praxis924.conf` carries a dedicated `location /api/v1/messaging/ws` block with
`proxy_http_version 1.1`, the `Upgrade`/`Connection "upgrade"` headers, and a long
`proxy_read_timeout`. `proxy_pass` has **no trailing slash** (same trap that once 404'd the whole
API). Host config lives outside the containers, so a server rebuild can silently drop this block —
re-copy the committed file.

**Dev caveat:** the Next dev server does not proxy WS upgrades, so `messagingWsUrl` points the
browser straight at the backend on `:8000` in dev (keyed on `NODE_ENV`). Prod is same-origin
behind nginx.

## Deferred

Tracked in [`docs/backlog.md`](../backlog.md): rate-limiting / anti-abuse on send (mutual-follow
gating is the only v1 guard), media and attachments, message edit/delete, reactions and threads,
multiple simultaneous dock windows, and web-push for offline recipients.
