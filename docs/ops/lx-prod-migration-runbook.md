# Runbook — Learner Architecture production data migration (hierarchy Item 1)

**What:** re-parent `Python ▸ fastapi` under `Python ▸ Web Development` **and** `JavaScript ▸
react` under `JavaScript ▸ Frontend Development` on **production** (probed 2026-07-26: BOTH sit
flat on prod — the 2026-07-24 React re-parent ran on dev only), with a verified backup first and
a learner-data invariance proof after. Code half already deployed
(PR #25); this is the data half. Owner-approved 2026-07-26; sequenced **before** React P3.

**Where:** on the EC2 box (`ssh -i ~/.ssh/your-server-key.pem YOUR_SSH_USER@YOUR_SERVER_IP`), from the repo dir.

## 1. Verified backup (hard gate — do NOT proceed without it)

```bash
cd ~/praxis924   # the git clone CD deploys to (adjust to $DEPLOY_PATH)
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
docker compose exec -T db pg_dump -U postgres -Fc practiceai > ~/backups/practiceai-$STAMP.dump
# VERIFY, not just create: restore into a scratch DB and count the crown-jewel tables
docker compose exec -T db createdb -U postgres verify_restore
docker compose exec -T db pg_restore -U postgres -d verify_restore < ~/backups/practiceai-$STAMP.dump
docker compose exec -T db psql -U postgres -d verify_restore -c \
  "SELECT (SELECT count(*) FROM users), (SELECT count(*) FROM lesson_progress),
          (SELECT count(*) FROM exercise_attempts), (SELECT count(*) FROM content_items);"
# Compare against the live DB (same query on practiceai). Counts must match exactly.
docker compose exec -T db dropdb -U postgres verify_restore
```

## 2. Before-snapshot (invariance baseline)

```bash
docker compose exec -T db psql -U postgres -d practiceai -c "
SELECT 'users' k, count(*) v FROM users
UNION ALL SELECT 'lesson_progress', count(*) FROM lesson_progress
UNION ALL SELECT 'lesson_progress_completed', count(*) FROM lesson_progress WHERE completed
UNION ALL SELECT 'exercise_attempts', count(*) FROM exercise_attempts
UNION ALL SELECT 'exercise_attempts_orphaned', count(*) FROM exercise_attempts WHERE exercise_id IS NULL
UNION ALL SELECT 'content_items', count(*) FROM content_items
UNION ALL SELECT 'content_published', count(*) FROM content_items WHERE status='published'
UNION ALL SELECT 'exercises', count(*) FROM exercises
UNION ALL SELECT 'lesson_bookmarks', count(*) FROM lesson_bookmarks
UNION ALL SELECT 'lesson_notes', count(*) FROM lesson_notes
UNION ALL SELECT 'notifications', count(*) FROM notifications
UNION ALL SELECT 'chat_messages', count(*) FROM chat_messages
ORDER BY 1;" | tee /tmp/lx-before.txt
```
XP / streaks / unlocks / recommendations / resume / roadmap are all **derived** from these base
tables by the Learning State Model (ADR 0021) — base-table invariance covers them. Spot-check
one real learner's `GET /learner/state` before and after anyway (same JSON expected).

## 3. Migration (idempotent; dry-run first, always)

```bash
docker compose exec -T backend python -m app.scripts.reparent_canonical_hierarchy        # dry run
docker compose exec -T backend python -m app.scripts.reparent_canonical_hierarchy --commit
```
The script refuses unexpected states (fastapi soft-deleted, branch holding paths, foreign parent)
and restores/creates the `web-development` branch — a soft-deleted leftover branch silently hides
the whole subtree from the projection (bitten on dev, 2026-07-26).
Rollback (one row per item; the script prints the exact statement per leaf):
`UPDATE domains SET parent_domain_id = NULL WHERE id = '<leaf-id>';`

## 4. After-snapshot + invariance proof

Re-run the §2 query into `/tmp/lx-after.txt`; `diff /tmp/lx-before.txt /tmp/lx-after.txt` must be
**empty** — the migration touches exactly one `domains.parent_domain_id` (plus possibly one
`deleted_at`), never a learner or content row.

## 5. Content validation (CCSS / integrity / audit)

```bash
docker compose exec -T backend python -m app.scripts.validate_curriculum
docker compose exec -T backend python -m app.scripts.validate_pool
docker compose exec -T backend python -m app.scripts.path_quality_report   # spot-check output
```

## 6. Projection verification (from anywhere)

```bash
curl -s https://example.com/api/v1/content/technologies/python/domains   # fundamentals + web-development ▸ fastapi
curl -s https://example.com/api/v1/content/domains/python/web-development/fastapi
curl -s "https://example.com/api/v1/content/search?q=fastapi"            # 4-level breadcrumbs
curl -so /dev/null -w '%{http_code}' https://example.com/api/v1/content/technologies/python/frameworks  # 404
```
Then the browser walkthrough: guest browse Python → Web Development → FastAPI → path → lesson;
same for JavaScript → Frontend Development → React; login demo learner → dashboard resume,
continue, roadmap, search, notifications, progress — desktop + 375px.

**Do not** run `docker compose down -v`, hand-edit tracked files, or push anything to `main`
during the window (a docs push redeploys prod — CLAUDE.md).
