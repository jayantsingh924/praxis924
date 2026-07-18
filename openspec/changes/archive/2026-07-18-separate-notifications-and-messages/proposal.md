# Separate notifications from messages; make notifications paginated & clearable

## Why

Right now direct messages leak into the general notification bell (a `new_message` notification per message), which mixes two different domains and duplicates the messaging surface (dock + toast + inbox unread already cover messages). The bell also loads a flat batch with no "load more", can only be "mark all read" (no per-item dismiss, no retention), so it doesn't scale as more notification kinds are added. This change cleanly splits the two — the bell becomes a general notification center (follows, achievements, etc.) that paginates and clears; messages own their unread count + live toast/dock entirely.

## What Changes

- **Messages leave the bell:** stop creating `new_message` notifications in the general notification store. A message's "you have unread" signal is the conversation/aggregate unread count (already exists) plus the live toast when online — not a bell entry.
- **Notifications paginate:** the bell shows the latest ~15 and offers **Load more** (cursor by `created_at`, which is already indexed) instead of one flat batch.
- **Notifications are clearable per item:** add per-notification **dismiss/delete** and mark-read-on-click, alongside the existing "Mark all read". A "Clear all" (delete all) option too.
- **Retention:** a periodic purge deletes read notifications older than a retention window (reusing the existing boot-time purge pattern used for soft-deleted content), so the table stays bounded.
- **Generic, extensible rendering:** the bell renders each notification by `type` via a small renderer registry so new kinds (achievement, course-complete, admin, comment reply, …) need no schema change — payload stays flexible JSONB.
- **Messages surface stays as-is** for scale: inbox shows conversations + unread badge on load; opening a conversation lazy-loads a page of messages via the existing `before` cursor, with "load older" on scroll. One small optimization: replace the per-conversation `aggregate_unread` loop with a single SQL query.

## Capabilities

### New Capabilities

- `notifications`: the general in-app notification center — creation via a flat `type` + JSONB `payload`, paginated retrieval (latest N + load more), per-item and bulk clearing, read tracking, retention purge, and type-driven rendering. (Formalizes behavior that was previously ad hoc and un-spec'd.)

### Modified Capabilities

- `direct-messaging`: the "new-message notification" requirement changes — an unread message is surfaced through the messaging surface's own unread count and live delivery, NOT as an entry in the general notification center. Message history/paging behavior is clarified (lazy page load via cursor).

## Impact

- **Backend:** `notification_repository` (add offset/cursor pagination, delete-one, delete-all, retention purge), `api/v1/notifications.py` (paginated list + dismiss/clear endpoints), `messaging_service.send_message` (drop the `new_message` notification create), `main.py` lifespan (add notification retention purge alongside the existing trash purge), and a single-query `aggregate_unread` in `messaging_repository`.
- **Frontend:** `notification-bell.tsx` (load-more, per-item dismiss, generic type renderer, remove the `new_message` case), `notification-service.ts` (paginated params + delete calls), messaging inbox/dock (wire "load older"). The live message toast + dock are unchanged.
- **No new tables.** No destructive migration — dropping `new_message` creation is code-only; existing `new_message` rows can be left to age out via retention (or one-off cleared).
- **Risk:** low. Mostly additive (pagination, dismiss). The one behavioral removal (messages out of the bell) is intentional and reduces surface area. Retention purge must only delete **read** (or clearly old) notifications so nothing unread is lost.
