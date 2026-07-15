> **STATUS (2026-07-13):** Phases 2 (docs), 3 (indexes), 5 (timestamps) are **done & verified**.
> Phases 4 (mixins), 6 (enums), 7 (JSON), 8 (renames) are **deferred** — tracked in
> [`docs/backlog.md`](../../../docs/backlog.md) to be picked up as separate, individually-verified
> passes. This change stays **active** until those land (or until we split them into their own changes).

## 1. Baseline & safety net

- [ ] 1.1 Confirm the local Docker DB is up and `alembic current` matches the true head (`545db093ed12`); note it so we can `downgrade` back if needed.
- [ ] 1.2 Confirm CI's migration-drift check command (`scripts/check_migration_drift.sh`) runs locally so we can self-check after each phase.
- [ ] 1.3 Establish the reversibility ritual for every migration in this change: `alembic upgrade head` → `alembic downgrade -1` → `alembic upgrade head`, all clean, before moving on.

## 2. Docs — pre-refresh (capture current truth)

- [x] 2.1 Rewrote `docs/architecture/database-design.md` to match the current schema: added `chat_audit_log`, the Lucy grounding columns on `chat_sessions`/`chat_messages`, `users.topper_socratic_opt_in`, `content_items.glossary`, the `deleted_at` soft-delete columns; updated the migration chain to the true head (`c2d3e4f5a6b7`); refreshed the ERD (audit-log node + grounding/attempt edges); noted the new FK indexes. (Table stays singular `chat_audit_log` until the Phase 8 rename lands.)
- [x] 2.2 Added a "Schema conventions" section capturing UUID PKs, timezone-aware timestamps + DB defaults, FK delete rules + indexing, JSONB-variant payloads, plural/consistent naming, and enums-in-transition (target: validated strings).

## 3. Additive migrations (safe, reversible)

- [x] 3.1 Added `index=True` to `chat_sessions.user_id` (`models/chat.py`).
- [x] 3.2 Added indexes to the un-indexed FKs: `content_items.created_by`, `notifications.actor_id`, `lesson_contributions.reviewer_id`, `lesson_citations.chunk_id`, `lesson_citations.data_source_id`.
- [~] 3.3 DEFERRED: hnsw ANN index on `content_chunks.embedding`. Reason: unit tests run on SQLite via `create_all` (can't build hnsw), and the CI drift check runs `alembic check` which mis-compares pgvector opclass indexes → false drift. The audit graded this "acceptable at current scale." Split into a dedicated follow-up that adds `include_object`/comparison config to `migrations/env.py` (or an events-based PG-only index) so it doesn't destabilize the test/drift path. Tracked separately, not in this change.
- [x] 3.4 Hand-write ONE Alembic migration for the 3.1–3.2 B-tree indexes (down_revision = `545db093ed12`), using the default `ix_<table>_<column>` names so it matches model metadata (no custom naming_convention in `core/database.py`); `downgrade` drops them. Run the reversibility ritual.

## 4. Mixin refactor (pure Python, no DDL)

- [ ] 4.1 Add `UUIDPrimaryKeyMixin` (the `id` column) and `TimestampMixin` (`created_at`/`updated_at`) — a new `models/mixins.py` (with the copyright header). Column definitions must be byte-identical to what they replace.
- [ ] 4.2 Adopt the mixins across every model in `models/`, removing the copy-pasted `id`/`created_at`/`updated_at` declarations.
- [ ] 4.3 Run the drift check — it MUST report no pending migration (the refactor changed no DDL). If it wants a migration, a column def diverged; fix until clean.

## 5. Timezone-aware timestamps

- [x] 5.1 Switched every `DateTime` column across all 12 model files to `DateTime(timezone=True)` with `server_default=func.now()` (+ tz-aware Python `default` kept so ORM inserts still populate immediately; `onupdate` on `updated_at`). Deprecated `datetime.utcnow` default removed.
- [x] 5.2 Migration `c2d3e4f5a6b7` alters all ~50 timestamp columns to `timestamptz` via `... TYPE timestamptz USING <col> AT TIME ZONE 'UTC'` (lossless), adds `server_default now()` on defaulted columns; `downgrade` reverts type + drops the DB default.
- [x] 5.3 Verified up→down→up against the live DB (types confirmed via information_schema) and `alembic check` reports no drift.
- NOTE: implemented WITHOUT a `TimestampMixin` — the timestamp columns aren't uniform (indexed/nullable variants, many tables have only `created_at`), so forcing a single mixin would change schema. Timestamps are standardized in *definition*; the mixin dedup is Phase 4 (`id` only, cleanly).
- [x] 5.4 APP-CODE FOLLOWUP (2026-07-14): making columns `timestamptz` broke every `datetime.utcnow()` (naive) that subtracts/compares against a value read from those columns — surfaced as a 500 on `/activity/heartbeat` (`now - last_seen_at`). Swept all app code (13 files: activity, user/notification/progress/content/engagement repos, generation_workflow, admin*, auth, contributions, engagement) `datetime.utcnow()` → `datetime.now(timezone.utc)`. Verified heartbeat now 200. **Lesson: schema-level migration verification (up/down + drift) is NOT enough — must also grep app code for naive-datetime arithmetic against changed columns and drive the affected flows.**

## 6. Enum → validated strings

- [ ] 6.1 Inventory native `Enum(PyEnum)` columns (e.g. `ContentStatus`, `LearningLevel`, `IssueReportReason`, difficulty/path_type where native). Keep the `PyEnum` classes in code as the source of allowed values.
- [ ] 6.2 Change those model columns to `String(<len>)`; ensure the corresponding Pydantic schemas / service logic validate the value against the enum (add validation where the native type was previously the only guard).
- [ ] 6.3 Migration: `ALTER COLUMN ... TYPE varchar USING <col>::text` for each, then `DROP TYPE <enumname>`. `downgrade` recreates the enum type and casts back.
- [ ] 6.4 Run the reversibility ritual; confirm the API still rejects an out-of-set value (now at the app layer) with a test.

## 7. JSON column consistency

- [ ] 7.1 Convert `content_items.glossary` and `exercises.options` (`models/content.py`) from `Text`+`json.dumps` to `JSON().with_variant(JSONB, "postgresql")`; update the read/write sites that currently `json.dumps`/`json.loads` them.
- [ ] 7.2 Fix the misleading in-code comment claiming no JSON column type is used.
- [ ] 7.3 Migration: `ALTER COLUMN ... TYPE jsonb USING <col>::jsonb` (guard against any non-JSON legacy rows); reversible downgrade to `text`. Run the ritual.

## 8. Breaking renames (last — one atomic task each)

- [ ] 8.1 Rename `engagement` models' `content_id` → `lesson_id` (`models/engagement.py`): update the model + all repository/service references + any frontend field/type. Migration `op.alter_column(... new_column_name="lesson_id")`; reversible.
- [ ] 8.2 Rename table `chat_audit_log` → `chat_audit_logs`: update `__tablename__` (`models/chat_audit_log.py`) + `chat_audit_log_repository` queries. Migration `op.rename_table`; reversible.
- [ ] 8.3 Decide per design Open Question whether to also rename `lesson_progress`/`lesson_time_spent` — default: leave as-is unless we agree otherwise. If renamed, same atomic model+refs+migration pattern.
- [ ] 8.4 Grep the whole repo (backend + frontend) for each old identifier to confirm zero stale references remain.

## 9. Docs — final sync & verification

- [ ] 9.1 Update `database-design.md` again for everything this change introduced (renames, new indexes, timestamp/enum/JSON changes, new migration head).
- [ ] 9.2 Rebuild backend + run backend tests (`uv run pytest -q` on the git-checkout machine — pytest isn't in the runtime image) and the frontend build (type-check gate is ON).
- [ ] 9.3 Run the drift check one final time — must be clean (models ↔ migrations in sync).
- [ ] 9.4 Manually smoke-test the app: a learner flow (view lesson, submit exercise, chat with Lucy), and an admin flow (a status/enum-bearing action), confirming nothing regressed from the enum→string or rename work.
- [ ] 9.5 Sync the `database-conventions` delta spec into `openspec/specs/` (`/opsx:sync`) and archive the change after manual verification passes.
