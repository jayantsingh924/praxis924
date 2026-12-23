<!--
Praxis924 — moving the project without losing data.
Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
-->

# Migrating Praxis924 (no data loss)

## What lives where (read this first)
| Data | Where it actually lives | Travels with the repo folder? |
|------|-------------------------|-------------------------------|
| Users, technologies, frameworks, **all lessons (incl. drafts)**, sections, exercises, progress, contributions, **pgvector embeddings** | **Postgres** — in Docker volume `pgdata` | ❌ **NO** (volume is outside the folder) |
| `.env` (secrets, API keys, admin creds) | project folder | ✅ yes |
| Content pool (canonical curriculum JSON) | private `praxis924-core/content` checkout inside the project folder (gitignored; mounted via `CONTENT_POOL_DIR`) | ✅ yes if you copy the folder (or re-clone `praxis924-core`) — but it is curriculum only, not learner data |
| Redis cache, DBOS workflow state | Docker volumes | ❌ no — and **not needed** (rebuilt automatically) |

**Key point:** copying only the project folder loses the entire database. You must migrate the DB with a dump.

## What to skip (safe to exclude, saves the most space)
These are all regenerated automatically (by `docker compose up -d --build`, `npm install`, or `uv sync`)
— excluding them from the copy/zip is safe and shrinks it drastically:

| Folder/file | Why it's safe to skip |
|-------------|------------------------|
| `frontend/node_modules/` | Largest one by far. Rebuilt by `npm install` or the frontend Docker build. |
| `frontend/.next/` | Next.js build output/cache. Rebuilt by `npm run build` or the Docker build. |
| `backend/.venv/` | Python virtualenv (only exists if you've run the backend outside Docker). Rebuilt by `uv sync`. |
| `**/__pycache__/` | Compiled Python bytecode, auto-regenerated. |
| `.dbos/` | Local DBOS runtime scratch state, recreated on launch. |
| `.git/` | Only skip if you don't need commit history on the new machine — otherwise keep it. |

**Do NOT skip:** `.env` (secrets — git-ignored, so a plain `git clone` won't bring it either),
`praxis924-core/` (private engine + curriculum checkout, also git-ignored — or re-clone it on the new
machine), and everything under `backend/app/` and `frontend/src/` (actual source).

Quick copy that excludes all of the above (rsync, run from the project root):
```bash
rsync -av --progress \
  --exclude 'frontend/node_modules' --exclude 'frontend/.next' \
  --exclude 'backend/.venv' --exclude '__pycache__' --exclude '.dbos' \
  ./ /path/to/destination/
```

## Move procedure (full, lossless)

**On the OLD machine**
```bash
docker compose up -d            # stack must be running
bash scripts/db-backup.sh       # writes backups/praxis924_<timestamp>.sql.gz  (+ backups/latest.sql.gz)
```
Then copy the **whole project folder** (it now includes `.env`, `praxis924-core/`, and `backups/`) to the new machine.

**On the NEW machine**
```bash
cp .env.example .env            # ONLY if .env didn't come along — then refill keys/creds
docker compose up -d --build    # brings up an empty DB
bash scripts/db-restore.sh backups/latest.sql.gz
docker compose restart backend  # pick up the restored data
```
Open http://localhost:3000 — everything (courses, all lessons incl. drafts, users, progress, embeddings) is back exactly as it was.

## Notes
- The dump captures the `vector` (pgvector) extension and embedding columns, so RAG/embeddings restore intact.
- The **DBOS system DB** (`praxis924_dbos_sys`) is workflow bookkeeping and is recreated automatically — no need to migrate it.
- `.env` carries secrets — move it securely (or re-enter keys on the new machine). If `ADMIN_EMAIL`/`ADMIN_PASSWORD` differ on the new machine, the restored admin user (from the dump) still works with its original password.
- **Alternative (portable content only):** the canonical JSON pool (`praxis924-core/content`, mounted at `/app/content_pool`) can be loaded into any instance via admin content sync (`POST /api/v1/admin/sync/pull`) or `app.scripts.import_content_pool` — see [content-pool.md](../features/content-pool.md). This moves curriculum only — use it for sharing content, not as a full backup.
- Run `scripts/db-backup.sh` periodically; keep `backups/` with the project.
