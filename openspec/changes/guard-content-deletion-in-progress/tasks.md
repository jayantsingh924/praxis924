## 1. Tier 1 — repository helpers (in-progress existence checks)

- [x] 1.1 Add `content_repository.has_generating_lesson(db, *, framework_id=None, technology_id=None, content_id=None) -> bool` — an `EXISTS`-style query (no row hydration) checking `ContentItem.generation_status == GenerationStatus.generating`, scoped by whichever of `content_id`/`framework_id`/`technology_id` is given (technology scope joins through `frameworks`)
- [x] 1.2 Add `content_repository.has_indexing_dataset(db, *, framework_id=None, technology_id=None, datasource_id=None) -> bool` — same `EXISTS` pattern over `DataSource.status == DataSourceStatus.indexing`, scoped similarly (technology scope joins through `frameworks`)

## 2. Tier 1 — delete guards (backend/app/api/v1/admin.py)

- [x] 2.1 `delete_content`: raise `ValidationError` if `item.generation_status == GenerationStatus.generating`
- [x] 2.2 `delete_framework`: raise `ValidationError` if `has_generating_lesson(framework_id=...)` or `has_indexing_dataset(framework_id=...)`
- [x] 2.3 `delete_technology`: raise `ValidationError` if `has_generating_lesson(technology_id=...)` or `has_indexing_dataset(technology_id=...)`
- [x] 2.4 `delete_datasource`: raise `ValidationError` if `ds.status == DataSourceStatus.indexing`

## 3. Tier 2 — schema (models + migration)

- [x] 3.1 Add nullable `deleted_at: DateTime` column to `Technology`, `Framework`, `ContentItem` in `backend/app/models/content.py`
- [x] 3.2 Generate the Alembic migration (`512ce3417249_add_deleted_at_to_technologies_.py`), review, `alembic upgrade head` — also fixed a pre-existing gap where `app/models/__init__.py` didn't import the `engagement` module, which would have made autogenerate try to drop those tables
- [x] 3.3 Add `TRASH_RETENTION_DAYS: int = 30` to `backend/app/core/config.py`

## 4. Tier 2 — repository: soft-delete, restore, purge, learner-safe filters

- [x] 4.1 Replace the hard `db.delete(...)` with `soft_delete_technology`/`soft_delete_framework`/`soft_delete_content`, cascading via bulk `UPDATE` — only touching descendants still live (`deleted_at IS NULL`), so an independently-trashed descendant keeps its own timestamp
- [x] 4.2 Add `restore_technology`/`restore_framework`/`restore_content`, clearing `deleted_at` on the target and on descendants within a tolerance window of the same cascade timestamp
- [x] 4.3 Add `purge_technology`/`purge_framework`/`purge_content` (hard-delete via existing cascade)
- [x] 4.4 Add `list_trash(db)` returning every soft-deleted technology/framework/lesson
- [x] 4.5 Added `deleted_at IS NULL` to `list_technologies`, `get_technology`, `get_technology_by_slug`, `list_frameworks`, `get_framework`, `list_content`, `get_content` (with `include_deleted` escape hatch for trash operations), plus the direct-query call sites in `roadmap.py`, `datasource_service.py` (search), and `progress.py` (`_require_lesson`)

## 5. Tier 2 — admin trash routes

- [x] 5.1 `GET /admin/trash` → `list_trash`
- [x] 5.2 `POST /admin/trash/{kind}/{id}/restore`
- [x] 5.3 `DELETE /admin/trash/{kind}/{id}` (purge)

## 6. Tier 2 — startup retention purge

- [x] 6.1 Added to `backend/app/main.py`'s lifespan, alongside the existing orphaned-dataset recovery
- [x] 6.2 Purge only touches top-of-hierarchy expired rows per pass (technologies first, then frameworks not already covered by an expired technology, then lessons not already covered by an expired framework) to avoid double-purge no-ops

## 7. Frontend

- [x] 7.1 Added `listTrash`/`restoreTrashItem`/`purgeTrashItem` to `admin-service.ts`
- [x] 7.2 New `/admin/trash` page (list, Restore, "Delete forever"), linked from the admin sidebar
- [x] 7.3 Existing delete-confirmation flows already surface backend error messages generically via `extractError` — the new Tier 1 422 message needed no additional frontend change

## 8. Backend tests

- [x] 8.1 Tier 1: lesson/framework/technology/datasource delete rejected while generating/indexing; succeeds once not in progress
- [x] 8.2 Tier 2: deleting a lesson soft-deletes it and hides it from a learner's `GET /content/items/{id}`
- [x] 8.3 Tier 2: deleting a technology soft-deletes it and every framework/lesson beneath it
- [x] 8.4 Tier 2: restoring a technology restores its cascaded descendants but not an independently-trashed framework (this test caught a real bug — the initial cascade implementation overwrote independently-trashed descendants' `deleted_at`, fixed in repository)
- [x] 8.5 Tier 2: purging a trashed lesson permanently removes it; purging a non-trashed item is rejected
- [x] 8.6 Tier 2: `GET /admin/trash` lists items; non-admin is rejected
- [x] 8.7 Tier 2: a learner's `LessonNote`/`LessonBookmark`/`LessonProgress` rows survive a soft-delete-then-restore cycle unchanged
- [x] 8.8 Full suite passes: 66/66 unit tests (`cd backend && PYTHONPATH=. uv run pytest -q -m "not integration"`)

## 9. Verification

- [x] 9.1 `python -m py_compile` on all touched files
- [x] 9.2 Rebuilt backend + frontend via `docker compose up -d --build`; both healthy
- [x] 9.3 Live smoke test against the running stack: created a throwaway technology/framework, soft-deleted it, confirmed it vanished from the normal admin list and appeared in `/admin/trash`, restored it, confirmed it reappeared, then deleted+purged it for real cleanup. Also confirmed the Tier 1 guard live: a technology with a `generating` lesson underneath returned 422 and was not deleted. Cleaned up all throwaway test data/users afterward.

## 10. Wrap-up

- [x] 10.1 Update `CHANGELOG.md`
- [ ] 10.2 Run `/opsx:archive` to merge the delta specs into `openspec/specs/admin-content/spec.md`, `openspec/specs/rag-grounding/spec.md`, `openspec/specs/learning/spec.md`, and the new `openspec/specs/content-trash/spec.md` once merged
