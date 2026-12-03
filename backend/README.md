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
- **Multi-provider AI**: generation via **Groq → NVIDIA → Gemini → Hugging Face**
  (first configured key wins); **embeddings always via Hugging Face** (for RAG)
- JWT auth (`python-jose`), password hashing (`passlib` + `bcrypt`)
- Package manager **uv**; pytest for tests

## Layout

```text
backend/
|-- app/
|   |-- api/             shared dependencies + versioned router composition
|   |-- core/            config, database, security, logging, middleware, exceptions
|   |-- domains/
|   |   |-- identity/    auth, users, and user administration
|   |   |-- curriculum/  content, taxonomy, RAG, generation, research, content pool
|   |   |-- learning/    practice, progress, journey, mastery, goals, diagnostics
|   |   |-- mentor/      Lucy, chat, Mentor OS capabilities, audit
|   |   |-- community/   messaging, social, engagement, contributions, notifications
|   |   `-- administration/ analytics, subscriptions, payments, contact, settings
|   |       # Domains colocate api/, models/, repositories/, schemas/, services/.
|   |       # Curriculum and learning also own their DBOS workflows.
|   |-- integrations/    reusable AI, embeddings, email, and payment adapters
|   |-- models/          explicit registry of every domain model for Alembic/create_all
|   |-- prompts/         shared prompt templates
|   |-- scripts/         backend CLI utilities
|   |-- seed_data/       bundled seed datasets
|   `-- tests/           pytest (unit + integration marker)
|-- app/main.py          application composition root and workflow registration
|-- migrations/          Alembic env + versions (0001_baseline)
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
GROQ_API_KEY=...        # highest priority
GROQ_MODEL=llama-3.3-70b-versatile
GEMINI_API_KEY=...      # optional — second priority
GEMINI_MODEL=gemini-2.0-flash
HF_TOKEN=...            # third priority for generation; always used for embeddings
HF_MODEL=Qwen/Qwen2.5-72B-Instruct
EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

Other optional: `ENV` (`production` triggers SECRET_KEY fail-fast),
`GENERATION_CONCURRENCY`, `DBOS_CONDUCTOR_KEY`, `BACKEND_CORS_ORIGINS`,
`SEED_POOL_DIR`, `ADMIN_EMAIL` / `ADMIN_PASSWORD` / `ADMIN_FULL_NAME`.

## Run

From the repository root (Docker is the source of truth):

```bash
docker compose up -d --build backend
```

The API is available at:

- `GET /health` — liveness + build identity (`version`, `git_commit`; backs the
  container healthcheck; acceptance version-gates on `git_commit`)
- `GET /health/ready` — readiness (`SELECT 1`; `503` if the DB is unreachable)
- Swagger UI: `http://localhost:8000/docs`  ·  ReDoc: `/redoc`
- OpenAPI JSON: `http://localhost:8000/api/v1/openapi.json`

For local backend-only development (use a local DB URL — the Compose hostname
`db` only resolves inside the Compose network):

```bash
cd backend
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Test

```bash
cd backend
uv run pytest -q          # unit; integration tests (marker: integration) need the live stack
```

## Implemented routes

All routes are mounted under `/api/v1`.

- **Auth** — `POST /auth/register`, `POST /auth/token`
- **Users** — `GET /users/me`, `PATCH /users/me`
- **Content (learner)** — `GET /content/search`, `GET /content/technologies`,
  `GET /content/technologies/{slug}/frameworks`, `GET /content/frameworks/{id}/items`,
  `GET /content/items/{id}`, `POST /content/items/{id}/tutor` (+ `/tutor/stream`),
  `GET /content/items/{id}/challenge`, `POST /content/items/{id}/grade`,
  `POST /content/explain-code`
- **Admin (content mgmt)** — technology/framework/content CRUD, datasource upload,
  syllabus design, `POST /admin/content/{id}/generate`,
  `POST /admin/frameworks/{id}/generate-all`, `POST /admin/content/{id}/fill-gaps`,
  `POST /admin/content/{id}/optimize`, `POST /admin/content/{id}/publish`,
  section/exercise editing + reorder, `GET /admin/content/{id}/runs`
- **Admin (content pool)** — `GET /admin/pool/export`, `POST /admin/pool/import`,
  `GET /admin/pool/scan`, `POST /admin/pool/import-dir`, `POST /admin/pool/optimize-all`
- **Chat** — `POST /chat/sessions`, `GET /chat/sessions`,
  `GET /chat/sessions/{id}`, `DELETE /chat/sessions/{id}`,
  `POST /chat/sessions/{id}/message` (+ `/message/stream`)
- **Roadmap** — `GET /roadmap`, `POST /roadmap/generate`, `PATCH /roadmap/task/{id}`
- **Interview** — `POST /interview/turn`
- **Progress** — `GET /progress/summary`, `GET /progress/lessons/completed`,
  `GET /progress/lessons/{id}`, `POST /progress/lessons/{id}/complete`,
  `POST /progress/lessons/{id}/challenge-passed`,
  `POST /progress/exercises/{id}/attempt`, `GET /progress/review-queue`,
  `POST /progress/lessons/{id}/review`
- **Contributions** — `POST /contributions`, `GET /contributions/my`,
  `GET /contributions/admin`, `GET /contributions/admin/{id}`,
  `POST /contributions/admin/{id}/approve`, `POST /contributions/admin/{id}/reject`
- **Health** — `GET /health`, `GET /health/ready`

## Author & License

Created and maintained by **Jayant Singh** ([jayantsingh924@gmail.com](mailto:jayantsingh924@gmail.com)).
Licensed under the [MIT License](../LICENSE).
