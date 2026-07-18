# Add real-time direct messaging (DMs) between users

## Why

Praxis924 has a social graph (follows), presence, and notifications, but no way for learners to actually **talk to each other**. A direct-messaging feature lets connected learners have 1-on-1 and group conversations in real time — the natural next step on top of the follow/presence/notification building blocks already in place. It also introduces the platform's first WebSocket-based real-time channel.

## What Changes

- **New `direct-messaging` capability**: 1-on-1 **and** group conversations between users.
- **WebSocket real-time transport** (new to this codebase — today only SSE exists): a `/ws` endpoint delivers new messages, typing indicators, presence, and read receipts live.
- **Redis pub/sub backplane**: message/typing/presence events are published to Redis and fanned out to every backend worker, so a recipient connected to a different worker/instance still receives events (in-process delivery is a dev-only fallback). Reuses the Redis already used for the LLM cache.
- **Permission model — mutual follow only**: a user may start/participate in a 1-on-1 conversation only with someone they **mutually follow** (both directions in `user_follows`). Group membership is gated the same way when adding members.
- **Data model**: `conversations` (1-on-1 or group), `conversation_participants` (membership + `last_read_at` + role), `messages`.
- **v1 features**: unread badge/count (from `last_read_at`), read receipts ("seen"), online presence dots (reuse `user_sessions` presence), typing indicators (ephemeral, WebSocket-only, never persisted).
- **Notifications**: creating a message raises a "new message" notification (new `type`) for recipients who aren't currently viewing the conversation — reuses the existing notification system.
- **Frontend**: a messaging UI — conversation list + thread view — driven by a WebSocket client, built on the existing `SidePanel`/`Modal` primitives and dark-theme tokens.
- **Prod infra**: a WebSocket `location` block (with `Upgrade`/`Connection` headers) added to the committed nginx config.

## Capabilities

### New Capabilities

- `direct-messaging`: real-time 1-on-1 and group conversations between mutually-following users — send/receive messages, unread counts, read receipts, typing indicators, and online presence, delivered over WebSocket with a Redis fan-out backplane.

### Modified Capabilities

_None as spec-level requirement changes._ The feature **reuses** existing capabilities without changing their requirements: the follow graph (permission checks), presence (`user_sessions`), and notifications (a new message-notification `type` is additive — a new payload shape, which that capability's flat `type`+`payload` design already supports without a requirement change).

## Impact

- **New tables** (via `create_all`, imported in `main.py`): `conversations`, `conversation_participants`, `messages`. No Alembic migration needed for brand-new tables.
- **Backend**: new `websocket` transport layer + connection manager (Redis pub/sub), `messaging` router (REST for history/conversation CRUD + the WS endpoint), `messaging_service`, `messaging_repository`. Auth util reused for WS token verification.
- **New dependency risk**: WebSocket support in FastAPI is built-in (Starlette) — no new package. Redis pub/sub uses the existing `redis` client.
- **Frontend**: new messaging pages/components + a WebSocket client hook; nav unread badge.
- **Notifications**: one new notification `type` (e.g. `new_message`).
- **Prod infra (host, not container)**: `docs/ops/nginx/praxis924.conf` gains a WebSocket `location` block; must be re-applied on the server. Mind the existing `/api` trailing-slash trap.
- **Security/abuse**: mutual-follow gating limits spam; message content is user-generated (sanitize on render, as with discussion comments). Rate-limiting is a noted follow-up.
- **Scaling caveat**: correctness across multiple workers depends on the Redis backplane; documented explicitly so a future multi-worker deploy doesn't silently drop cross-worker messages.
