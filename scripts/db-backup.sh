#!/usr/bin/env bash
# Praxis924 — full database backup.
# Dumps the ENTIRE Postgres DB (users, technologies/frameworks, all lessons incl.
# drafts, sections, exercises, progress, contributions, pgvector embeddings) to a
# gzipped SQL file under ./backups. This file — plus the repo folder — is all you
# need to move the project without losing data.  Copyright (c) 2026 Jayant Singh.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
TS=$(date +%Y%m%d_%H%M%S)
OUT="backups/praxis924_${TS}.sql.gz"
echo "Backing up database -> $OUT"
docker compose exec -T db sh -c \
  'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --no-privileges --clean --if-exists' \
  | gzip > "$OUT"
ln -sf "$(basename "$OUT")" backups/latest.sql.gz 2>/dev/null || true
echo "Done: $OUT ($(du -h "$OUT" | cut -f1))"
echo "Keep the ./backups folder with the project when you move it."
