# Design — Database schema & convention standardization

## Context

Per the 2026-07-13 audit, the schema is fundamentally sound but inconsistent in places, and `database-design.md` has drifted (one table + ~13 columns + 4 migrations behind). The repo's schema rule (CLAUDE.md) is hybrid: **new tables** via `Base.metadata.create_all`, but **ALTERs to existing tables** via Alembic. Everything in this change touches *existing* tables, so it is almost entirely Alembic work, guarded by CI's migration-drift check (`scripts/check_migration_drift.sh`) and CD's pre-flight (`preflight_migration_check.py`). Production holds irreplaceable data (learner progress, chat history) on a separate EBS volume — every migration must be reversible and tested up+down before it can ship.

## Goals / Non-Goals

**Goals:**
- One consistent convention for timestamps, enums, ids, JSON, and naming.
- Close the concrete gaps: `chat_sessions.user_id` index, RAG ANN index, deprecated `datetime.utcnow`.
- Make `database-design.md` match the code again, and add a "conventions" section so it stays matched.
- Keep every learner-visible behavior and API shape identical.

**Non-Goals:**
- No new product features. No change to what the API returns.
- Not converting to native PG enums (explicitly chose strings + app validation).
- No data model redesign (the `users` comma-separated `focus_areas`/`roadmap_data` denormalization stays as-is — separate concern).

## Decisions

### 1. Phase by risk; breaking renames last
Order matters because a broken migration mid-chain is painful. Sequence:
1. **Docs refresh** — zero code risk, do first so the doc reflects *current* state before we change it, then update again at the end.
2. **Additive/safe migrations** — new indexes (`chat_sessions.user_id`, un-indexed FKs, `hnsw` on embedding). Purely additive, trivially reversible.
3. **Mixin refactor** — pure Python, no schema change (column definitions must be byte-identical to avoid a spurious migration).
4. **Timestamp type change** — `DateTime` → `DateTime(timezone=True)` + `server_default=func.now()`. One migration altering all timestamp columns.
5. **Enum → string** — cast native-enum columns to text, then drop the orphaned PG enum types.
6. **JSON columns** — `content_items.glossary`, `exercises.options` to the JSONB-variant pattern.
7. **Breaking renames** — `engagement.content_id` → `lesson_id`, table renames — code + migration together, done last so the risky cross-codebase churn lands on an otherwise-green base.

### 2. Timestamps: `server_default=func.now()`, not Python defaults
Move the default into the DB (`func.now()`), timezone-aware. This fixes the deprecation and makes inserts that bypass the ORM still get a timestamp. `updated_at` gets `onupdate=func.now()`. Migration uses `ALTER COLUMN ... TYPE timestamptz USING <col> AT TIME ZONE 'UTC'` (existing naive values are UTC by construction, so the cast is lossless).

### 3. Enum → string: cast to text, validate in the app
Native `Enum(PyEnum)` columns become `String` (length sized to the longest member). Validation moves to the Pydantic schemas / service layer (the `PyEnum` classes stay in code as the source of allowed values — just no longer bound to a DB type). Migration: `ALTER COLUMN ... TYPE varchar USING <col>::text`, then `DROP TYPE <enumname>`. Reversible downgrade recreates the type. Keeping the Python enums means app-level validation is unchanged in strictness.

### 4. Renames: model + migration + all references in one task each
Each rename is done atomically per identifier: update the model, add `op.alter_column`/`op.rename_table`, and fix every repository/service/frontend reference in the same task, so no intermediate state is broken. `engagement.content_id` → `lesson_id` is the widest (touches engagement repos/services + any frontend types). Table renames (`chat_audit_log` → `chat_audit_logs`) update `__tablename__` + `op.rename_table` + repository queries.

### 5. Mixins must not change emitted DDL
`UUIDPrimaryKeyMixin` (the `id` column) and `TimestampMixin` (`created_at`/`updated_at`) must reproduce the *exact* current column definitions so the mixin refactor emits no migration on its own (the timestamp change in phase 4 is the only intended DDL). Verify by running the drift check after the refactor.

## Risks / Trade-offs

- **Migration on populated prod tables** → Every migration tested up+down against the local Docker DB first; downgrades are real, not stubs. The timestamp cast is lossless (naive values are already UTC).
- **Missed reference in a rename** → grep-driven task checklist enumerates every hit; CI (backend tests + frontend build/type-check) catches a missed backend or TS reference. The `typescript.ignoreBuildErrors` gate is ON, so a stale frontend field name fails the build.
- **Enum→string loosens DB-level validation** → Accepted and intended (the chosen strategy); app-layer Pydantic validation is the enforcement point and is unchanged.
- **hnsw index build cost** → One-time; on the current small chunk volume it's negligible, and it's additive/reversible.
- **Scope creep** → The `users` denormalization and any behavioral change are explicitly out of scope.

## Migration Plan

- Land in the phase order above; one Alembic revision per logical step, each with a tested `downgrade`.
- After each phase: `alembic upgrade head` then `alembic downgrade -1` then `upgrade head` again against the local Docker DB to prove reversibility; run the drift check.
- **Rollback:** every revision is reversible; the branch can be reverted and `alembic downgrade` walks back. No destructive drops without a recreating downgrade.
- Ships via the normal GitHub → CD path (this dir isn't the deploy checkout); CD's migration pre-flight guards the prod DB.

## Open Questions

- Whether to build the `hnsw` index `CONCURRENTLY` (avoids a lock) — only matters at scale; default to a plain build now given small data, note it for later.
- Final plural form for `lesson_progress`/`lesson_time_spent` — keep as-is (they read as mass-noun tables) or force `_records` suffix? Leaning: rename only the clearly-inconsistent `chat_audit_log` → `chat_audit_logs`; leave the progress tables (revisit if it bothers us). Confirm during apply.
