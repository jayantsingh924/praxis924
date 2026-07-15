> **STATUS (2026-07-14):** Implemented & verified — messages no longer create bell
> notifications (verified: message → 0 bell entries, messaging unread → 1); notifications
> paginate (latest N + `next_before`), dismiss (DELETE one) + clear-all (DELETE all),
> boot-time retention purge of read+old, and `aggregate_unread` is a single query. Frontend:
> bell rewritten (load-more, dismiss, clear-all, no message case), header **Messages badge**
> added (live via `unreadSignal`). **Deferred:** dock scroll-up "load older" (task 7.1) — the
> dock already loads a bounded latest page (limit 50); full lazy paging is a follow-up. Manual
> two-browser visual check + `/opsx:archive` still pending.

## 1. Backend — messages leave the notification center

- [ ] 1.1 In `services/messaging_service.py` `send_message`, remove the `notification_repository.create(type="new_message", …)` call (and its `is_in_room` gating loop). Keep the live `publish_event` (toast) + unread counts as the message signal.
- [ ] 1.2 Confirm nothing else creates `new_message` notifications (grep). Existing `new_message` rows are left to age out via retention (task 4).

## 2. Backend — notification pagination

- [ ] 2.1 `notification_repository.list_for_user(user_id, *, before: datetime | None = None, limit: int = 15)` → newest-first page, `created_at < before` for older pages (uses the existing `created_at` index).
- [ ] 2.2 `api/v1/notifications.py` GET returns `{ items, unread_count, next_before }`; accept `before` + `limit` query params. Keep enriching `actor_name`/`actor_avatar_url`.

## 3. Backend — clearing (per-item + bulk)

- [ ] 3.1 `notification_repository.delete_one(db, user_id, notification_id)` and `delete_all(db, user_id)` (scoped to the caller).
- [ ] 3.2 `DELETE /notifications/{id}` and `DELETE /notifications` endpoints (auth-guarded, caller-scoped). Keep `PATCH /read-all`; add mark-read-on-open where appropriate.

## 4. Backend — retention purge

- [ ] 4.1 Add `NOTIFICATION_RETENTION_DAYS` (e.g. 60) to `core/config.py`.
- [ ] 4.2 `notification_repository.purge_expired(db, retention_days)` — delete rows that are **read** AND `created_at < now - retention_days`; NEVER delete unread. Return count.
- [ ] 4.3 Call it once from `main.py` lifespan (next to the existing trash purge). Log the purged count.

## 5. Backend — aggregate unread single query

- [ ] 5.1 Replace `messaging_repository.aggregate_unread`'s per-conversation loop with one SQL query (join `conversation_participants` ↔ `messages`, count messages from others newer than each participant's `last_read_at`, summed for the user). Keep behavior identical.

## 6. Frontend — notification bell

- [ ] 6.1 `notification-service.ts`: `list({ before?, limit? })` returning `{ items, unread_count, next_before }`; add `dismiss(id)` (DELETE one) and `clearAll()` (DELETE all).
- [ ] 6.2 `notification-bell.tsx`: accumulate pages + a **Load more** button (uses `next_before`); per-item **dismiss (✕)** and a **Clear all** action; remove the `new_message` case entirely; keep the generic renderer + `actor_name`. Keep the live `notifSignal` nudge + ping animation.
- [ ] 6.3 Ensure de-dupe by id when appending pages (in case a new notification arrives mid-scroll).

## 7. Frontend — messages surface

- [ ] 7.1 Wire "load older" in the chat dock (and, if desired, the full thread): when scrolled to top, fetch the previous page via the existing `before` cursor and prepend, preserving scroll position.
- [ ] 7.2 (Optional per design Open Question) add a **Messages** unread badge in the header nav (aggregate unread), completing the "messages are their own surface" story.

## 8. Tests

- [ ] 8.1 A sent message creates NO `new_message` notification, but the recipient's conversation `unread_count` increases.
- [ ] 8.2 Notification pagination: page 1 returns latest N + `next_before`; page 2 returns older, no overlap.
- [ ] 8.3 `delete_one` removes only the caller's notification; `delete_all` clears all for the caller and not others.
- [ ] 8.4 Retention purge deletes read+old, keeps unread and recent.
- [ ] 8.5 `aggregate_unread` single query equals the previous per-conversation sum across ≥2 conversations, and updates after marking one read.

## 9. Verify & document

- [ ] 9.1 Rebuild; run backend tests (`uv run pytest -q` on the git-checkout machine) + frontend build.
- [ ] 9.2 Manually drive: (a) sending a message no longer adds a bell entry but bumps unread + toast; (b) bell paginates with Load more and items dismiss/clear; (c) opening a long conversation lazy-loads + "load older" works.
- [ ] 9.3 Update `docs/architecture/database-design.md` (note `notifications` is now paginated/retained) and `docs/architecture/api-design.md` (new notification endpoints). Sync the `notifications` + `direct-messaging` delta specs and archive after verification.
