# Production Deployment & Hardening

Operational guide for running Praxis924 in production. Complements
[architecture-design.md](../architecture/architecture-design.md) (system design) and
[folder-structure-and-strategy.md](../architecture/folder-structure-and-strategy.md) (code layout).

## Runtime topology

```
                ┌──────────────┐
   Browser ───► │  frontend    │  Next.js 15 (standalone server)  :3000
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

- `GET /health` — **liveness**. Process is up. Backing the container healthcheck.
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
- **Datasets:** raw RAG corpora are git-ignored (`data_source/*`). Curriculum is
  shared via the portable `content_pool/` instead.

## Deploy

```bash
cp .env.example .env          # fill SECRET_KEY, DB creds, provider keys, ENV=production
docker compose up -d --build
docker compose ps             # all services should report (healthy)
curl -fsS localhost:8000/health/ready
```

Schema changes: new *tables* auto-create on startup; *altering* existing tables
uses Alembic (`alembic upgrade head`). See [CLAUDE.md](../../CLAUDE.md).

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

## Known follow-ups (not yet done)

- `npm audit` reports 5 moderate advisories in the frontend dependency tree —
  review and patch before a public launch.
- Consider request-ID / structured-JSON logging and an external log sink.
- Consider rate limiting on auth + generation endpoints behind a reverse proxy.
- Put TLS termination + the real domain in front (nginx / Caddy / cloud LB).
