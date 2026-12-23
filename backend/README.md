# Praxis924 Backend

FastAPI backend for Praxis924 — an AI-powered skill-practice / learning platform.
It provides authentication, user profiles, AI-generated learning content (lessons),
a lesson-anchored AI tutor, coding challenges with an AI grader, AI chat sessions,
roadmap generation, mock interviews, learner progress + spaced-repetition review,
community contributions, a portable content pool (export/import), and health probes.

## Stack

- FastAPI + Uvicorn
- SQLAlchemy ORM, Pydantic settings/schemas
- PostgreSQL + **pgvector** through `psycopg`
- **DBOS** — durable workflows for the lesson-generation pipeline
- Redis
- **Multi-provider AI**: generation via **OpenAI → OpenRouter → Groq → NVIDIA → Gemini →
  Hugging Face** (first configured key wins; the paid OpenAI/OpenRouter are skipped in
  production unless `ALLOW_PAID_PROVIDERS=true`); **embeddings always via Hugging Face** (for RAG)
- Optional **Langfuse** LLM tracing and prompt management ([docs/architecture/langfuse.md](../docs/architecture/langfuse.md))
- JWT auth (`python-jose`), password hashing (`passlib` + `bcrypt`)
- Package manager **uv**; pytest for tests

## Layout

```text
backend/
|-- app/
|   |-- api/             shared dependencies + versioned router composition
|   |-- core/            config, database, security, logging, middleware, exceptions,
|   |                    prompt registry
|   |-- domains/
|   |   |-- identity/    auth, users, and user administration
|   |   |-- curriculum/  content, taxonomy, RAG, generation, research, content pool
|   |   |-- learning/    practice, progress, journey, mastery, goals, diagnostics
|   |   |-- mentor/      Lucy, chat, Mentor OS capabilities, audit
|   |   |-- community/   messaging, social, engagement, contributions, notifications
|   |   `-- administration/ analytics, subscriptions, payments, contact, settings
|   |       # Domains colocate api/, models/, repositories/, schemas/, services/.
|   |       # Curriculum and learning also own their DBOS workflows.
|   |-- engine/          open-source "basic" engine (prompts, authoring, tutor) + loader
|   |-- integrations/    reusable AI, embeddings, email, payment adapters, Langfuse tracing
|   |-- models/          explicit registry of every domain model for Alembic/create_all
|   |-- scripts/         backend CLI utilities
|   |-- seed_data/       bundled seed datasets
|   `-- tests/           pytest (unit + integration marker)
|-- app/main.py          application composition root and workflow registration
|-- migrations/          Alembic env + versions
|-- alembic.ini
|-- Dockerfile
|-- main.py              compatibility entry point
|-- pyproject.toml
`-- uv.lock
```

`app/api/v1/__init__.py` remains the single router composition point so the public `/api/v1`
paths and OpenAPI tags stay stable. `app/models/__init__.py` imports all domain models for
Alembic and startup metadata discovery. External-provider adapters belong in `app/integrations/`;
database-backed orchestration stays in its owning domain.

## Environment

Config is environment-driven (`app/core/config.py`, Pydantic Settings) and read
from `.env`. See the repo-root [`.env.example`](../.env.example) for the full,
commented template. Key variables:

Required for Docker use:

```bash
DATABASE_URL=postgresql+psycopg://postgres:postgrespassword_change_me@db:5432/praxis924
REDIS_URL=redis://redis:6379/0
SECRET_KEY=generate_a_secure_random_key_here
# DBOS system DB — REQUIRED (no default); a separate DB on the same Postgres server
DBOS_SYSTEM_DATABASE_URL=postgresql://postgres:postgrespassword_change_me@db:5432/praxis924_dbos_sys
```

AI providers (all OPTIONAL — with no key the app uses deterministic placeholder
content; embeddings still need `HF_TOKEN` for real RAG):

```bash
GROQ_API_KEY=...        # first free-tier provider (after the paid OpenAI/OpenRouter, if set)
GROQ_MODEL=meta-llama/llama-4-scout-17b-16e-instruct
NVIDIA_API_KEY=...      # optional — next in the chain
GEMINI_API_KEY=...      # optional — after NVIDIA
GEMINI_MODEL=gemini-2.0-flash
HF_TOKEN=...            # last resort for generation; always used for embeddings
HF_MODEL=Qwen/Qwen2.5-72B-Instruct
EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

Other optional: `ENV` (`production` triggers SECRET_KEY fail-fast),
`GENERATION_CONCURRENCY`, `DBOS_CONDUCTOR_KEY`, `BACKEND_CORS_ORIGINS`,
`SEED_POOL_DIR`, `ADMIN_EMAIL` / `ADMIN_PASSWORD` / `ADMIN_FULL_NAME`.

## Run

From the repository root (Docker is the source of truth):

```bash
make up          # or: docker compose up -d --build backend
```

The API is available at:

- `GET /health` — liveness + build identity (`version`, `git_commit`; backs the
  container healthcheck; acceptance version-gates on `git_commit`)
- `GET /health/ready` — readiness (`SELECT 1`; `503` if the DB is unreachable)
- Swagger UI: `http://localhost:8000/docs`  ·  ReDoc: `/redoc`
- OpenAPI JSON: `http://localhost:8000/api/v1/openapi.json`

For local hot-reload development, `make dev` from the repo root keeps Postgres and
Redis in Docker and runs uvicorn here with `--reload`, pointing the root `.env`'s
Docker hostnames (`db`, `redis`) at `localhost`. By hand:

```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000   # needs DATABASE_URL/REDIS_URL on localhost
```

## Test

```bash
make test                 # from the repo root: unit tests, in parallel (-n auto)
cd backend && uv run pytest -q -m integration   # needs the live stack + ADMIN_PASSWORD
```

Full guide: [docs/getting-started/testing.md](../docs/getting-started/testing.md).

## API routes

All routes are mounted under `/api/v1`. The complete, always-current list is the
running Swagger UI at `http://localhost:8000/docs`; design notes are in
[docs/architecture/api-design.md](../docs/architecture/api-design.md). Routers are
composed in `app/api/v1/__init__.py`:

| Area | Prefixes |
| --- | --- |
| Identity | `/auth`, `/users`, `/admin/users` |
| Curriculum | `/content`, `/admin` (content, pool, generation, planning) |
| Learning | `/progress`, `/learner`, `/practice`, `/goal-path`, `/diagnostic`, `/roadmap`, `/interview` |
| Mentor (Lucy) | `/chat`, `/mentor` |
| Community | `/messaging`, `/social`, `/notifications`, `/engagement`, `/activity`, `/contributions`, `/push` |
| Administration | `/admin/analytics`, `/admin/subscriptions`, `/payments`, `/contact` |
| Health | `GET /health`, `GET /health/ready` (outside `/api/v1`) |

## Author & License

Created and maintained by **Jayant Singh** ([jayantsingh924@gmail.com](mailto:jayantsingh924@gmail.com)).
Licensed under the [MIT License](../LICENSE).
