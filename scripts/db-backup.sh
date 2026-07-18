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

# Verify before trusting it. A failed pg_dump still leaves a VALID ~20-byte empty
# gzip behind (the redirect creates the file regardless), which is indistinguishable
# from a real backup in a directory listing — and could be symlinked as `latest`.
# Two such files exist in prod's backups/ (2026-07-11, 2026-07-12). Deploy runs this
# with `|| true`, so a failure here is otherwise completely silent.
MIN_BYTES=10240
SIZE=$(stat -c %s "$OUT" 2>/dev/null || echo 0)
if ! gzip -t "$OUT" 2>/dev/null || [ "$SIZE" -lt "$MIN_BYTES" ]; then
  mv "$OUT" "$OUT.failed" 2>/dev/null || true
  echo "ERROR: backup is empty or corrupt (${SIZE} bytes, expected >= ${MIN_BYTES})." >&2
  echo "       Renamed to $OUT.failed; 'latest' left pointing at the last good dump." >&2
  exit 1
fi

ln -sf "$(basename "$OUT")" backups/latest.sql.gz 2>/dev/null || true

# Prune old backups: keep only last 7 days of backups to prevent host disk exhaustion
echo "Pruning backups older than 7 days..."
find backups/ -name "praxis924_*.sql.gz" -type f -mtime +7 -delete

echo "Done: $OUT ($(du -h "$OUT" | cut -f1))"
echo "Keep the ./backups folder with the project when you move it."
