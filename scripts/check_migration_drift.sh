#!/usr/bin/env bash
# Praxis924 — CI migration-drift check (orchestration).
# Copyright (c) 2026 Jayant Singh. All Rights Reserved.
#
# Verifies that this PR's new Alembic migrations (if any) bring a database in
# line with this PR's SQLAlchemy models. Needed because backend/app/models/
# tables are created by create_all() (which always reflects CURRENT models,
# never a past state), not by Alembic — so diffing "PR models" against a
# database built by "PR create_all()" would trivially always match, and running
# `alembic upgrade head` against a truly empty database fails immediately
# (baseline tables were never created by a migration in the first place).
#
# Instead: check out the base branch, build ITS schema via create_all() (this is
# what any already-deployed environment's schema looks like), stamp the scratch
# DB at the base branch's migration head, then switch back to the PR's code and
# run `alembic upgrade head` (applying only migrations this PR added) followed
# by `alembic check` against the PR's models.
#
# Usage: scripts/check_migration_drift.sh <base-ref>
# Requires: DATABASE_URL env var pointing at a scratch Postgres reachable from
# both checkouts; full git history (fetch-depth: 0) so <base-ref> resolves.
set -euo pipefail

BASE_REF="${1:?usage: check_migration_drift.sh <base-ref>}"
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BASE_CHECKOUT="$(mktemp -d)"

cleanup() {
  (cd "$REPO_ROOT" && git worktree remove --force "$BASE_CHECKOUT") >/dev/null 2>&1 || rm -rf "$BASE_CHECKOUT"
}
trap cleanup EXIT

echo "==> Checking out base ref '$BASE_REF' for schema comparison"
(cd "$REPO_ROOT" && git worktree add --detach --quiet "$BASE_CHECKOUT" "$BASE_REF")

# Guard against a rare filesystem race where the checkout briefly isn't fully
# visible right after `git worktree add` returns (observed on Windows/NTFS
# under antivirus scanning; a cheap safety net everywhere else too).
for i in 1 2 3 4 5; do
  [ -d "$BASE_CHECKOUT/backend" ] && break
  sleep 1
done

echo "==> Reading base branch's migration head"
BASE_HEAD_REVISION="$(cd "$BASE_CHECKOUT/backend" && PYTHONPATH="$BASE_CHECKOUT/backend" python -c "
from alembic.config import Config
from alembic.script import ScriptDirectory
print(ScriptDirectory.from_config(Config('alembic.ini')).get_current_head())
")"
echo "    base head: ${BASE_HEAD_REVISION:-<none>}"

echo "==> Building base-branch schema via create_all()"
# Import the base checkout's application composition root, which registers the
# full model set used by its startup create_all(). Importing migrations/env.py
# alone is not equivalent: it may not load models imported transitively by
# app.main's routers.
(cd "$BASE_CHECKOUT/backend" && PYTHONPATH="$BASE_CHECKOUT/backend" python -c "
from sqlalchemy import text

try:
    from app.main import app
except ImportError as exc:
    raise RuntimeError(
        'Base app.main could not be imported; this check requires complete startup model registration. '
        'Refusing an app.models-only fallback that could produce false migration drift.'
    ) from exc
from app.core.database import Base, engine

# Mirrors app/main.py's lifespan: pgvector's 'vector' type must exist before
# create_all() can create any table with an embedding column.
with engine.connect() as conn:
    conn.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
    conn.commit()

Base.metadata.create_all(bind=engine)
")

cd "$REPO_ROOT/backend"

if [ -z "$BASE_HEAD_REVISION" ]; then
  echo "==> Base branch has no migrations yet; leaving scratch DB unstamped"
else
  echo "==> Stamping scratch DB at base branch's head ($BASE_HEAD_REVISION)"
  alembic stamp "$BASE_HEAD_REVISION"
fi

echo "==> Applying this PR's migrations and checking for drift"
python -m app.scripts.check_migration_drift
