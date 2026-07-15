# Standardize the database schema, conventions, and its documentation

## Why

A schema audit (2026-07-13) found the data layer is well-built (consistent UUID PKs, real FK constraints with deliberate delete rules, healthy reversible migrations) but has accumulated inconsistencies and one materially drifted doc. None are correctness bugs today, but together they raise the cost of every future change and make the schema harder to reason about: timezone-naive timestamps built on a deprecated API, a missing index on a hot query path, no ANN index for RAG, ~20× copy-pasted id/timestamp boilerplate, a mixed enum-storage strategy, inconsistent relationship/table naming, and a design doc that is a full table + ~13 columns + 4 migrations behind the code.

## What Changes

- **Timestamps:** convert every `DateTime` column to `DateTime(timezone=True)` with a `server_default=func.now()` (and `onupdate` for `updated_at`), replacing the deprecated Python-side `datetime.utcnow` default. **BREAKING** at the DB level (column type change on populated tables) — handled by migration.
- **Missing indexes:** add an index on `chat_sessions.user_id`; add indexes on the currently un-indexed FKs that are realistically filtered/joined (`content_items.created_by`, `notifications.actor_id`, `lesson_contributions.reviewer_id`, `lesson_citations.chunk_id`/`data_source_id`).
- **RAG ANN index:** add an `hnsw` (cosine opclass) index on `content_chunks.embedding` so similarity search stops full-scanning.
- **Shared mixins:** introduce `UUIDPrimaryKeyMixin` + `TimestampMixin` and adopt them across all models, eliminating the repeated boilerplate that caused the doc drift.
- **Enum storage → strings + app validation:** convert the native PG `Enum(...)` columns to `String` columns validated in Python (Pydantic/service layer), so the whole codebase uses one enum strategy that is cheap to evolve. **BREAKING** at the DB level — handled by migration (cast enum → text, drop the now-unused PG enum types).
- **Naming consistency (BREAKING, cross-codebase):** rename `engagement`'s `content_id` → `lesson_id` to match `progress`/`activity`/`challenge`; rename mass-noun/singular tables to plural (`chat_audit_log` → `chat_audit_logs`, and align `lesson_progress`/`lesson_time_spent` naming). Ripples through models, repositories, services, and the frontend; each rename gets a migration.
- **JSON consistency:** move `content_items.glossary` and `exercises.options` from `Text`+`json.dumps` to the same `JSON().with_variant(JSONB, "postgresql")` pattern used elsewhere; fix the misleading in-code comment claiming no JSON column type is used.
- **Documentation:** rewrite `docs/architecture/database-design.md` to match the current schema (add `chat_audit_logs`, all Lucy grounding columns, soft-delete `deleted_at`, `glossary`, `topper_socratic_opt_in`), refresh the migration chain to the true head, and regenerate the ERD. Add a short "schema conventions" section documenting the standardized rules so future models follow them.

## Capabilities

### New Capabilities

- `database-conventions`: the standardized, enforceable schema rules every model must follow — UUID primary keys via a shared mixin, timezone-aware timestamps with DB-side defaults, enum fields stored as validated strings, the JSONB-variant pattern for schemaless payloads, foreign-key indexing, and naming consistency. Codifies the standards so future models stay consistent and the design doc stays matched.

### Modified Capabilities

_None._ Beyond introducing the conventions capability, this is an internal refactor + documentation update. No user-facing product requirement changes — API request/response shapes and learner-visible behavior are unchanged. (The renames are internal identifiers; the timestamp/enum/index changes are storage-level.)

## Impact

- **Models:** all modules under `backend/app/models/` (mixins, timestamps, enum→string, indexes, JSON columns, the renames).
- **Migrations:** several new Alembic migrations (ALTERs to existing tables) — timestamp type change, enum→text casts + type drops, index additions, column/table renames. All must be reversible (`upgrade`+`downgrade`) and pass the CI migration-drift check.
- **Repositories / services:** anything referencing `content_id` (engagement), the renamed tables, or the enum columns by native-enum type.
- **Frontend:** any field names that change with the engagement rename (surface via `services/*-service.ts` / types).
- **Docs:** `docs/architecture/database-design.md` (full refresh + conventions section).
- **Risk:** these are ALTERs on populated tables + cross-codebase renames — the main risk is a missed reference or a non-reversible migration. Mitigated by phasing (safe/additive first, breaking renames last), running each migration up+down against the local Docker DB, and the CI drift guard. Production data (learner progress, chat history) must survive every migration — no destructive rewrites without a tested downgrade.
