# Production Deployment & Hardening

Operational guide for running Praxis924 in production. Complements
[architecture-design.md](../architecture/architecture-design.md) (system design) and
[folder-structure-and-strategy.md](../architecture/folder-structure-and-strategy.md) (code layout).

## Runtime topology

```
                ┌──────────────┐
   Browser ───► │  frontend    │  Next.js 16 (standalone server)  :3000
                │  (non-root)  │
                └──────┬───────┘
                       │  NEXT_PUBLIC_API_URL
                       ▼
                ┌──────────────┐   durable workflows
   API/SSE ───► │  backend     │ ───────────────┐  FastAPI + DBOS   :8000
                │  (non-root)  │                │
                └──┬────────┬──┘                │
                   │        │                   │
            ┌──────▼──┐  ┌──▼──────┐     ┌──────▼────────────┐
            │  redis  │  │   db    │     │ db: praxis924_dbos │
            │  :6379  │  │ :5432   │     │  _sys (DBOS state) │
            └─────────┘  │pgvector │     └────────────────────┘
                         └─────────┘
```

These four services are defined in [docker-compose.yml](../../docker-compose.yml), along with a
fifth, `seq` (structured-log viewer), that only starts under the `observability` profile. The
DBOS system database is a *separate database on the same Postgres server*.

## Container hardening (applied)

| Concern | Backend | Frontend |
| --- | --- | --- |
| Build | multi-stage; `uv sync --frozen` from `uv.lock` in a builder, venv copied to a slim `python:3.14-alpine` | multi-stage; `npm ci` from `package-lock.json`, Next.js **standalone** output |
| Runs as | non-root `appuser` (uid 10001) | non-root `nextjs` (uid 10001) |
| Image size | only the resolved venv + app source (no build tools, no tests) | only `.next/standalone` + static + public (no full `node_modules`) |
| Healthcheck | `curl /health` | `curl /` |
| Context | trimmed by `backend/.dockerignore` | trimmed by `frontend/.dockerignore` |

`docker-compose.yml` wires healthchecks into dependency ordering: `backend` waits
for `db` + `redis` to be **healthy**; `frontend` waits for `backend` to be
**healthy**. All services use `restart: always`.

## Health & readiness probes

- `GET /health` — **liveness + build identity**. Process is up, and the response
  carries `version` + `git_commit` (baked into the image at build via
  `GIT_COMMIT` / `APP_VERSION` build args). Container healthchecks only need
  HTTP 200; **acceptance needs the commit** — `frontend/e2e` `assertRunningBuild()`
  refuses to run scenarios when `EXPECTED_GIT_COMMIT` ≠ running `git_commit`
  (or when the running commit is `unknown`). A green port is not a green build.
- `GET /health/ready` — **readiness**. Executes `SELECT 1`; returns `503` if the
  database is unreachable. Use this for load-balancer / orchestrator readiness gates.

## Configuration & secrets

- All config is environment-driven via `app/core/config.py` (Pydantic Settings).
  Copy `.env.example` → `.env` and fill values. Secrets live **only** in `.env`
  (git-ignored); never commit keys.
- **Production fail-fast:** when `ENV=production`, the app refuses to boot unless
  `SECRET_KEY` is a strong, unique value (≥32 chars, not the dev default).
  Generate one with:
  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```
- **CORS:** set `BACKEND_CORS_ORIGINS` to your real frontend origin(s) in prod —
  do not ship the localhost defaults.
- **⚠️ `NEXT_PUBLIC_*` is build-time, not runtime.** These values are **baked into the
  frontend image** when CI builds it (`ci.yml` build args, from repository variables).
  Setting them in the server's `.env` has **no effect**. `NEXT_PUBLIC_API_URL` defaults to
  the relative `/api/v1`, which Next proxies to the backend on any domain — leave it unless
  the API is served from a different origin. `NEXT_PUBLIC_SITE_URL` must be the real
  `https://` origin or the site ships a `Disallow: /` robots.txt; CI refuses to build without it.
- **Datasets:** raw RAG corpora are git-ignored (`backend/data_source/*`). The production
  curriculum is not in this repo: it lives in the private `praxis924-core` repository, cloned on the
  host at `./praxis924-core` and mounted into the backend via `CONTENT_POOL_DIR`
  (default `./praxis924-core/content`). Keep it out of any public release; the public repo ships only
  the MIT sample `content_pool_sample/`.

## Deploy

> ⚠️ **Not usable on the current host (since 2026-12-29).** The live server is ARM and builds its own
> images; CI builds x86 ones. Until CI builds ARM images, don't run the Deploy workflow. Maintainers:
> follow `praxis924-core/docs/production-server.md`. The rest of this section describes the CI flow.

Production never builds images. **CI builds them, the Deploy workflow pulls them.**

1. A push to `main` runs CI ([`ci.yml`](../../.github/workflows/ci.yml)). When the backend and
   frontend jobs pass, CI builds both images and pushes them to GHCR as `:latest`
   (`ghcr.io/jayantsingh924/praxis924-backend`, `…-frontend`). The frontend's `NEXT_PUBLIC_*`
   values are baked in here, from repository variables — not from the server's `.env`.
2. A maintainer runs **Deploy** ([`deploy.yml`](../../.github/workflows/deploy.yml)) by hand
   (`workflow_dispatch`, `main` only, `production` environment). Nothing deploys on push or merge.
3. Deploy SSHes to the host and, in order:
   1. backs up the database (`scripts/db-backup.sh`, best-effort);
   2. resets the checkout to `origin/main` — never hand-edit tracked files on the server;
   3. pulls the private curriculum (`praxis924-core`, fast-forward only; deploy fails if it isn't cloned);
   4. checks the data volumes are the expected ones (`scripts/check_volume_identity.sh`);
   5. logs in to GHCR and runs `docker compose pull` with
      `COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml` — the prod override swaps `build:`
      for the GHCR images and sends logs to CloudWatch;
   6. recreates the containers (`docker compose up -d --remove-orphans`) and prunes old images;
   7. waits for backend `/health`, runs the migration preflight
      (`python -m app.scripts.preflight_migration_check`), then `alembic upgrade head`;
   8. waits for the frontend, then warns if `robots.txt` says `Disallow: /` (an image built without
      `NEXT_PUBLIC_SITE_URL`) and checks host nginx still has the messaging WebSocket block.

> ⚠️ **Wait for CI to finish before you deploy.** The host's code is reset to the newest `main`, but
> the images are whatever `:latest` CI last pushed. Deploying while CI is still running ships the
> new code with the previous images.

> ⚠️ **Deploy ships everything on `main`**, including work merged since the last deploy.

**Check after a deploy** (on the host):

```bash
sudo COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml docker compose ps   # all (healthy)
curl -fsS localhost:8000/health        # git_commit should be the commit you meant to ship
curl -fsS localhost:8000/health/ready
```

**First-time setup of a new host** (one-off, before the first Deploy): clone this repo and
`praxis924-core`, create `.env` from `.env.example` (`SECRET_KEY`, DB credentials, provider keys,
`ENV=production`), and install the host nginx config from
[ops/nginx/praxis924.conf](nginx/praxis924.conf). Details:
[plans/aws-ec2-deployment-plan.md](../plans/aws-ec2-deployment-plan.md).

Schema changes: new *tables* auto-create on startup; *altering* existing tables uses Alembic
([ADR 0002](../decisions/0002-hybrid-schema-migrations.md)). The deploy runs `alembic upgrade head`
for you.

## Deploying a migration that touches learner data

Any migration that alters `exercise_attempts`, `lesson_progress`, `review_schedules`
or their foreign keys is deploying against the crown jewels. Record the counts before
and after, because a cascade regression is invisible in logs — the rows just stop
existing.

**Before**

```sql
SELECT count(*) AS attempts,
       count(*) FILTER (WHERE exercise_id IS NULL) AS orphan_attempts
FROM exercise_attempts;
```

**Deploy**

Run the **Deploy** workflow (see [Deploy](#deploy)) once CI has pushed the image that carries the
new revision — it runs `alembic upgrade head` itself. Then confirm on the host:

```bash
sudo COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml docker compose exec backend alembic current
```

**Verify the constraint actually changed** — `alembic current` only proves the
revision ran, not that the DDL had the intended effect:

```sql
SELECT rc.delete_rule, c.is_nullable
FROM information_schema.referential_constraints rc
JOIN information_schema.columns c
  ON c.table_name = 'exercise_attempts' AND c.column_name = 'exercise_id'
WHERE rc.constraint_name = 'exercise_attempts_exercise_id_fkey';
-- expect after d4a1b8c92e07:  SET NULL | YES
```

**Smoke test the behaviour**, not just the schema: regenerate one lesson that has
recorded attempts, then re-run the *Before* query. `attempts` MUST be unchanged.
`orphan_attempts` rising on that first regeneration is **expected** — that is the fix
working. What matters afterwards is the rate: a sudden jump later means content is
churning far more than authoring activity explains. The count is exposed as
`orphaned_attempts` on the admin analytics endpoint.

**Rollback is not symmetric.** `alembic downgrade` on `d4a1b8c92e07` **deletes**
orphaned attempts, because restoring `NOT NULL` cannot leave them in place. Those
rows are exactly the learner history the migration exists to protect. Export first —
this is mandatory, not advisory:

```sql
\copy (SELECT * FROM exercise_attempts WHERE exercise_id IS NULL) TO 'orphans.csv' CSV HEADER
```

## Post-deploy observation report

After any deploy you intend to watch (a soak window, a migration, anything touching
learner data), write the outcome up in this shape rather than declaring "looks fine".
Two reasons: it forces you to state what you actually looked at, and it leaves an audit
trail so the next incident can ask "was this already true last release?".

```
Observation window: <PASS | FAIL | INCONCLUSIVE>
Baseline:  <UTC timestamp of the last container recreate>
Elapsed:   <hours>   (minimum 24h before declaring PASS)

Containers:        <name: status, uptime — all four>
Deployed commit:   <sha on the box, confirmed via git log on the server>

Learner data:
  exercise_attempts:        <n>   (was <n> at baseline)
  orphaned attempts:        <n>   (exercise_id IS NULL)
  exercises:                <n>
  null slot_keys:           <n>   (expect 0)
  duplicate (lesson_id, slot_key): <n>   (expect 0)

Logs (filter out DBOS conductor spam first — see below):
  expected:    <known-benign lines, e.g. Groq 404s while GROQ_MODEL is stale,
                WebSocket ConnectionClosedOK>
  unexpected:  <anything else — investigate before PASS>

Exercised during the window:
  <did any regeneration / generation actually RUN? if not, say so>

Decision: <what happens next, and why>
```

**Two traps this format exists to catch, both hit on 2026-07-18:**

1. **Stable numbers are not the same as exercised code.** If no regeneration ran during
   the window, unchanged counts mean "nothing happened", not "the new path works". State
   which it is — an unexercised window can still be a PASS, but knowingly.
2. **Real problems hide under log noise.** Always filter the DBOS conductor reconnect loop
   (`grep -v conductor`) before reading — it emits roughly an ERROR per second while
   `DBOS_CONDUCTOR_KEY` is unset, and it is what concealed a silently-dead scheduled job
   for as long as it existed. A WARNING is not automatically benign; the streak-reminder
   job failed at WARNING level on every firing and never ran once.

Also remember the calendar is not a clock: a local date rollover is not 24 elapsed hours.
Compute elapsed time from the baseline in UTC.

## Known follow-ups (not yet done)

- `npm audit` reports 5 moderate advisories in the frontend dependency tree —
  review and patch before a public launch.
- Consider request-ID / structured-JSON logging and an external log sink.
- Consider rate limiting on auth + generation endpoints behind a reverse proxy.
- Put TLS termination + the real domain in front (nginx / Caddy / cloud LB).
