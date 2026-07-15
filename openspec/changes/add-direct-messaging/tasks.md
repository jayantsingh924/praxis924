> **STATUS (2026-07-14):** Backend fully built & verified — REST 9/9 e2e checks + live
> WebSocket 4/4 (message/typing/read/auth) against the running stack with the Redis backplane.
> nginx WS block added; pytest suite written (`app/tests/test_messaging.py`, run on the
> git-checkout machine). Frontend built & type-checks clean (`next build`). **Remaining:** a manual
> two-browser visual test (task 9.2), then sync spec + archive. Deferred follow-ups (rate-limiting,
> media, edit/delete, web-push) are logged in `docs/backlog.md`.

## 1. Data model (new tables via create_all)

- [ ] 1.1 Add `models/messaging.py` (with copyright header): `Conversation` (`id`, `is_group` bool, `title` nullable, `created_by` FK→users SET NULL, timestamps), `ConversationParticipant` (`id`, `conversation_id` FK CASCADE indexed, `user_id` FK CASCADE indexed, `role` String validated `member`/`admin`, `last_read_at` timestamptz nullable, `joined_at`; unique `(conversation_id, user_id)`), `Message` (`id`, `conversation_id` FK CASCADE indexed, `sender_id` FK→users SET NULL, `content` Text, `created_at`; composite index `(conversation_id, created_at)`). Follow DB conventions (UUID PK, tz-aware timestamps + `server_default`, explicit `ondelete`).
- [ ] 1.2 Import the new models in `main.py` (and `models/__init__.py`) so `create_all` creates the tables. Verify tables appear on backend startup.

## 2. Permission + repository

- [ ] 2.1 Add `repositories/messaging_repository.py`: create/find conversation (with 1-on-1 dedup by exact participant pair), add/list participants, insert message, list messages (cursor "load older"), advance `last_read_at`, unread counts (per-conversation + aggregate).
- [ ] 2.2 Add a `mutually_follow(a, b)` helper (reuse `follow` repo/graph) and a `can_message` check used by conversation-start and group-add.

## 3. Messaging service (business logic)

- [ ] 3.1 `services/messaging_service.py`: start 1-on-1 (dedup + mutual-follow gate), create group (creator must mutually-follow each member), add member (gate), send message (persist → publish live event → notify absent recipients), mark-read (advance `last_read_at` → publish read receipt).
- [ ] 3.2 New-message notification: create a `new_message` notification only for recipients NOT connected to the conversation room (reuse `notification_repository`).

## 4. WebSocket transport + Redis backplane (the core real-time layer)

- [ ] 4.1 `services/ws_manager.py` — a `ConnectionManager`: local registry of `user_id -> set[WebSocket]`, `connect`/`disconnect`, `join_room`/`leave_room` (room = conversation id), and `broadcast(event)` that PUBLISHES to a Redis channel (not just local). Include a Redis subscriber loop that receives published events and pushes them to locally-connected sockets. Redis outage → degrade to same-worker delivery + log, never raise.
- [ ] 4.2 WS endpoint `GET /api/v1/ws/messaging` (Starlette WebSocket): authenticate via `?token=` (reuse auth util) on connect — invalid → close with policy-violation code; on success join the user's conversation rooms.
- [ ] 4.3 Handle inbound WS event types: `message` (→ service.send), `typing` start/stop (ephemeral broadcast only, never persisted), `read` (→ service.mark-read). Handle outbound event types: `message`, `typing`, `read`, `presence`.
- [ ] 4.4 Presence: derive online status from the existing `user_sessions` presence source; broadcast presence changes to relevant conversation rooms (ephemeral).

## 5. REST endpoints (history + management)

- [ ] 5.1 `api/v1/messaging.py` router (thin): list my conversations (+ unread counts + last message preview), get a conversation's messages (cursor pagination), start 1-on-1, create group, add member, mark-read. Guard with the existing auth dependency; enforce participant-only access on every read.
- [ ] 5.2 Pydantic schemas in `schemas/messaging.py` (conversation, participant, message, unread summary). Validate `role` against the allowed set at the schema layer.
- [ ] 5.3 Register the router in `main.py`.

## 6. Frontend

- [ ] 6.1 `services/messaging-service.ts` (REST via apiClient) + a `useMessagingSocket` hook: connect to the WS with the JWT, reconnect with backoff, dispatch inbound events into state (Zustand or local).
- [ ] 6.2 Messaging UI: conversation list + thread view. Reuse `SidePanel`/`Modal` primitives and dark-theme tokens; `flex-col` + `min-h-0` scroll pattern for the message list; compose box pinned via the shrink-0 footer pattern. Gate first render behind the `mounted` flag (auth hydration).
- [ ] 6.3 Wire v1 features: unread badge in the nav (aggregate count), "Seen" read receipts, typing indicator ("X is typing…"), online presence dots. Long-label buttons hide text under `sm`; verify at 375px width.
- [ ] 6.4 Entry points: a "Message" button on profiles/follow lists (shown only for mutual follows), and a messages icon+badge in the nav.

## 7. Prod infra (nginx)

- [ ] 7.1 Add a WebSocket `location` block to `docs/ops/nginx/praxis924.conf` for the `/api/v1/ws/` path with `proxy_http_version 1.1`, `Upgrade`/`Connection "upgrade"` headers, and a long `proxy_read_timeout`. Do NOT reintroduce the `/api` trailing-slash trap. Document re-applying it on the host in the ops runbook.

## 8. Tests

- [ ] 8.1 Permission: mutual-follow allows; one-way follow rejected; group add-member gate.
- [ ] 8.2 1-on-1 dedup: starting an existing 1-on-1 returns the same conversation.
- [ ] 8.3 Send + history: message persists and appears in history oldest→newest; cursor loads older.
- [ ] 8.4 Unread/read: unread count increases; mark-read zeroes it and records `last_read_at`.
- [ ] 8.5 WebSocket: connect requires a valid token (invalid closes); a sent message is delivered to another connected client (use Starlette's WS test client; single-worker path exercises the manager).
- [ ] 8.6 Notification: absent recipient gets a `new_message` notification; actively-connected recipient does not.
- [ ] 8.7 Backplane resilience: with Redis unavailable, send still persists and does not raise.

## 9. Verify & document

- [ ] 9.1 Rebuild backend; run backend tests (`uv run pytest -q` on the git-checkout machine — pytest isn't in the runtime image) and the frontend build (type-check gate is ON).
- [ ] 9.2 Manually drive it: two browser sessions (two mutually-following users) — send messages both ways, see them live, typing indicator, "Seen", unread badge, and a notification for the offline user.
- [ ] 9.3 Update `docs/architecture/database-design.md` (new tables + ERD edges) and `docs/architecture/api-design.md` (new REST + WS endpoints). Add a short feature doc under `docs/features/`.
- [ ] 9.4 Sync the `direct-messaging` delta spec into `openspec/specs/` and archive the change after manual verification. Note any deferred follow-ups (rate-limiting, media, edit/delete) in `docs/backlog.md`.
