# 0002. Hybrid schema evolution: `create_all` for new tables, Alembic for alterations

**Status:** Accepted
**Date:** 2026-06

## Context
Early on, any schema change meant telling developers to drop and rebuild the local database
(`docker compose down -v`). That's destructive and unworkable once there's a production database
with real learner progress and generated lesson content — a schema change can't imply data loss.

## Decision
Split schema evolution into two paths, applied automatically by which kind of change it is:
- **New tables**: `Base.metadata.create_all` (run in `main.py` on startup) creates them — just
  define the SQLAlchemy model and import it in `backend/app/models/__init__.py`. No migration file,
  no reset.
- **Altering an existing table** (add/drop column, change an enum): `create_all` cannot express
  this safely, so it goes through **Alembic** — `alembic revision --autogenerate` + `alembic
  upgrade head`. Existing databases are stamped at a baseline revision so upgrades apply cleanly.

CI enforces this: `scripts/check_migration_drift.sh` fails a PR if a model changed without a
matching migration. CD's `preflight_migration_check.py` aborts a deploy rather than run migrations
against a database whose Alembic stamp doesn't match its real schema.

## Alternatives considered
- **Alembic for every change, including new tables** — more ceremony than needed for the common
  case (a brand-new table has no data to migrate); rejected for velocity reasons.
- **`create_all` for everything, including alterations** — `create_all` only creates missing
  tables, it does not alter existing ones; using it for alterations would silently no-op instead
  of applying the change, which is worse than requiring a migration.
- **Keep the old "reset the DB for schema changes" rule** — works only in dev; would require a
  destructive downtime window on every prod schema change. Explicitly abandoned once a production
  database existed.

## Consequences
- Any new model module MUST be imported in `backend/app/models/__init__.py`, or it's invisible to
  both `create_all` and Alembic autogenerate — this has caused confusion before (see that file's
  own docstring warning).
- A DB whose Alembic stamp doesn't match its actual schema (unstamped, or drifted) will crash
  `alembic upgrade head` with `DuplicateColumn`/`UndefinedTable` instead of a clean no-op — recovery
  procedure lives in `docs/ops/sre-troubleshooting-playbook.md`, Play 5, not in this ADR.
- Developers must remember which bucket a change falls into; getting it wrong (altering a column
  and expecting `create_all` to pick it up) is a silent no-op, not an error, so CI's drift check is
  the actual safety net, not developer memory.
