# SRE Troubleshooting Playbook

This playbook provides operational recovery guidelines for the Praxis924 production systems.

---

## Play 1: Out of Memory (OOM) Recovery

### Symptoms
- Next.js frontend builds fail or crash silently with exit code `137`.
- System commands run sluggishly or return `fork: Cannot allocate memory`.
- `/var/log/syslog` contains `Out of memory: Killed process`.

### Resolution Steps
1. **Analyze memory usage**:
   ```bash
   free -h
   top -o %MEM
   ```
2. **Increase Swap Space** (if memory pressure is high on a 2GB RAM instance):
   ```bash
   sudo swapoff -a
   sudo fallocate -l 4G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   ```
3. **Upgrade EC2 Instance**:
   If application workload demands permanently exceed resources, upgrade from `t3.micro` to `t3.small` (2GB RAM) or `t3.medium` (4GB RAM) via AWS EC2 console.

---

## Play 2: EC2 EBS Volume Expansion

### Symptoms
- `df -h` shows `/dev/root` or `/` partition is at 100% capacity.
- PostgreSQL throws `No space left on device` writes errors.

### Resolution Steps
1. **Increase Volume Size in AWS Console**:
   - Go to AWS Console -> EBS Volumes -> Select Volume -> Modify.
   - Set the new size (e.g. 50 GiB).
2. **Expand Partition inside OS**:
   Identify the partition names:
   ```bash
   lsblk
   ```
   Expand the root partition (usually partition 1 of loop or nvme):
   ```bash
   sudo growpart /dev/nvme0n1 1
   ```
3. **Resize Filesystem**:
   ```bash
   sudo resize2fs /dev/nvme0n1p1
   ```
4. **Verify**:
   ```bash
   df -h
   ```

---

## Play 3: Database Restore Execution

### Symptoms
- Data corruption, accidental deletions, or migrating setup to another VM.

### Resolution Steps
1. **Locate Backups**:
   Look inside the `/opt/praxis924/backups` directory for daily `.sql.gz` files.
2. **Run Restore Script**:
   ```bash
   cd /opt/praxis924
   ./scripts/db-restore.sh backups/praxis924_20260704_171940.sql.gz
   ```
3. **Rebuild Application State**:
   After database restoration, restart the backend so the application picks up refreshed database tables:
   ```bash
   sudo docker compose restart backend
   ```

---

## Play 4: Nginx Rate Limit Checking & Logging

### Symptoms
- API calls return `429 Too Many Requests`.

### Resolution Steps
1. **Check Nginx access and error logs**:
   ```bash
   sudo tail -n 100 /var/log/nginx/error.log
   ```
   Look for lines containing `limiting requests, excess: ... zone: api_limit_zone`.
2. **Adjust Rate Limit Zones**:
   If rate limiting is too strict, edit `/opt/praxis924/docs/ops/nginx/praxis924.conf`, increase the rate parameter (e.g. from `20r/s` to `50r/s`), reload Nginx:
   ```bash
   sudo nginx -t && sudo systemctl reload nginx
   ```

---

## Play 5: Unstamped or Drifted Database Recovery

### Symptoms
- The CD workflow's migration pre-flight step fails with `[ABORT] Target database has no
  alembic_version row (unstamped)`, blocking the deploy before `alembic upgrade head` runs.
- Manually running `alembic upgrade head` crashes with `psycopg.errors.DuplicateColumn` or
  `UndefinedTable` — a sign the database's real schema and its Alembic version stamp disagree.
- Root cause: Praxis924 uses a hybrid schema strategy (see CLAUDE.md) — new **tables** are
  created by `Base.metadata.create_all()` on startup, while **altering** an existing table needs
  an Alembic migration. A database that was ever built fresh via `create_all()` alone (e.g. a
  brand-new dev environment, or a restore that skipped `alembic stamp`) can end up with the
  *target* schema but zero migration history, which is exactly the state `alembic upgrade head`
  can't safely reconcile on its own.

### Resolution Steps
1. **Confirm the database really is unstamped** (don't skip this — the pre-flight check can only
   tell you "no alembic_version row", not why):
   ```bash
   docker compose exec db psql -U postgres -d "$POSTGRES_DB" -c "SELECT * FROM alembic_version;"
   ```
   If this errors with `relation "alembic_version" does not exist`, the database is unstamped.
2. **Determine which of the two real states you're in** by comparing the actual schema against
   what the migration chain expects. For each migration newer than the last one you're confident
   was actually run, check whether its target column/table already exists:
   ```bash
   docker compose exec db psql -U postgres -d "$POSTGRES_DB" -c "\d <table_from_migration>"
   ```
   Repeat for every migration between the suspected last-known-good revision and `head`
   (`docker compose exec backend alembic heads` shows the current head).
3. **Case A — schema already matches head exactly** (every column/table from every migration is
   present): stamp the database without touching data or running any DDL:
   ```bash
   docker compose exec backend alembic stamp head
   ```
   This is the common case for a database whose tables were all created via `create_all()` before
   Alembic tracking was ever set up for it, or after a volume was rebuilt from a `create_all()`-only
   bootstrap.
4. **Case B — schema is genuinely behind** (some migrations' columns/tables are missing): run the
   pending migrations directly, outside of the blocked CD run:
   ```bash
   docker compose exec backend alembic upgrade head
   ```
   Re-run step 1 afterward to confirm the database is now both schema-current and stamped.
5. **Never guess under CD pressure.** If you can't tell which case you're in from steps 1–2, stop
   and inspect further (or take a backup first via `scripts/db-backup.sh`) rather than running
   `alembic stamp head` speculatively — stamping a database whose schema does NOT actually match
   head will hide real drift instead of fixing it.
6. **Re-run the deploy** (`workflow_dispatch` on the `Deploy` workflow, or push again) once the
   database passes the pre-flight check locally.

---

## Play 6: Compose Volume-Identity Mismatch

### Symptoms
- `scripts/check_volume_identity.sh` (run by the `rebuild`/`db-reset` skills and the CD workflow)
  warns or aborts, listing a volume like `praxis924-main_pgdata` that doesn't match the
  Compose-pinned name `praxis924_pgdata`.
- After a rebuild, previously-visible users/lessons/progress appear to have vanished, while the
  app otherwise starts up fine (seed admin only, everything else empty).
- Root cause: `docker-compose.yml` pins explicit volume names (`praxis924_pgdata`,
  `praxis924_redisdata`, `praxis924_uploads`). If the Compose *project identity* used to originally
  create the stack differs from the current one (e.g. the checkout folder was ever named something
  else, like `praxis924-main`), `docker compose up` silently creates BRAND NEW, EMPTY volumes under
  the pinned names instead of erroring — the real data volume is still there, just orphaned and
  unused.

### Resolution Steps
1. **List volumes to find the orphan**:
   ```bash
   docker volume ls | grep -E "_pgdata|_redisdata|_uploads"
   ```
2. **Confirm which volume has the real data** (compare user counts, don't assume by name alone):
   ```bash
   docker run --rm -v <candidate_volume>:/var/lib/postgresql/data -e POSTGRES_PASSWORD=x \
     -d --name volcheck pgvector/pgvector:pg16
   docker exec volcheck psql -U postgres -d <dbname> -c "SELECT count(*) FROM users;"
   docker rm -f volcheck
   ```
3. **Stop the stack** (do not use `-v`, which would delete the empty volume currently in use —
   irrelevant either way, but avoid the habit):
   ```bash
   docker compose down
   ```
4. **Copy the real data into the volume Compose actually uses**, overwriting the empty one:
   ```bash
   docker run --rm -v <old_volume>:/from -v <new_pinned_volume>:/to alpine \
     sh -c "rm -rf /to/* /to/..?* /to/.[!.]* 2>/dev/null; cp -a /from/. /to/"
   ```
   Repeat for `redisdata`/`uploads` if they show the same split (usually low-stakes — cache and
   avatar uploads — but check).
5. **Bring the stack back up and verify**:
   ```bash
   docker compose up -d
   docker compose exec db psql -U postgres -d <dbname> -c "SELECT count(*) FROM users;"
   ```
6. **Leave the old, now-empty-of-purpose volume in place** as a backup until you've fully verified
   the restored data — don't delete it in the same session you did the recovery in.
7. **Going forward**, `scripts/check_volume_identity.sh` will catch this before it happens again,
   as long as the checkout's Compose project identity doesn't keep changing. If you intentionally
   renamed the project and want a genuinely fresh start, confirm through the guard's interactive
   prompt (local) or pass `--non-interactive` deliberately understanding it will proceed and create
   fresh volumes (CD).
