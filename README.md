# Praxis924

**An AI-powered skill-practice & learning platform.** Admins build a structured
**syllabus** (Technology → Domain → Framework → Lessons); the system **AI-generates** each lesson
(4 sections + a review loop + exercises), optionally **grounded** in an uploaded dataset
via RAG. Learners read published lessons, practice interactive exercises, get an AI-graded
coding challenge, and ask **Lucy** — the AI mentor, who grounds herself in the lesson you opened
her from. Underneath sits **Mentor OS**: every answer is evidence, and what the system believes
about you is derived from that evidence and shown back to you, never guessed.

It also doubles as an **open content pool**: lessons can be **exported to / imported from**
a git-friendly folder of Markdown + quiz YAML, so curriculum can be shared, forked, and
grown across instances (DevPedia-style) — independent of any LLM.

> Proprietary software © 2026 Jayant Singh <jayantsingh924@gmail.com>. See [LICENSE](LICENSE).

---

## Features

**Learner**
- 📚 **Learn** — a single-column focused reading view with a collapsible chapter rail, a
  basics→advanced **timeline roadmap** per framework, and source **citations** from RAG grounding.
- 🧪 **Practice** — a dedicated full-screen workspace (`/practice/<lesson>`): the lesson's quiz
  plus the coding challenge, kept out of the reading view on purpose.
- 💻 **Coding challenge** — per-lesson challenge graded live by AI (correctness, complexity, style).
- 🎙️ **Mock interview** — progressive Q&A scoped to a framework, with a `/100` scorecard.
- 💬 **Lucy** — the mentor chat (LangGraph + read-only tools), streamed over **AG-UI**. Opened
  from a lesson she is grounded in it; citations are backend-derived, never model-invented.
- 🧭 **Mentor OS** — a canonical skill graph with per-skill mastery derived from real attempts,
  surfaced as the **Learning Map**, and an **Observation Engine** whose every recommendation
  carries its evidence (*observation → evidence → recommendation → because*).
- 🗺️ **Roadmap** — a personalized week-by-week plan with task tracking.
- 📊 **Progress** — real lesson completion, exercise accuracy, streaks (no fake stats).

**Admin**
- 🏗️ **Content management** — Technology → Domain → Framework → Lesson CRUD (drag-drop domain
  tree); dataset upload for RAG.
- 🤖 **Generation** — design a syllabus, then bulk-generate lessons (durable DBOS workflows).
- ✨ **Fill gaps** — token-frugal regenerate that only fills *missing/empty* sections & exercises.
- 📦 **Content pool** — **Export / Import** the whole corpus as a shareable zip of Markdown + YAML.

---

## Stack

- **Backend:** FastAPI (Python ≥ 3.14), SQLAlchemy, Pydantic, PostgreSQL + **pgvector**, Redis,
  **DBOS** (durable generation workflows), **Alembic** (migrations). Package manager: **uv**.
- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind, Zustand, Axios, react-markdown.
- **AI:** generation/chat fail over in priority order **OpenAI → OpenRouter → Groq → NVIDIA →
  Gemini → Hugging Face**; embeddings always via HF.
- **Infra:** Docker Compose (db / redis / backend / frontend).

---

## Quickstart (Docker is the source of truth)

```bash
cp .env.example .env        # then fill keys (see below)
docker compose up -d --build
# Frontend  http://localhost:3000   |   API  http://localhost:8000/docs
docker compose logs -f backend
```

- **Login** (seeded admin): `jayantsingh924@gmail.com` / set via `ADMIN_EMAIL`/`ADMIN_PASSWORD`. Admins land on `/admin`.
- **AI keys** are optional — without any key the app runs in a deterministic dev-fallback mode.
- Backend deps changed → `up -d --build backend`. Frontend changed → `up -d --build frontend`.

### Schema changes
New **tables** are auto-created on startup (`create_all`). To **alter** existing tables, use Alembic:
```bash
docker compose exec backend alembic revision --autogenerate -m "what changed"
docker compose exec backend alembic upgrade head
```

---

## The Content Pool

Praxis924's curriculum lives in Postgres, but it can be serialized to a portable, git-friendly
folder so anyone can contribute and grow it. See [docs/features/content-pool.md](docs/features/content-pool.md).

```
content_pool/
  <technology>/<framework>/
    01-<lesson>.md          # reading: front-matter + ## sections
    quizzes/01-<lesson>.yaml # practice exercises
```

- **Export:** Admin → **Export pool**, or `python -m app.scripts.export_pool`.
- **Import:** Admin → **Import pool** (upload zip), or `python -m app.scripts.import_pool <dir>`.
- **Validate (pre-PR):** `python -m app.scripts.validate_pool content_pool`.
- Imports are **idempotent** (existing lessons skipped); contributing = drop files → import → live.

---

## Repository layout

```
backend/app/
  api/v1/        auth, users, chat, roadmap, interview, progress, admin, content
  core/          config, database, security, exceptions, seed, dbos_instance, utils
  models/        user, chat, content (Technology/Domain/Framework/ContentItem/...),
                 progress, skill, mentor_observation, challenge, messaging, notification
  repositories/  user_repository, content_repository, progress_repository
  schemas/       pydantic IO models
  services/      llm_service, embeddings, datasource_service (RAG),
                 lucy_service + lucy_graph (the mentor chat), observation_engine,
                 mastery/practice services (the learner model),
                 content_generation (+ fill-gaps), generation_workflow (DBOS),
                 content_ingestion, pool_service (export/import)
  scripts/       export_pool, import_pool, validate_pool, ingest_python_topics
  migrations/    Alembic env + versions
  tests/         pytest (unit + live-stack integration)
frontend/src/
  app/(dashboard)/   learner: dashboard, learn/*, roadmap, chat (Lucy), messages, progress
  app/admin/         admin console: technologies → domain tree → frameworks → content/[id]
  services/          api-client, *-service.ts (content, progress, roadmap, chat, stream, admin, auth)
  components/         markdown, chat-dock (DMs), badges
content_pool/      shareable curriculum (Markdown + quiz YAML)
docs/              architecture/ decisions/ product/ features/ plans/ ops/ — see docs/README.md
```

---

## Docs & contributing

- Architecture, API, DB design, ADRs, product docs, and runbooks live in [`docs/`](docs/) —
  see [docs/README.md](docs/README.md) for the index and where new docs should go.
- Engineering conventions and gotchas for contributors (and Claude Code) are in [CLAUDE.md](CLAUDE.md).
- Changes are tracked in [CHANGELOG.md](CHANGELOG.md). See [CONTRIBUTING.md](.github/CONTRIBUTING.md) and [SECURITY.md](.github/SECURITY.md).
