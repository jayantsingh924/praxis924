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
- Root cause: Praxis924 uses a hybrid schema strategy (see [ADR 0002](../decisions/0002-hybrid-schema-migrations.md)) — new **tables** are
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

---

## Play 7: LLM Generation Is Slow (Provider Quota Cascade)

### Symptoms
- Lesson generation / AI Teacher chat / grading feels dramatically slower than usual, sometimes
  taking 30s–3min+ per call instead of a few seconds.
- Backend logs (`docker logs praxis924_backend_app`) show a repeating pattern: `Groq daily token
  quota exhausted; failing over` immediately followed by `NVIDIA NIM attempt 1 failed (The read
  operation timed out)` and/or `Gemini generation error: 429 RESOURCE_EXHAUSTED`, eventually
  landing on `LLM failover: hf answered after groq produced nothing`.
- Root cause: Groq's free tier caps at 100K tokens/day for `llama-3.3-70b-versatile` (much higher,
  500K/day, for `meta-llama/llama-4-scout-17b-16e-instruct` — see `GROQ_MODEL` in `.env`). Heavy
  generation load (esp. a bulk "generate-all") exhausts it, and every subsequent call then has to
  fail through NVIDIA (frequently a slow ~90s timeout or free-tier-capacity 503) and Gemini
  (free tier often shows `limit: 0`) before finally landing on Hugging Face — paying that full
  cascade on every single call.

### Resolution Steps
1. **Confirm it's quota, not infra**: check load/memory/disk first (`uptime`, `free -h`, `df -h`,
   `docker stats --no-stream`) — if those are normal, it's provider quota, not the box.
2. **Check current provider errors**:
   ```bash
   sudo docker logs praxis924_backend_app --since 2h | grep -E 'Praxis924.LLM' | grep -v conductor
   ```
3. **Check `GROQ_MODEL`** — historically the advice here was to switch to
   `meta-llama/llama-4-scout-17b-16e-instruct` for its higher daily ceiling.
   **⚠️ As of 2026-07-18 that model returns HTTP 404 `model_not_found`** and is the current
   `config.py` default, so it is a dead end — see [Play 9](#play-9-llm-calls-fail-with-model_not_found-stale-model-name).
   Pick a currently-listed model from `console.groq.com/docs/models` and verify free-tier limits
   at `console.groq.com/docs/rate-limits` rather than trusting any model name written down here;
   Groq retires models faster than this document gets updated.
4. **The per-provider cooldown in `llm_service.py`** (`_chat()`'s `_cooldown_until` map) already
   skips a provider for a while after it reports daily-quota exhaustion / repeated timeouts, instead
   of re-paying the full retry cost on every call — if this incident recurs and generation is still
   slow despite the cooldown, check whether the cooldown durations (`_DEFAULT_COOLDOWN`) need
   lengthening.
5. **The Redis LLM response cache** (`docs/decisions/0007-redis-llm-response-cache.md`) means a
   retried/regenerated call with *unchanged* input costs zero provider tokens for an hour — doesn't
   help fresh/unique content, but avoids compounding the problem on repeated admin retries during
   the incident.
6. **No emergency action needed** — this self-resolves once the bulk job finishes or the daily
   quota window rolls over. If it's actively blocking urgent work, get a Groq Dev Tier upgrade
   (paid, raises the TPD ceiling) or check the Gemini AI Studio console — a `limit: 0` free-tier
   quota there often means billing was never linked, not that quota was legitimately exhausted.

---

## Play 8: DBOS Lesson-Generation Workflow Stuck in `generating`/`PENDING`

### Symptoms
- Admin content list shows a lesson stuck on the blue "GENERATING" badge for hours, not
  progressing, with several more lessons stuck "QUEUED" behind it (the generation queue runs
  `concurrency=1`, so one stuck workflow blocks everything behind it).
- `generation_runs.status = 'generating'` with no `error` and no forward progress for that row.
- Root cause: a backend container restart (redeploy, `.env` change, manual restart) killed the
  DBOS workflow process mid-step. DBOS's own crash recovery normally resumes a workflow from its
  last completed step on the *same* executor, but if the DBOS Conductor connection is also broken
  (see the recurring `Failed to connect to conductor... application practice_ai not found` log
  spam — a separate, known, low-priority misconfiguration), automatic recovery across a
  restart/new-executor doesn't reliably happen, leaving the workflow orphaned in `PENDING` forever.

### Resolution Steps
1. **Confirm the queue is actually stuck, not just slow** — check `generation_runs` directly:
   ```bash
   docker exec praxis924_db_app psql -U postgres -d practiceai -c \
     "select ci.title, gr.status, gr.started_at from generation_runs gr \
      join content_items ci on ci.id = gr.lesson_id \
      where gr.status in ('queued','generating') order by gr.queued_at;"
   ```
   If `started_at` is hours old with zero matching activity in recent backend logs
   (`docker logs praxis924_backend_app --since 2h | grep -v dbos:conductor | grep -i generat`),
   it's genuinely stuck, not just slow.
2. **Find the DBOS workflow id** — it's `generation_runs.id` (the workflow UUID and the
   `generation_runs` row share an id in this app). Check its real DBOS-side status:
   ```bash
   docker exec praxis924_backend_app sh -c \
     'dbos workflow get <id> --sys-db-url "$DBOS_SYSTEM_DATABASE_URL"'
   docker exec praxis924_backend_app sh -c \
     'dbos workflow steps <id> --sys-db-url "$DBOS_SYSTEM_DATABASE_URL"'
   ```
   `steps` shows exactly which steps already completed (and won't be re-run) — e.g. source
   grounding often completes before the process dies mid-way into the first LLM-calling step.
3. **Cancel then resume it** — `resume` only works on a `CANCELLED` workflow, so cancel first:
   ```bash
   docker exec praxis924_backend_app sh -c \
     'dbos workflow cancel <id> --sys-db-url "$DBOS_SYSTEM_DATABASE_URL"'
   docker exec praxis924_backend_app sh -c \
     'dbos workflow resume <id> --sys-db-url "$DBOS_SYSTEM_DATABASE_URL"'
   ```
   This continues from the last completed step (per `dbos workflow steps` above), not from
   scratch. Confirm completion via `dbos workflow get <id> ...` (`status: SUCCESS`) and the backend
   log line `Lesson <id> generated: N sections, M exercises`. Once it clears, the rest of the
   `queued` queue (concurrency=1) resumes automatically.
4. **Avoid causing this**: don't restart the backend container while a bulk "generate-all" job is
   actively running, if it can be helped — that's what creates this in the first place.
5. **Longer-term fix, not yet done**: get the DBOS Conductor connection working (fix the
   `application practice_ai not found` mismatch) so cross-restart recovery happens automatically
   instead of needing this manual `cancel`+`resume`.

---

## Play 9: LLM Calls Fail with `model_not_found` (Stale Model Name)

### Symptoms
- Every LLM-backed feature 503s or falls all the way down the provider chain, even though the
  API keys are correct and unexpired.
- Backend logs show a **404**, not a 401:
  ```
  Groq request rejected (HTTP 404): {"error":{"message":"The model
  `meta-llama/llama-4-scout-17b-16e-instruct` does not exist or you do not have access to it.",
  "type":"invalid_request_error","code":"model_not_found"}}
  ```
- Followed by the rest of the chain failing for unrelated reasons, ending in
  `All LLM providers failed (chain tried: groq, nvidia, gemini, hf)`.

### Diagnosis: 404 is not 401 — the key is fine
This is the distinction that saves the most time. A **401** means the credential is bad. A **404
`model_not_found`** means the credential authenticated successfully and the *model* is gone or not
available to this account. Do not go rotate keys.

Providers retire model names on their own schedule; a name that was correct when it was written
into `config.py` can silently die months later. As of 2026-07-18 the `GROQ_MODEL` default
(`meta-llama/llama-4-scout-17b-16e-instruct`, `backend/app/core/config.py`) is in exactly this
state. This is a **maintenance issue, not an architecture issue** — resist the urge to redesign
the provider chain over it.

### The model name lives in THREE places, and a git push changes none of them

This is the second time-sink after the 404-vs-401 confusion. The chain is:

```
docker-compose.yml   GROQ_MODEL=${GROQ_MODEL:-meta-llama/llama-4-scout-17b-16e-instruct}
        ↓ compose interpolates from
server .env          GROQ_MODEL=...            ← git-ignored, survives `git reset --hard`
        ↓ becomes a container env var
config.py            GROQ_MODEL: str = "..."   ← a pydantic FIELD DEFAULT, only used if the env var is absent
```

An environment variable beats the pydantic field default. So **editing `config.py` and pushing is
a no-op in production** — CD deploys the new code, the server's `.env` still supplies the old
value, and nothing changes. Worse, `.env` is git-ignored precisely so CD's `git reset --hard`
can't touch it, which means the deploy leaves it in place by design.

Fix all three, but understand what each one does: the `.env` edit is what fixes the running
system; the two committed defaults only stop a *fresh* environment inheriting the dead name.

### Resolution Steps
1. Confirm the failure code is `model_not_found` / HTTP 404, not 401 or 429. If it's 429, you're
   in [Play 7](#play-7-llm-generation-is-slow-provider-quota-cascade) instead.
2. Look up a currently-listed model at `console.groq.com/docs/models` (equivalently
   `ai.google.dev` for Gemini, the HF model page for `HF_MODEL`). **Check it against the
   list yourself — including the candidates recorded in
   [`docs/backlog.md`](../backlog.md) item 6a, which were current on 2026-07-18 and carry
   no guarantee beyond that date.** A model name written in this repository is a lead,
   never an answer; that assumption is the entire reason this play exists.
3. **Back up the current `.env` first** (`cp .env .env.bak-$(date +%F)`) — it is the only copy of
   the production configuration that exists anywhere, and it is not in git.
4. Update `GROQ_MODEL` in the server `.env`, then recreate the container:

   > ⚠️ **`docker compose restart` does NOT re-read `.env`.** Environment is baked into the
   > container at creation, so `restart` bounces the process with the **old** value and the
   > symptom survives unchanged — which reads as "the new model is dead too" and sends you back
   > to the provider console for no reason. Use `docker compose up -d backend`, which recreates
   > the container, and confirm with `printenv` (verification step 1 below).

   > ⚠️ **On the server, always pass the prod compose override.** A bare
   > `docker compose up -d backend` uses only `docker-compose.yml`, whose backend
   > service has a `build:` section — so it tries to BUILD on the box, fails at
   > `failed to solve: failed to fetch oauth token: denied`, and **leaves the old
   > container running with the old environment**. It looks like a failed command,
   > not a failed change, which is how you end up believing the fix is applied when
   > it is not. CD never hits this because it always sets `COMPOSE_FILE` (see
   > `deploy.yml`); prod pulls images from GHCR and does not build.

   ```bash
   cd /home/ubuntu/praxis924
   sudo cp .env .env.bak-$(date +%F)     # step 3
   sudo nano .env                        # set GROQ_MODEL=<currently-listed model>

   # the same invocation CD uses — recreate, NOT restart, and NOT a bare compose
   export COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml
   sudo COMPOSE_FILE=$COMPOSE_FILE docker compose up -d backend
   sudo COMPOSE_FILE=$COMPOSE_FILE docker compose exec -T backend printenv GROQ_MODEL
   ```
5. Update the committed defaults in `backend/app/core/config.py` and `docker-compose.yml` so a
   fresh environment doesn't inherit the dead name.

### Verifying the fix (don't stop at "it stopped erroring")

A silent chain is not proof: the chain is *designed* to survive a dead provider, so Groq can stay
broken while every feature works and only latency gives it away. Verify positively, **in this
order** — the checks are not equal in strength:

| # | Check | What it proves |
|---|---|---|
| 1–2 | Config loaded, no more 404s | The change took effect at all |
| **3** | **The failover log line is gone** | **Architectural proof** — deterministic, binary, and immune to load |
| 4–5 | Latency improved, failover is exceptional again | Operational benefit — real, but noisy |

Check 3 is the one to trust. Latency swings with provider load and network, so a slow run after
the fix proves nothing and a fast run before it would have proved nothing either. The failover
line either appears on every call or it does not.

1. **Resolved model** — confirm the container actually took the new value:
   `docker compose exec backend printenv GROQ_MODEL`. If this still shows the old name, the
   container wasn't recreated (step 4).
2. **No more 404s** — drive one real LLM call and check the logs contain no
   `Groq request rejected (HTTP 404)`.
3. **Groq is answering, not being skipped** — the decisive check. Absence of errors is not
   success; look for the *absence* of `LLM failover: nvidia answered after groq produced nothing`.
   While Groq is dead that line appears on **every** call, so it is the cleanest signal that the
   primary provider is back in the path rather than being stepped over.
4. **Latency** — regenerate one representative lesson end to end and compare. Recorded baseline
   with Groq dead: **~12 minutes** for a single lesson (2026-07-18), nearly all of it spent on the
   failed-Groq → slow-NVIDIA cascade across ~15 LLM calls. This is the number that makes the fix
   worth prioritising before any bulk generation run.
5. **Failover is exceptional again** — over the next few runs, confirm NVIDIA appears only on
   genuine Groq failures (quota, timeout) rather than being the de-facto default path.

### The trap this creates in the test suite
A **partially broken** provider set is worse than having no keys at all, and it makes the backend
test suite fail locally while CI stays green. Three states:

| LLM config | `_chat` behaviour | Test suite |
|---|---|---|
| No keys at all (this is CI — `ci.yml` sets none) | `self.provider is None` → deterministic placeholder path | **passes** |
| All keys valid | real provider responses | **passes** |
| Keys present but model dead / quota exhausted | full chain tried, all fail, endpoints 503 | **fails** |

Verified empirically: `test_lucy_safety_logging.py` fails 6 of 11 with the ambient `.env`, and
passes 11 of 11 when run with the keys cleared:

```bash
GROQ_API_KEY="" GEMINI_API_KEY="" HF_TOKEN="" NVIDIA_API_KEY="" \
  PYTHONPATH=. uv run pytest app/tests/test_lucy_safety_logging.py -q
```

So a red Lucy suite locally does **not** imply a regression — check the provider state first.
The underlying cause is that these tests inherit ambient LLM configuration instead of pinning it;
they are non-hermetic rather than "integration tests that need a marker" (marking them and
excluding them from CI would delete coverage that CI runs fine today). Fixing that properly is
tracked separately as the `hermetic-llm-test-environment` change.
