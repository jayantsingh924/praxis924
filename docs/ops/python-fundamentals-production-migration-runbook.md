# Runbook — Migrate Python Fundamentals to production

**Goal:** replace production's Python curriculum with the frozen Python Fundamentals content
(7 paths, 62 lessons, 248 sections, 619 exercises) from the canonical `content_pool`, faithfully
and reversibly.

**Mechanism:** `app.scripts.import_content_pool` — proven by a from-scratch rebuild + idempotency
test ([ADR 0015](../decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)).

> ⚠️ Production DB has **NO scheduled backups** and lives on the instance root volume
> (CLAUDE.md). Step 0 (`pg_dump`) is the ONLY safety net. Do not skip it, and do not proceed to
> Step 3 until the backup is verified.

---

## Prerequisites (MUST be true before Step 0)

These are the gaps between "the pool is proven locally" and "the migration can run on the box":

1. **The new code + content are on the box.** `import_content_pool.py`, `export_content_pool.py`,
   and `content_pool/python/fundamentals/*.json` are currently only in the local working dir.
   They must be **committed to the GitHub repo on `main`** and **deployed via CD** (`git reset
   --hard origin/main` + `docker compose up -d --build`), so the box's backend container has the
   script and `/app/content_pool/...` (mounted read-only). Nothing below works until this ships.
   - Verify on the box: `docker compose exec backend ls /app/content_pool/python/fundamentals`
     shows the 5 JSON files, and `docker compose exec backend python -c "import app.scripts.import_content_pool"`
     succeeds.
2. **A shell on the production box** (SSH), run from the server directory that holds the compose
   stack. Every command below runs **on the box**, inside/against its containers.
3. **A maintenance window.** The delete → import is not instant; run when learner traffic is low.
   Consider pausing CD (don't push to `main`) during the window so a deploy can't restart mid-migration.

---

## Step 0 — Backup, and verify the backup

```bash
# On the box, from the compose dir:
TS=$(date +%Y%m%d-%H%M%S)
docker compose exec -T db pg_dump -U postgres -Fc practiceai > ~/praxis924-backup-$TS.dump
ls -lh ~/praxis924-backup-$TS.dump                      # non-zero size
# Verify it restores into a scratch DB (proves the dump is good BEFORE we delete anything):
docker compose exec -T db bash -c "dropdb -U postgres --if-exists restore_check; createdb -U postgres restore_check"
docker compose exec -T db bash -c "pg_restore -U postgres -d restore_check --no-owner" < ~/praxis924-backup-$TS.dump
docker compose exec -T db psql -U postgres -d restore_check -t -A -c "SELECT count(*) FROM content_items"
docker compose exec -T db psql -U postgres -q -c "DROP DATABASE restore_check"
```
**Gate:** backup file exists, non-zero, and restored into `restore_check` without error. If not,
STOP — do not proceed.

## Step 1 — Inventory what will change (read-only)

```bash
docker compose exec -T db psql -U postgres -d practiceai -t -A -F' | ' -c "
SELECT t.slug, count(DISTINCT f.id) AS paths, count(DISTINCT ci.id) AS lessons
FROM technologies t
LEFT JOIN domains d ON d.technology_id=t.id AND d.deleted_at IS NULL
LEFT JOIN frameworks f ON f.domain_id=d.id AND f.deleted_at IS NULL
LEFT JOIN content_items ci ON ci.framework_id=f.id AND ci.deleted_at IS NULL
WHERE t.deleted_at IS NULL GROUP BY t.slug;"
```
Record the current Python row. This is what the delete removes and the import replaces.

## Step 2 — Delete the old Python subtree

Import upserts by slug, so it UPDATES matching rows — but old lessons with slugs NOT in the pool
would survive as orphans. Deleting the Python technology first guarantees prod == pool exactly.
FK cascade removes domains → frameworks → lessons → sections → exercises.

```bash
# Confirm the target slug first (from Step 1). Then, in a transaction:
docker compose exec -T db psql -U postgres -d practiceai -c "
BEGIN;
DELETE FROM technologies WHERE slug = '<PYTHON_SLUG_FROM_STEP_1>';
-- inspect the row count, then:
COMMIT;"
```
**Gate:** exactly one technology deleted. If the count is wrong, `ROLLBACK`.

## Step 3 — Import from the pool

```bash
docker compose exec -T backend python -m app.scripts.import_content_pool \
  /app/content_pool/python/fundamentals --status published
# expect: {'technologies':1,'domains':1,'frameworks':7,'lessons':62,'sections':248,'exercises':619}
```

## Step 4 — Verify counts against the pool

```bash
docker compose exec -T db psql -U postgres -d practiceai -t -A -F' | ' -c "
SELECT 'paths', count(*) FROM frameworks f JOIN domains d ON d.id=f.domain_id JOIN technologies t ON t.id=d.technology_id WHERE t.slug='python' AND f.deleted_at IS NULL
UNION ALL SELECT 'lessons', count(*) FROM content_items WHERE deleted_at IS NULL AND status='published'
UNION ALL SELECT 'sections', count(*) FROM lesson_sections
UNION ALL SELECT 'exercises', count(*) FROM exercises
UNION ALL SELECT 'answer-in-options', count(*) FROM exercises e WHERE lower(trim(e.answer)) = ANY(SELECT lower(trim(o)) FROM jsonb_array_elements_text(e.options::jsonb) o);"
# expect: paths=7, lessons=62, sections=248, exercises=619, answer-in-options=619
```
**Gate:** all five match. If not, restore (see Rollback).

## Step 5 — Spot-check the live UI

Open the site and confirm, as a learner:
- `Python Basics` → a lesson renders 4 sections + exercises
- `Object-Oriented Programming` → advanced lessons present, sections coherent
- `Best Practices and Code Review` → professional-level content, no intro-level leakage
- One exercise is answerable and grades correctly

## Step 6 — Done

Lessons imported with `status=published`, so they are already learner-visible. No separate publish
step. Re-enable CD (resume pushing to `main`) if it was paused.

---

## Rollback (any gate fails)

```bash
# Stop the backend FIRST — DROP DATABASE fails while it holds connections.
docker compose stop backend
docker compose exec -T db psql -U postgres -q -c "DROP DATABASE practiceai; CREATE DATABASE practiceai"
docker compose exec -T db bash -c "pg_restore -U postgres -d practiceai --no-owner" < ~/praxis924-backup-<TS>.dump
docker compose start backend
```
Because the import is idempotent and the delete is one transaction, the only true failure surface
is a partial/manual error — and the Step 0 backup restores the pre-migration state exactly.

---

## Reuse for future technologies

Every future technology (C, FastAPI, React, …) follows this identical runbook — only the pool
directory (`content_pool/<tech>/<domain>/`) and the target slug change. The mechanism is fixed.
