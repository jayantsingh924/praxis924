# Design — Direct messaging (real-time DMs)

## Context

Praxis924 already has the social substrate for messaging: `user_follows` (graph), `user_sessions` (presence/online window), and a flat `type`+`payload` `notifications` system. What's missing is (a) a place to store conversations/messages and (b) a real-time transport. Today the only realtime mechanism is **SSE** (one-way, used for Lucy streaming); this feature introduces the first **WebSocket** (two-way) channel, chosen for typing indicators and instant bidirectional delivery. New tables ship via `create_all` (repo rule); WS support is built into Starlette (no new dependency); Redis (already present for the LLM cache) provides the cross-worker backplane.

## Goals / Non-Goals

**Goals:**
- 1-on-1 and group conversations between mutually-following users.
- Real-time delivery of messages, typing, presence, and read receipts over WebSocket.
- Correct delivery across multiple backend workers (Redis pub/sub fan-out).
- Unread counts, read receipts, online dots.
- Reuse follow/presence/notifications rather than reinventing them.

**Non-Goals (v1):**
- Message editing/deletion, reactions, attachments/media, threads/replies.
- End-to-end encryption (messages are readable server-side, like any normal app DB).
- Rate-limiting / anti-abuse beyond mutual-follow gating (noted as a follow-up).
- Message search, pagination beyond simple "load older" cursor.
- Read receipts per-member in large groups beyond a simple last-read pointer.

## Decisions

### 1. Transport: WebSocket, with a Redis pub/sub backplane
A single FastAPI/Starlette WebSocket endpoint (`/api/v1/ws/messaging`). On connect the socket is authenticated and joined to "rooms" for each conversation the user belongs to.

**The scaling point (why Redis):** with >1 worker, sender and recipient may be on different processes. In-process memory can't reach across them. So every outbound event (`message`, `typing`, `read`, `presence`) is **published to a Redis channel**; every worker subscribes and pushes to its own locally-connected sockets. A `ConnectionManager` owns the local socket registry + the Redis subscriber loop.
- *Dev fallback:* with a single worker, in-process delivery works; the Redis path is still used so behavior is identical in dev and prod. If Redis is down, delivery degrades to same-worker only (logged), never crashes.
- *Alternative considered:* SSE (already in the codebase) — rejected because typing indicators and read receipts want a two-way channel and the user explicitly chose the fullest option.

### 2. WebSocket authentication
Browsers can't set custom headers on a `WebSocket`. So the JWT is passed as a **query param** (`?token=...`) and verified on connect using the existing auth util; an invalid/expired token closes the socket with a policy-violation code before any room join. (First-message-auth is the alternative; query param is simpler and standard.)

### 3. Data model
- `conversations`: `id`, `is_group` (bool), `title` (nullable — groups only), `created_by`, timestamps.
- `conversation_participants`: `id`, `conversation_id` (FK CASCADE), `user_id` (FK CASCADE), `role` (`member`|`admin` — validated string, per the DB conventions), `last_read_at` (nullable timestamptz), `joined_at`. Unique `(conversation_id, user_id)`.
- `messages`: `id`, `conversation_id` (FK CASCADE, indexed), `sender_id` (FK→users SET NULL so a deleted user's messages remain), `content` (Text), `created_at` (indexed). Composite index `(conversation_id, created_at)` for thread reads (mirrors the existing `chat_messages` index pattern).

Per repo conventions: UUID PKs, timezone-aware timestamps with `server_default`, explicit FK `ondelete`, and enum-ish `role` as a validated string.

### 4. Permission: mutual-follow gating
`can_message(a, b)` = `follows(a,b) AND follows(b,a)`. Enforced when: starting a 1-on-1, adding a member to a group. A 1-on-1 conversation is **deduplicated** — starting a chat with someone you already have a 1-on-1 with returns the existing conversation (lookup by exactly-those-two participants). Group creation requires the creator to mutually-follow every initial member.

### 5. Persisted vs ephemeral events
- **Persisted (Postgres):** messages; `last_read_at` updates (read receipts).
- **Ephemeral (WebSocket/Redis only, never stored):** `typing` (start/stop) and live `presence` changes. Storing them is waste and would bloat the DB.

### 6. Unread counts & read receipts
Unread for a participant = messages in their conversations with `created_at > last_read_at`. Opening a conversation sends a `read` event → updates that participant's `last_read_at` → broadcasts a `read` receipt so the sender sees "Seen". The nav badge is the sum of unread across conversations (a single aggregate query).

### 7. Notifications
On a new message, recipients who are **not currently connected to that conversation's room** get a `new_message` notification (existing system, new `type`). Recipients actively viewing the thread don't (they already saw it live). Avoids notification spam for active chats.

### 8. Frontend
A conversations list + thread view, built on `SidePanel`/`Modal` primitives and dark-theme tokens. A `useMessagingSocket` hook manages the WS lifecycle (connect with token, reconnect with backoff, dispatch events). First render gated behind the `mounted` flag (auth hydration rule). Long threads use a "load older" cursor on the REST history endpoint; the WS only carries *new* events.

## Risks / Trade-offs

- **Cross-worker delivery depends on Redis** → without the backplane, a multi-worker deploy silently drops cross-worker messages. Mitigation: backplane is the default path (used even in dev); Redis outage degrades to same-worker + logs, and messages are always persisted so history is never lost (only live push is affected).
- **WebSocket through nginx** → needs an `Upgrade`/`Connection` `location` block on the host nginx; a server rebuild could drop it (same class as the `/api` trailing-slash trap). Mitigation: commit the block to `docs/ops/nginx/praxis924.conf` and document re-applying it.
- **Auth token in query string** → can appear in logs. Mitigation: short-lived JWT already in use; avoid logging full WS URLs; document.
- **Abuse/spam** → mutual-follow gating is the v1 guard; rate-limiting is a follow-up (note in backlog).
- **Group read receipts** → v1 uses a single `last_read_at` per participant (no per-message per-member receipts) to keep it simple; acceptable for v1.
- **Connection scaling** → many idle WS connections consume memory; acceptable at current scale, revisit if it grows.

## Migration Plan

- New tables auto-create via `create_all` on startup (models imported in `main.py`) — no Alembic migration.
- No backfill; the feature is additive.
- **Prod:** deploy code via the normal GitHub → CD path, then apply the updated nginx config on the host (WS `location` block) and reload nginx. Rollback = revert code + nginx block; no data migration to undo.

## Open Questions

- Should groups support removing/leaving members and renaming in v1, or only create + add? (Leaning: create + add + leave; rename optional.)
- Message content length cap and basic profanity/abuse handling — defer to a follow-up or set a simple length cap now? (Leaning: simple length cap now.)
- Do we want a lightweight rate-limit (messages/min) in v1 given mutual-follow already limits reach? (Leaning: defer, note in backlog.)
