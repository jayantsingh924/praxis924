# 0005. Content pool as a portable Markdown+YAML export/import, decoupled from the live DB

**Status:** Accepted
**Date:** 2026-06

## Context
Curriculum (published lessons) lives in Postgres, tied to one running instance. The project wants
curriculum to be shareable and growable *across* instances/forks — e.g. seeding a fresh instance
with existing lessons, or letting a contributor build lessons offline and hand them over — without
requiring direct database access or a running backend on both ends.

## Decision
Add a **content pool**: `pool_service.py` exports published lessons to a git-friendly folder of
Markdown (lesson content) + quiz YAML (exercises), compatible with the DevPedia format. Import is
idempotent — re-importing the same pool doesn't duplicate lessons. Exposed via admin
Export/Import buttons, standalone CLIs (`app.scripts.{export,import,validate}_pool`), and an
opt-in `SEED_POOL_DIR` for bootstrapping a new instance from a pool at startup.

## Alternatives considered
- **Database dump/restore (`pg_dump`)** — captures everything but is Postgres-version-coupled,
  opaque to diff/review in a PR, and includes data (users, progress) that shouldn't travel between
  instances. Rejected because curriculum specifically needed to be shareable independent of
  instance-specific data.
- **Direct DB-to-DB sync/replication** — requires network access between instances and doesn't
  produce a human-reviewable artifact; a folder of Markdown can be code-reviewed like any other
  content change.

## Consequences
- The content pool is a **derived export**, not a live datastore the app reads from at request
  time — the running app always serves from Postgres; the pool folder is only consulted during
  explicit export/import/seed operations.
- Import must stay idempotent as the pool format evolves, or repeated imports risk duplicating
  content — this is a standing constraint on any future change to `pool_service.py`.
- See [docs/features/content-pool.md](../features/content-pool.md) for the full format and CLI
  usage.
