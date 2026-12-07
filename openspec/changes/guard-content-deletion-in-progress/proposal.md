## Why

An audit (triggered by a question about what happens to learners when admins delete content) found that deleting a Technology, Framework, ContentItem, or DataSource is a plain hard delete with **no check** for whether that row (or, for Technology/Framework, any descendant lesson) currently has an in-flight background operation against it — a DBOS lesson-generation workflow (`generation_status = generating`) or dataset indexing (`DataSource.status = indexing`). Deleting mid-flight causes the generation workflow's `_ground_source_step` to raise `ValueError("Lesson {id} not found")` when it finds the row gone; DBOS then retries the step repeatedly per its default retry policy, wasting LLM calls and leaving an orphaned, endlessly-failing `GenerationRun`. The codebase already has the right pattern for this — re-triggering generation while `generating` is blocked with a `ValidationError` — it just was never applied to deletion.

## What Changes

**Tier 1 — in-progress guard (prevents corruption):**
- Add an in-progress guard to all four content-deletion admin endpoints: `delete_technology`, `delete_framework`, `delete_content`, `delete_datasource` (all in `backend/app/api/v1/admin.py`). Each SHALL raise a `ValidationError` instead of deleting when:
  - `delete_content`: the target lesson's `generation_status == generating`.
  - `delete_framework`: any of the framework's lessons has `generation_status == generating`, or any of its datasets has `status == indexing`.
  - `delete_technology`: any lesson under any of its frameworks has `generation_status == generating`, or any dataset under any framework has `status == indexing`.
  - `delete_datasource`: the datasource's own `status == indexing`.
- No schema changes for this tier — purely an added pre-condition check reusing existing columns (`ContentItem.generation_status`, `DataSource.status`).

**Tier 2 — soft-delete + trash (prevents learner data loss):**
- Technology, Framework, and ContentItem gain a nullable `deleted_at` column. The existing delete endpoints (once past the Tier 1 guard) now **soft-delete**: they stamp `deleted_at` on the target and recursively on every descendant (technology → frameworks → lessons) in the same transaction, instead of hard-deleting. **BREAKING** (internal only): `DELETE /admin/{technologies,frameworks,content}/{id}` no longer immediately destroys the row or its children's rows — it hides them and starts a recovery window.
- Every learner-facing read path (`/content/*`, `/progress/*`, chapter rail, roadmap timeline, search) SHALL exclude soft-deleted technologies/frameworks/lessons — a soft-deleted lesson behaves exactly like a hard-deleted one from the learner's point of view (404 / absent from lists), so no learner-facing behavior regresses.
- New admin "Trash" endpoints: list soft-deleted items (`GET /admin/trash`), restore an item and its soft-deleted descendants (`POST /admin/trash/{kind}/{id}/restore`), and permanently purge one item now (`DELETE /admin/trash/{kind}/{id}`).
- A retention window (`settings.TRASH_RETENTION_DAYS`, default 30, matching common LMS convention) after which trashed items are **permanently** hard-deleted automatically — checked at backend startup (mirroring the existing orphaned-dataset recovery in `main.py`'s lifespan), since this codebase has no cron/scheduler infra to add a periodic job.
- A new admin "Trash" page in the frontend lists soft-deleted technologies/frameworks/lessons with Restore and "Delete forever" actions.
- Also documented but not implemented: actively cancelling the in-flight DBOS workflow on delete via `DBOS.cancel_workflow()` (available in the pinned `dbos>=2.23.0` but not currently wired into this codebase) as a possible future enhancement over the simpler block-based Tier 1 guard.

## Capabilities

### New Capabilities
- `content-trash`: soft-delete + recoverable trash for Technology/Framework/ContentItem, with admin list/restore/purge and an automatic retention-window purge.

### Modified Capabilities
- `admin-content`: the "Technology CRUD", "Framework CRUD under a technology", and "Lesson listing, read, update, and delete" requirements change from hard-delete to (a) a Tier 1 in-progress guard and (b) soft-delete instead of immediate destruction.
- `rag-grounding`: the datasource deletion path gains an explicit in-progress guard (datasets are hard-deleted as before — see Design for why they're excluded from soft-delete).
- `learning`: learner-facing browse/read requirements gain an explicit exclusion of soft-deleted technologies/frameworks/lessons.

## Impact

- **Affected backend code**: `backend/app/models/content.py` (new `deleted_at` columns), a new Alembic migration, `backend/app/repositories/content_repository.py` (soft-delete/restore/purge logic, learner-query filters), `backend/app/api/v1/admin.py` (delete endpoints + new trash endpoints), `backend/app/main.py` (startup-time retention purge, mirroring the existing orphaned-indexing recovery), `backend/app/core/config.py` (`TRASH_RETENTION_DAYS`).
- **Affected frontend code**: new `frontend/src/domains/curriculum/api/admin-service.ts` trash methods, a new `/admin/trash` page, admin delete-confirmation flows surfacing the Tier 1 422 message.
- **Datasets are hard-deleted, not soft-deleted** — no learner-facing history (progress/notes/etc.) references a `DataSource` directly, so there is nothing to protect there; only the Tier 1 guard applies to `delete_datasource`.
- **No change to cascade semantics for descendants of a hard-deleted row that survives past the retention window** — the eventual purge still uses the existing ORM/DB cascade (`cascade="all, delete-orphan"` + `ondelete="CASCADE"`), it's just deferred rather than immediate.
