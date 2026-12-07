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

All four services are defined in [docker-compose.yml](../docker-compose.yml). The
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
- **⚠️ `NEXT_PUBLIC_API_URL` is build-time, not runtime.** Like all `NEXT_PUBLIC_*`
  vars it is **baked into the frontend image at build** (`next build`). Setting it
  only in `.env`/the container environment at runtime has **no effect** — the bundle
  was already compiled with the default `http://localhost:8000/api/v1`. For a real
  domain you must pass it as a **build ARG** when building the frontend image (e.g.
  `--build-arg NEXT_PUBLIC_API_URL=https://api.example.com/api/v1`), or the deployed
  frontend will ship pointing at localhost.
- **Datasets:** raw RAG corpora are git-ignored (`backend/data_source/*`). `content_pool/` has
  not completed a rights review; do not publish or reuse its curriculum until the
  rights holder and license are confirmed. It must be excluded from any public release meanwhile.

## Deploy

```bash
cp .env.example .env          # fill SECRET_KEY, DB creds, provider keys, ENV=production
docker compose up -d --build
docker compose ps             # all services should report (healthy)
curl -fsS localhost:8000/health/ready
```

Schema changes: new *tables* auto-create on startup; *altering* existing tables
uses Alembic (`alembic upgrade head`). See [Contributing](../../.github/CONTRIBUTING.md) for development workflow.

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

```bash
docker compose up -d --build backend      # the image must carry the new revision
docker compose exec backend alembic upgrade head
docker compose exec backend alembic current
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
