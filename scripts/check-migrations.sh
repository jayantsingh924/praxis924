#!/usr/bin/env bash
# Run CI's migration-drift check locally. Uses a throwaway Postgres on port 5433,
# so your real database is never touched. The container is removed afterwards.
set -euo pipefail

NAME=praxis924_drift_check
docker rm -f "$NAME" >/dev/null 2>&1 || true
docker run -d --rm --name "$NAME" -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=drift \
  -p 127.0.0.1:5433:5432 pgvector/pgvector:pg16 >/dev/null
trap 'docker rm -f "$NAME" >/dev/null 2>&1' EXIT

# TCP check (-h): it only passes once Postgres has finished its first-run init.
until docker exec "$NAME" pg_isready -h 127.0.0.1 -U postgres -d drift >/dev/null 2>&1; do sleep 1; done

git fetch -q origin main 2>/dev/null || echo "(could not fetch origin/main, comparing with the local copy)"

cd backend
# 127.0.0.1, not localhost: the port is published on IPv4 only, and on Windows a "localhost"
# connection tries IPv6 first and can hang for minutes.
DATABASE_URL=postgresql+psycopg://postgres:postgres@127.0.0.1:5433/drift \
  uv run bash ../scripts/check_migration_drift.sh origin/main
