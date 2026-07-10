## Context

Content deletion (`delete_technology`, `delete_framework`, `delete_content`, `delete_datasource` in `backend/app/api/v1/admin.py`) is currently a plain `db.delete(row); db.commit()` with full ORM+DB-level cascade (`cascade="all, delete-orphan"` mirrored by FK `ondelete="CASCADE"`, per `backend/app/models/content.py`). This cascade is correct and desired for the *eventual* purge — the two problems this change fixes are: (1) nothing checks whether a descendant row is mid-generation/mid-indexing before deleting out from under it (corruption), and (2) deletion is immediate and irreversible, so an admin mistake instantly destroys every learner's `LessonProgress`, `ExerciseAttempt`, `ReviewSchedule`, `LessonNote`, `LessonLike`, `LessonBookmark`, `DiscussionComment`, and `ContentIssueReport` tied to that content, with no recovery path (data loss).

The existing precedent for "block an action while a background op is in progress" already lives in `admin.py`: re-triggering generation while `generation_status == generating` raises `ValidationError("Generation is already in progress for this lesson")`. Tier 1 extends that same precondition check to the delete path. Tier 2 addresses the separate, broader data-loss problem using the industry-standard LMS pattern (Moodle: 7-day recycle bin; Canvas/Blackboard: soft-deletable content, up to 30-day recycle bin) — hide immediately, keep recoverable for a grace period, purge only after it expires.

Two other domains carry an analogous but lower-risk in-progress race, per the audit: coding-challenge generation/grading (synchronous, single-request scope, not DBOS-backed, no persistent "in-progress" column) and chat/tutor streaming (fully request-scoped, no persistent row at all). Neither needs a Tier 1 guard — there is no persisted in-progress state for delete to race against. Neither needs Tier 2 either — challenges/attempts are already cascade-protected the same way lessons are, and streaming has no durable state at all.

## Goals / Non-Goals

**Goals:**
- **Tier 1**: make it impossible to hard-delete a Technology/Framework/ContentItem/DataSource while a DBOS generation workflow or dataset-indexing job is actively writing to a row underneath it.
- **Tier 2**: make ordinary (non-in-progress) deletion of Technology/Framework/ContentItem recoverable for a grace period, so an admin mistake can be undone before any learner data is permanently lost — while learners see it disappear immediately (soft-deleted content is indistinguishable from hard-deleted, from the learner's point of view).
- Reuse existing patterns wherever one already fits: `ValidationError` for Tier 1 (matches the re-generation guard); the existing "recover orphaned state at startup" pattern in `main.py`'s lifespan for the Tier 2 retention purge (matches how interrupted indexing is already recovered there).

**Non-Goals:**
- Not soft-deleting `DataSource`/`ContentChunk` — nothing learner-facing references a dataset directly (it only feeds generation), so there's no learner history to protect; datasets stay hard-delete (Tier 1 guard still applies).
- Not wiring up `DBOS.cancel_workflow()` — blocking the delete (Tier 1) is sufficient; active cancellation remains a documented possible future enhancement.
- Not building a full audit log / "who deleted what" trail — Trash lists *what* is trashed and *when*, not a general activity log.
- Not adding a periodic background scheduler (Celery beat, APScheduler, etc.) — this codebase has none today; the retention purge instead runs once at backend startup, consistent with the existing orphaned-dataset recovery in `main.py`.

## Decisions

- **Tier 1: block-based guard, not cancel-based.** Unchanged from the original Tier-1-only design — reuses a pattern already proven in this codebase; `DBOS.cancel_workflow()` would be net-new integration risk for a case that self-resolves in minutes.
- **Tier 2: soft-delete via `deleted_at: datetime | None`, not an `is_deleted: bool`.** A timestamp doubles as "is it deleted" (`IS NOT NULL`) *and* "when was it deleted" (needed for the retention-window purge check) without a second column.
- **Soft-delete cascades recursively in application code, not via DB trigger.** An `UPDATE ... SET deleted_at = now()` doesn't participate in `ondelete=CASCADE` (that only fires on actual `DELETE`), so deleting a Technology must explicitly walk down and stamp `deleted_at` on every Framework and ContentItem beneath it in the same transaction. Implemented as a repository method (`soft_delete_technology`, etc.) that issues one `UPDATE ... WHERE id IN (...)` per level rather than loading every row into memory.
- **Restore mirrors soft-delete's recursion**, restoring only descendants that were soft-deleted *at the same time* (`deleted_at` matching, within a small tolerance) as the item being restored — so restoring a Technology doesn't resurrect a Framework that was independently soft-deleted earlier for an unrelated reason. Simpler alternative considered: always restore all descendants unconditionally; rejected because it can silently undo an unrelated, intentional deletion that happened to nest under the same technology.
- **Learner-facing filters live in the repository layer**, not scattered `deleted_at IS NULL` checks copy-pasted across routers — every existing `content_repository` method that already filters `ContentStatus.published` (list_technologies, list_frameworks, list_content, get_content used by learner routes, search) gains the same `deleted_at IS NULL` predicate at the same call site, extending the existing "learner-safe query" pattern rather than inventing a parallel one.
- **Retention purge at startup, not on a timer.** Consistent with the existing pattern in `main.py`'s lifespan (recovering datasets stuck in `indexing` after a crash) — on every backend boot, permanently hard-delete anything whose `deleted_at` is older than `settings.TRASH_RETENTION_DAYS` (default 30). Given Docker Compose restarts happen at least on every deploy, this is frequent enough without adding new scheduler infrastructure; a manual "Delete forever" admin action covers the rare case where an admin wants immediate purge without waiting for a restart.
- **Admin's *existing* non-trash list/detail views must also filter out soft-deleted rows** (e.g. `GET /admin/frameworks/{id}/content` shouldn't show a lesson that's sitting in trash) — the Trash endpoints are the only place soft-deleted rows are visible to admins.

## Risks / Trade-offs

- [Guard blocks a legitimate delete for the duration of generation] → Acceptable, unchanged from Tier 1 alone: admin retries once generation finishes.
- [Recursive soft-delete/restore adds extra queries per delete/restore] → Bounded by hierarchy depth (technology → framework → lesson, 2 joins max) and implemented as bulk `UPDATE`s, not row-by-row.
- [Existing hard-delete callers/tests assume immediate removal] → All existing "delete cascades to children" scenarios are rewritten to describe soft-delete instead (see spec deltas); any other code that queries `ContentItem`/`Framework`/`Technology` directly (bypassing `content_repository`) could see soft-deleted rows it shouldn't — mitigated by auditing all direct `db.query(ContentItem)`/`db.query(Framework)`/`db.query(Technology)` call sites during implementation and adding the filter or routing them through the repository.
- [30-day default retention could feel arbitrary] → Matches an established LMS convention (Blackboard's 30-day recycle bin) and is a single settings value (`TRASH_RETENTION_DAYS`), trivially tunable without code changes.
- [An admin restoring a Framework doesn't automatically undo a learner-invisible side effect that happened while it was trashed, e.g. a new lesson created directly under a *different, non-trashed* framework with the same slug] → Extremely narrow edge case (slug uniqueness is scoped per framework already); not mitigated further in this change.

## Migration Plan

- **Tier 1**: no Alembic migration — no schema change.
- **Tier 2**: one Alembic migration adding nullable `deleted_at` (DateTime) to `technologies`, `frameworks`, `content_items` — additive, backward-compatible, no backfill needed (existing rows get `NULL`, meaning "not deleted", automatically).
- Deploy order: ship the migration and code together (the column must exist before the soft-delete code path runs); `alembic upgrade head` runs before app startup per this repo's existing deploy flow.
- Rollback: `alembic downgrade` drops the column — safe as long as no soft-deleted row is relied upon at that point (operationally, empty Trash before rolling back, or accept that in-trash items become permanently un-recoverable via the app, though still present as normal rows once the column is dropped since dropping a nullable column with all-NULL values loses no other data).

## Open Questions

- Should the frontend surface a friendlier "This lesson is still generating" message for Tier 1, or is the raw 422 sufficient for v1? Leaning toward the existing generic admin-error-toast path for v1.
- Should restoring a Framework/Technology also un-hide it to learners immediately (i.e. does `is_active` interact with `deleted_at`)? Decision: independent — restore only clears `deleted_at`; a restored item's `is_active`/`status` (draft/published) is whatever it was before deletion, unchanged by the trash cycle.
