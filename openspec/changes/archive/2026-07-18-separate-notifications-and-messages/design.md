# Design — Separate notifications & messages; scale the notification center

## Context

Two surfaces got conflated: the general notification bell and direct messages. A `new_message` notification is created per message and rendered in the bell, duplicating the messaging dock/toast/inbox. Meanwhile the bell itself doesn't scale — `notification_repository.list_for_user(limit=50)` returns one flat batch, the only clearing action is "mark all read", and there's no retention, so the table and the dropdown grow unbounded as notification kinds multiply. Messages, by contrast, are already well-structured for scale: `messages` has a composite `(conversation_id, created_at)` index and the history endpoint already supports a `before` cursor; `notifications` has an indexed `created_at`.

## Goals / Non-Goals

**Goals:**
- Bell = general notifications only; messages have their own surface (unread count + toast + dock).
- Notifications: latest-N + "load more", per-item dismiss, clear-all, read tracking, retention.
- Type-driven rendering so new notification kinds need no schema change.
- Keep messages lazy-loaded and bounded; make aggregate-unread a single query.

**Non-Goals:**
- No push notifications / email here (separate backlog item).
- No message-requests/spam-folder concept (mutual-follow gating already limits reach).
- No real-time push of *non-message* notifications over WebSocket in v1 — the bell keeps its poll + the existing `notifSignal` nudge; a full live notification stream is a later enhancement.

## Decisions

### 1. Messages do not create general notifications
`messaging_service.send_message` stops calling `notification_repository.create(type="new_message", …)`. The "unread message" signal is entirely: (a) the conversation's `unread_count` + the nav aggregate badge, and (b) the live toast when the recipient is connected. This removes the duplication and the bell no longer needs a `new_message` case.
- *Existing `new_message` rows:* left in place; they age out via retention (decision 4), or an admin/one-off clear removes them. No migration needed.
- *Alternative considered:* keep message notifications but hide them from the bell — rejected as it keeps writing rows for no consumer.

### 2. Cursor pagination for the bell
`list_for_user(user_id, *, before: datetime | None, limit: int)` returns `limit` newest rows (default ~15), ordered `created_at DESC`; `before` (the oldest currently-shown `created_at`) fetches the next page. Uses the existing `created_at` index. The list endpoint returns `{ items, unread_count, next_before }`. Frontend keeps an accumulating list and appends on "Load more".

### 3. Clearing: per-item + bulk
- `DELETE /notifications/{id}` — dismiss one (scoped to the caller).
- `DELETE /notifications` — clear all for the caller.
- Keep `PATCH /notifications/read-all`; add mark-read-on-open/click.
Repository gains `delete_one(user_id, id)` and `delete_all(user_id)` (append-only concern doesn't apply here — unlike the Lucy audit log, notifications are user-facing and meant to be cleared).

### 4. Retention purge (bounded growth)
A boot-time purge (same pattern as `content_repository.purge_expired_trash`, called from `main.py` lifespan) deletes **read** notifications older than `NOTIFICATION_RETENTION_DAYS` (e.g. 60). Unread notifications are never auto-deleted. Runs once per boot (Docker restarts are frequent enough); a scheduled job can come later if needed.

### 5. Type-driven rendering
Frontend keeps a small map `type -> { icon, render(payload, actor) }`. Unknown types fall back to a generic line. Backend already enriches `actor_name`/`actor_avatar_url` from `actor_id`, so renderers use structured fields, not raw type strings. Adding a kind = one registry entry, no migration.

### 6. Messages scale — mostly already done
- **Open a conversation:** load the latest page (~30–50) via `list_messages(before=None, limit)`, then "load older" prepends the previous page using the oldest message's `created_at` as `before`. Endpoint already exists; only the frontend "load older" affordance is new.
- **Aggregate unread:** replace the per-conversation Python loop with a single SQL query (join `conversation_participants` ↔ `messages`, count messages newer than each participant's `last_read_at`, summed for the user). Removes the N+1.
- **Inbox list:** unbounded only by a user's conversation count; fine now, paginate later if needed.

## Risks / Trade-offs

- **Retention deleting something wanted** → only ever purge **read** + older-than-window; never unread. Mirrors the audited trash-purge behavior.
- **Losing the "message arrived while offline" cue** now that it's out of the bell → covered by the conversation unread badge (persists until read) + the messages nav badge; the toast covers the online case. Acceptable and clearer.
- **Aggregate-unread single query correctness** → cover with a test (unread across multiple conversations, after marking one read).
- **Pagination edge cases** (duplicate rows across pages if new notifications arrive mid-scroll) → cursor by `created_at` + de-dupe by id on the client.

## Migration Plan

- No schema change / no Alembic migration (all additive behavior + a config constant `NOTIFICATION_RETENTION_DAYS`).
- Ship code via the normal GitHub → CD path. Retention purge activates on next backend boot.
- Rollback = revert code; no data migration to undo (existing `new_message` rows are harmless and age out).

## Open Questions

- Retention window: 60 days? And should we also cap total rows per user (e.g. keep newest 500) as a second bound?
- Do we want a dedicated **Messages** nav badge count in the header (aggregate unread) in addition to the sidebar `/messages` entry? (Leaning yes — small, and completes the "messages are their own surface" story.)
- One-off cleanup of existing `new_message` rows now, or just let retention handle them? (Leaning: let retention handle; optionally a manual clear.)
