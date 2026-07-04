#!/usr/bin/env bash
# Praxis924 — restore a full database backup into the running stack.
# Usage:  scripts/db-restore.sh backups/praxis924_YYYYMMDD_HHMMSS.sql.gz
# The stack must be up (docker compose up -d) and the DB reachable. The dump was
# taken with --clean --if-exists, so it drops+recreates objects safely.
set -euo pipefail
cd "$(dirname "$0")/.."
DUMP="${1:-backups/latest.sql.gz}"
[ -f "$DUMP" ] || { echo "Dump not found: $DUMP"; exit 1; }
echo "Waiting for DB..."
until docker compose exec -T db sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"' >/dev/null 2>&1; do sleep 2; done
echo "Restoring $DUMP ..."
gunzip -c "$DUMP" | docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=0 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' >/dev/null
echo "Restore complete. Restart backend so it picks up the data:  docker compose restart backend"
