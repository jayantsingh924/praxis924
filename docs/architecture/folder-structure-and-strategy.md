# Folder Structure and Implementation Strategy - Praxis924

This document records the current repository layout and near-term implementation strategy.

## Repository Layout

```text
Praxis924/
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |   |-- deps.py            # get_current_user, get_optional_user, require_admin
|   |   |   `-- v1/
|   |   |       |-- __init__.py    # router wiring (prefixes/tags)
|   |   |       |-- auth.py
|   |   |       |-- users.py
|   |   |       |-- content.py     # learner-facing: browse, tutor[+stream], challenge, grade, explain-code, search
|   |   |       |-- admin.py       # content mgmt + generation + content-pool
|   |   |       |-- chat.py
|   |   |       |-- roadmap.py
|   |   |       |-- interview.py
|   |   |       |-- progress.py
|   |   |       `-- contributions.py
|   |   |-- core/
|   |   |   |-- config.py
|   |   |   |-- database.py
|   |   |   |-- security.py
|   |   |   |-- exceptions.py
|   |   |   |-- seed.py            # auto-seed admin/demo + optional content pool
|   |   |   |-- dbos_instance.py   # DBOS durable-workflow runtime
|   |   |   `-- utils.py
|   |   |-- models/
|   |   |   |-- user.py
|   |   |   |-- chat.py
|   |   |   |-- content.py         # Technology/Framework/ContentItem/LessonSection/Exercise/DataSource/ContentChunk/GenerationRun/LessonCitation + enums
|   |   |   |-- progress.py        # LessonProgress, ExerciseAttempt, ReviewSchedule
|   |   |   `-- contributions.py   # LessonContribution
|   |   |-- repositories/
|   |   |   |-- user_repository.py
|   |   |   |-- content_repository.py
|   |   |   `-- progress_repository.py
|   |   |-- schemas/               # Pydantic IO models (user, chat, content, progress, ...)
|   |   |-- services/
|   |   |   |-- llm_service.py          # provider priority Groq->Gemini->HF, _chat(), stream_chat()
|   |   |   |-- gemini_service.py
|   |   |   |-- embeddings.py           # HF embeddings (EMBED_MODEL, EMBED_DIM)
|   |   |   |-- datasource_service.py   # RAG: chunk/embed/retrieve + lesson search
|   |   |   |-- content_generation.py   # syllabus + fill_lesson_gaps
|   |   |   |-- generation_workflow.py  # DBOS durable per-lesson pipeline
|   |   |   |-- content_ingestion.py    # JSON -> YAML ingest
|   |   |   |-- pool_service.py         # content-pool export/import/scan
|   |   |   |-- devpedia_service.py     # DevPedia-format pool interop
|   |   |   |-- llm_runnable.py           # THE only LangChain->LLM path: Runnable over LLMService (ADR 0009)
|   |   |   |-- lucy_graph.py             # Lucy's LangGraph turn: tool cycle + per-turn call budget
|   |   |   |-- lucy_tools.py             # Lucy's 4 read-only, learner-scoped tools
|   |   |   `-- lucy_usage.py             # per-learner daily limits (Redis, fail-open)
|   |   |-- prompts/
|   |   |   `-- chat_templates.py
|   |   |-- scripts/               # export_pool, import_pool, validate_pool, ingest_python_topics
|   |   |-- seed_data/             # python_topics.json
|   |   |-- tests/                 # pytest (+ live-stack integration, marker: integration)
|   |   `-- main.py               # app factory, lifespan (pgvector + create_all), router include
|   |-- migrations/               # Alembic env + versions (0001_baseline, 0002_onboarding_fields)
|   |-- alembic.ini
|   |-- Dockerfile
|   |-- pyproject.toml
|   `-- uv.lock
|-- frontend/
|   |-- public/
|   |-- src/
|   |   |-- app/
|   |   |   |-- (dashboard)/                # learner shell (auth layout)
|   |   |   |   |-- dashboard/page.tsx
|   |   |   |   |-- learn/                  # library + technology/framework/lesson viewers + per-fw interview
|   |   |   |   |   |-- page.tsx
|   |   |   |   |   |-- technologies/[techSlug]/page.tsx
|   |   |   |   |   |-- frameworks/[fwId]/page.tsx
|   |   |   |   |   |-- frameworks/[fwId]/interview/page.tsx
|   |   |   |   |   `-- lessons/[lessonId]/page.tsx
|   |   |   |   |-- roadmap/page.tsx
|   |   |   |   |-- chat/page.tsx           # AI Teacher
|   |   |   |   |-- progress/page.tsx
|   |   |   |   |-- review/page.tsx         # spaced-repetition review queue
|   |   |   |   |-- search/page.tsx
|   |   |   |   |-- mock-interview/page.tsx
|   |   |   |   |-- contribute/page.tsx
|   |   |   |   `-- layout.tsx
|   |   |   |-- admin/                      # admin console
|   |   |   |   |-- page.tsx
|   |   |   |   |-- technologies/[techId]/page.tsx
|   |   |   |   |-- frameworks/[fwId]/page.tsx
|   |   |   |   |-- content/[contentId]/page.tsx
|   |   |   |   `-- contributions/page.tsx
|   |   |   |-- login/page.tsx
|   |   |   |-- register/page.tsx
|   |   |   |-- onboarding/page.tsx
|   |   |   |-- globals.css
|   |   |   |-- layout.tsx
|   |   |   `-- page.tsx
|   |   |-- services/                       # api-client, auth, admin, content, progress, roadmap, chat, contribution, stream (SSE)
|   |   |-- components/                     # markdown, lucy-launcher, lesson-chapters, badges, guest-wall, instagram-share
|   |   `-- store/                          # use-auth-store, use-ui-store (Zustand)
|   |-- Dockerfile
|   |-- package.json
|   |-- tailwind.config.js
|   `-- tsconfig.json
|-- content_pool/                 # curriculum data; rights review pending, exclude from public release
|-- docs/
|-- docker-compose.yml
|-- .env.example
`-- README.md
```

## Backend Strategy

The backend currently uses a pragmatic layered structure:

- `api`: FastAPI routers and dependency wiring.
- `core`: settings, database session management, JWT/password helpers, exception handlers.
- `models`: SQLAlchemy persistence models.
- `schemas`: Pydantic request and response contracts.
- `repositories`: reusable data-access helpers.
- `services`: external integrations and business logic (LLM, embeddings, RAG, generation, content pool).
- `prompts`: prompt builders for LLM calls.
- `scripts`: CLI utilities (content-pool export/import/validate, topic ingest).
- `seed_data`: bundled seed datasets (e.g. `python_topics.json`).
- `migrations`: Alembic environment and versioned migrations.
- `tests`: pytest unit + live-stack integration tests (marker: `integration`).

New tables are created at application startup with `Base.metadata.create_all(bind=engine)`.
Alembic **is** configured (`backend/alembic.ini`, `backend/migrations/`) with two migrations
(`0001_baseline`, `0002_onboarding_fields`); existing DBs are stamped at `0001_baseline`.
*Altering* existing tables (add/drop column, change an enum) goes through Alembic, while new
tables still come from `create_all` on startup. See `CLAUDE.md`.

## Frontend Strategy

The frontend uses Next.js App Router with route groups for authenticated dashboard screens. Current structure keeps API concerns in `src/services` and auth state in Zustand.

Important frontend routes:

- `/` (landing), `/login`, `/register`, `/onboarding`
- `/dashboard`
- `/learn` (+ `/learn/technologies/[techSlug]`, `/learn/frameworks/[fwId]`, `/learn/frameworks/[fwId]/interview`, `/learn/lessons/[lessonId]`)
- `/roadmap`
- `/chat` (AI Teacher)
- `/progress`
- `/review` (spaced-repetition queue)
- `/search`
- `/mock-interview`
- `/contribute`
- `/admin` (+ `/admin/technologies/[techId]`, `/admin/frameworks/[fwId]`, `/admin/content/[contentId]`, `/admin/contributions`)

The frontend API base URL comes from `process.env.NEXT_PUBLIC_API_URL` in
`src/services/api-client.ts`, defaulting to `http://localhost:8000/api/v1` when unset.

## Environment Variables

Root `.env.example` is the source of truth for Docker Compose:

```bash
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgrespassword_change_me
POSTGRES_DB=praxis924
DATABASE_URL=postgresql+psycopg://postgres:postgrespassword_change_me@db:5432/praxis924
REDIS_URL=redis://redis:6379/0
ENV=development
SECRET_KEY=generate_a_secure_random_key_here
# Generation provider, chosen by priority Groq -> NVIDIA -> Gemini -> HF (embeddings always use HF)
GROQ_API_KEY=your_groq_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
HF_TOKEN=your_hugging_face_token_here
# Seeded admin (auto-created on startup) + optional content-pool seed dir
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=change_me_strong_password
SEED_POOL_DIR=
# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

See the root `.env.example` for the full list (model names, `ADMIN_FULL_NAME`, etc.).

## Dependencies

Backend dependencies are managed in `backend/pyproject.toml` and locked in `backend/uv.lock`.

Frontend dependencies are managed in `frontend/package.json`.

## Near-Term Implementation Priorities

Done since the original draft:

- ~~Move frontend API base URL to `NEXT_PUBLIC_API_URL`.~~ Done (`api-client.ts` reads `process.env.NEXT_PUBLIC_API_URL`).
- ~~Add Alembic migration setup.~~ Done — Alembic is configured with `0001_baseline` + `0002_onboarding_fields`; *altering* tables now goes through migrations (new tables still use `create_all`).

Remaining:

1. Add `/api/v1/auth/refresh` or remove frontend refresh retry logic until it exists.
2. Split roadmap JSON storage into normalized roadmap and task tables.
3. Add dedicated services/repositories for roadmap persistence and chat orchestration.
4. Add frontend tests or end-to-end smoke tests for auth, chat, and roadmap workflows.
