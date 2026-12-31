# Praxis924

<div align="center">
  <img src="docs/assets/praxis924-learning-loop.svg" alt="Praxis924 turns structured curriculum into quality-checked lessons, learner practice, evidence, and a personalized next step." width="100%" />

  <p><strong>Open-source learning platform for software engineers.</strong><br />Build a curriculum, practice real skills, and let learning evidence guide what comes next.</p>

  <p>
    <a href="https://github.com/jayantsingh924/praxis924/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/jayantsingh924/praxis924/ci.yml?branch=main&label=CI" alt="CI status" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/application%20code-MIT-2dd4a7" alt="Application code license: MIT" /></a>
    <a href=".github/CONTRIBUTING.md"><img src="https://img.shields.io/badge/contributions-welcome-6478ff" alt="Contributions welcome" /></a>
  </p>

  <p>
    <a href="#quickstart">Quickstart</a> ·
    <a href="#features">Features</a> ·
    <a href="#architecture">Architecture</a> ·
    <a href="docs/README.md">Documentation</a> ·
    <a href=".github/CONTRIBUTING.md">Contribute</a>
  </p>
</div>

Created and maintained by **Jayant Singh**; see [AUTHORS](AUTHORS).

> Application code, this README, and original project documentation visuals are licensed under the
> [MIT License](LICENSE). Curriculum and existing screenshots/media remain outside that grant while
> their source and reuse rights are reviewed. The production curriculum lives in a private repository;
> this repo ships an MIT sample pool in [`content_pool_sample/`](content_pool_sample/README.md).
> Contributions are welcome—start with [Contributing](.github/CONTRIBUTING.md).

---

## Table of Contents

- [What this is](#what-this-is)
- [Features](#features)
- [Architecture](#architecture)
- [The AI system](#the-ai-system)
- [Tech stack](#tech-stack)
- [Quickstart](#quickstart)
- [Local development](#local-development)
- [Configuration](#configuration)
- [Repository layout](#repository-layout)
- [The Content Pool](#the-content-pool)
- [Testing](#testing)
- [Deployment & CI/CD](#deployment--cicd)
- [Documentation](#documentation)
- [Security](#security)
- [Community support](#community-support)
- [License](#license)
- [Commercial services](#commercial-services)

---

## What this is

Praxis924 closes an authoring-to-learning loop:

**Admin** defines a syllabus (`Technology → Domain → Framework → Lesson`) → the platform
AI-generates each lesson (four explanatory sections, each passed through an AI review/improve loop,
plus interactive exercises), optionally grounded in an uploaded dataset via **RAG** → the admin
reviews, fills gaps, and publishes.

**Learner** reads published lessons, works interactive exercises, attempts an AI-graded coding
challenge, chats with **Lucy** (the AI mentor), runs mock interviews, and follows a personalized
roadmap — while **Mentor OS** derives what the system believes about the learner from real
evidence (attempts, quizzes, challenges), never guesses.

**Every answer is evidence, and every belief is derived from that evidence and shown back.**

It is also a **portable content pool**: curriculum can be exported to / imported from a
git-friendly folder. The production curriculum is kept in a private repository; the open-source
repo includes a small MIT sample pool, [`content_pool_sample/`](content_pool_sample/README.md), so
the app and CI run without it.

---

## Features

### Learner
- **Learn** — a focused, single-column reading view with a collapsible chapter rail, a
  basics→advanced timeline per learning path, and source **citations** from RAG grounding.
- **Practice** — a dedicated full-screen workspace per lesson: the checkpoint quiz plus the coding
  challenge, kept out of the reading view on purpose.
- **Coding challenge** — per-lesson challenge graded live by AI (correctness, complexity, style).
- **Mock interview** — quick questions, fill in the blanks, explanations and code, only from lessons you finished, with a `/100` result.
- **Lucy** — the AI mentor chat, streamed over **AG-UI** (with the production engine, a LangGraph agent with read-only tools);
  opened from a lesson she is grounded in it, and citations are backend-derived, never
  model-invented.
- **Mentor OS** — a canonical skill graph with per-skill mastery derived from real attempts
  (the Learning Map), plus an **Observation Engine** whose every recommendation carries its
  evidence: *observation → evidence → recommendation → because*.
- **Roadmap** — a personalized, week-by-week plan built from the real curriculum with task tracking.
- **Progress** — real lesson completion, exercise accuracy, and streaks. No fabricated stats.
- **Messaging & notifications** — real-time 1-on-1 and group DMs (WebSocket + Redis pub/sub)
  between mutually-following users, plus a general notification center.
- **PWA** — installable, offline-capable, with push notifications.

### Admin
- **Content management** — `Technology → Domain → Framework → Lesson` CRUD with a drag-drop domain
  tree, and dataset upload for RAG grounding.
- **Generation** — design a syllabus, then bulk-generate lessons through durable, resumable
  workflows.
- **Fill gaps** — token-frugal regeneration that only fills missing/empty sections and exercises
  (zero LLM calls when nothing is missing).
- **Quality gates** — deterministic validators plus an LLM review layer; lessons cannot be published
  without passing.
- **Content pool** — export / import the corpus as a zip of Markdown + quiz YAML.

---

## Architecture

A three-tier architecture for self-hosted deployment: services run inside a private Docker
bridge network and are exposed through a reverse proxy (TLS, rate limits, and security headers).

```text
                 Public Internet (80 / 443)
                          │
                          ▼
                  Nginx reverse proxy
          (TLS · rate limits · security headers · WebSocket upgrade)
              │                                │
     "/" ─────┘                                └───── "/api/*"
              ▼                                ▼
   ┌────────────────────┐          ┌─────────────────────┐
   │  praxis924_frontend │          │   praxis924_backend  │
   │  Next.js 16 (3000)  │          │   FastAPI (8000)     │
   └────────────────────┘          └──────────┬──────────┘
                                              │
                       ┌──────────────────────┼──────────────────────┐
                       ▼                      ▼                      ▼
              ┌────────────────┐    ┌────────────────┐      ┌────────────────┐
              │ praxis924_redis │    │  praxis924_db   │      │   (optional)   │
              │  cache / queue  │    │ PostgreSQL 16   │      │   LLM APIs     │
              └────────────────┘    │ + pgvector      │      │  + HF embed    │
                                    └────────────────┘      └────────────────┘
```

**Request flow (simplified):**

1. **Auth** — email/password (JWT access + refresh, bcrypt, brute-force throttling) or an
   LLM/embedding API key in `.env`.
2. **Content reads** — `/api/v1/content/*` projection endpoints serve the canonical hierarchy
   (Technology → Domain → Framework → Lesson) from Postgres.
3. **AI generation** — admin-triggered generation runs as a **DBOS durable workflow**, resumable
   after restart; concurrency is serialized to respect provider rate limits.
4. **Real-time** — Lucy streams over **AG-UI/SSE**; direct messaging uses a **WebSocket** with a
   **Redis pub/sub** backplane for cross-worker fan-out.
5. **RAG** — during generation, top-K chunks from the framework's uploaded dataset are retrieved
   via pgvector cosine search (with keyword/first-N fallback) and used to ground the lesson.

---

## The AI system

The AI surface is not a single wrapper around one LLM — it is a layered system with four
subsystems, each with its own model:

### 1. LLM gateway ([`backend/app/integrations/ai/llm_service.py`](backend/app/integrations/ai/llm_service.py))
- One singleton routes every LLM call through **`_chat()`**, which fails over across providers in
  priority order: **OpenAI → OpenRouter → Groq → NVIDIA → Gemini → Hugging Face** (first provider
  with a configured key wins).
- Per-call failover with **provider cooldowns** (a provider that just hit quota is skipped), Groq's
  mandatory `User-Agent` header (Cloudflare 403 without it), and a **Redis response cache**
  (unchanged input never re-spends tokens).
- **Paid providers (OpenAI / OpenRouter) are blocked in production** unless
  `ALLOW_PAID_PROVIDERS=true` — a blast-radius guard against an accidental key silently spending.
- No key configured → deterministic placeholder content (development fallback).
- **Embeddings always use Hugging Face** (`all-MiniLM-L6-v2`, 384-dim) — independent of the
  generation provider.
- LangChain/LangGraph code reaches the LLM only through `LLMServiceRunnable` (an adapter over
  `_chat()`); native provider classes are banned and CI enforces it.

### 2. RAG grounding ([`backend/app/domains/curriculum/services/datasource_service.py`](backend/app/domains/curriculum/services/datasource_service.py))
- Admin uploads a dataset per framework → chunked (alpaca-aware) → embedded via HF → stored in
  **pgvector**.
- Retrieval = vector cosine search, with `ILIKE` keyword then first-N fallback.
- The grounded source is capped (`MAX_SOURCE_CHARS`) because it is re-sent in every prompt and
  blows token-per-minute budgets.

### 3. Content generation ([`backend/app/domains/curriculum/workflows/generation_workflow.py`](backend/app/domains/curriculum/workflows/generation_workflow.py), DBOS)
- **DBOS durable workflow** per lesson: build grounded source → generate four sections
  (`main_explanation`, `practical_explanation`, `key_principles`, `summary`), each with an **AI
  review/improve loop** (score < 7 → improve, max 2 rounds) → generate exercises (10 MCQs, slot-key
  identified) → persist + citations.
- **Exercise identity contract** (ADR 0010): exercises are upserted on `(lesson_id, slot_key)`,
  never delete-then-insert, so regenerating a lesson can never wipe learner attempt history.
- **Fill gaps** regenerates only what is missing and filters out fallback placeholders so an outage
  never persists junk.
- The whole pipeline is deterministic-first: **quality is gated by deterministic validators +
  advisory LLM review**, with human final authority.

### 4. Lucy + Mentor OS (the learner model)
- **Lucy** (`domains/mentor/services/lucy_service.py`, turn run by the engine tutor). The open-source basic engine answers with one
  LLM call per turn and no tools. The production engine (private `praxis924-core`) runs a LangGraph agent with **4 read-only tools**
  (`search_curriculum`, `recent_mistakes`, `find_practice_exercise`, `current_progress`), tool
  calls as marker+JSON (works identically across all four providers), one LLM call per turn
  (answer **or** tool), a hard call budget, bounded token-budgeted history with a persisted summary,
  per-learner daily limits (fail-open), and a lightweight marker-based safety guardrail. Transport
  is **AG-UI**, not raw SSE.
- **Mentor OS** — the evidence engine: a **skill graph** (two-level canonical/framework model,
  ADR 0018) → a **mastery engine** (skill state derived deterministically from attempts, ADR 0019)
  → an **observation/recommendation engine** (ADR 0024) whose mandatory chain is *observation →
  evidence → recommendation → because*, rendered to the learner as the Learning Map, mentor
  observations, and "Today's Mission".
- **Journey Authority** (ADR 0027) — a single server-side model answering *"what is the ONE thing
  to do next, and where?"*, composing resume state + the lesson-state ladder with a closed act
  vocabulary (`reason_code` + `certainty`). The learning state itself is a **single server-owned
  model** (ADR 0021) — no feature computes its own progression.

---

## Tech stack

| Layer | Technology |
| --- | --- |
| **Backend** | Python ≥ 3.14, FastAPI, SQLAlchemy 2, Pydantic v2 (+ pydantic-settings) |
| **Workflows** | **DBOS** (durable, Postgres-backed generation workflows — not Redis) |
| **Database** | PostgreSQL 16 + **pgvector** (RAG embeddings), **Alembic** migrations |
| **Cache / backplane** | Redis (LLM response cache, rate limits, pub/sub for messaging) |
| **AI / LLM** | OpenAI, OpenRouter, Groq, NVIDIA NIM, Gemini, Hugging Face (failover chain); LangGraph + langchain-core (agent); `ag-ui-protocol` (streaming); HF embeddings |
| **Code execution** | Wandbox / Piston sandbox (`CODE_RUNNER_PROVIDER`) |
| **Auth** | JWT (python-jose) + bcrypt/passlib, email verification, brute-force throttling |
| **Payments** | Razorpay Subscriptions (shipped behind a flag, off by default) |
| **Frontend** | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS, Zustand, Axios, TanStack Query, Monaco editor, react-markdown, mermaid, dnd-kit |
| **PWA** | Web app manifest + service worker + push (VAPID) |
| **Testing** | pytest (backend unit, contract, and live-stack integration), Playwright (frontend e2e) |
| **Infra** | Docker Compose (db / redis / backend / frontend), reverse proxy, GitHub Actions CI/CD, GHCR image registry |

---

## Quickstart

```bash
make setup     # creates .env, installs deps — then fill in .env (see Configuration)
make up        # build + start everything
# Frontend  http://localhost:3000   |  API  http://localhost:8000/docs
make logs      # live backend logs
make down      # stop (keeps data)   |   make reset = wipe the DB and start fresh
```

Run `make` to list every command. Full guide, including Windows setup:
**[docs/getting-started/commands.md](docs/getting-started/commands.md)**. No `make`? Every target is
a plain `docker compose` / `uv` / `npm` command — read the [`Makefile`](Makefile).

- **Login** — a seeded admin is created on startup from `ADMIN_EMAIL` / `ADMIN_PASSWORD` and
  redirected to `/admin`.
- **AI keys are optional** — without any key the app runs in a deterministic dev-fallback mode
  (placeholders, no real LLM calls).
- Backend deps changed → `docker compose up -d --build backend`. Frontend changed →
  `docker compose up -d --build frontend`.
- After pulling changes that update both apps or their dependencies, rebuild and restart both images:

  ```bash
  docker compose build backend frontend
  docker compose up -d backend frontend
  docker compose ps
  ```

  For a single step, `docker compose up -d --build backend frontend` also builds and starts both.

### Schema changes

New **tables** are auto-created on startup (`create_all`). To **alter** existing tables, use Alembic:

```bash
docker compose exec backend alembic revision --autogenerate -m "what changed"
docker compose exec backend alembic upgrade head
```

CI runs a migration-drift check (`scripts/check_migration_drift.sh`) and CD aborts before running
migrations against an unstamped production database.

---

## Local development

Docker is the source of truth for anything shipped/tested end-to-end, but day-to-day iteration runs
backend/frontend natively with only `db` + `redis` in Docker:

```bash
make dev       # db + redis in Docker; backend (uvicorn --reload) + frontend (next dev) locally
```

`make dev` reuses the root `.env` and swaps the Docker hostnames (`db`, `redis`) for `localhost`, so
no separate `backend/.env` is needed. The frontend calls `http://localhost:8000/api/v1` on its own
when served from `localhost`. If a stray dev server holds a port, `make kill` frees 3000/8000.

---

## Configuration

All configuration is environment-driven (`.env`; git-ignored). Key settings:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL`, `REDIS_URL` | Postgres + Redis connection strings |
| `OPENAI_API_KEY` / `OR_API_KEY` / `GROQ_API_KEY` / `NVIDIA_API_KEY` / `GEMINI_API_KEY` / `HF_TOKEN` | LLM providers — first configured wins the failover chain |
| `ALLOW_PAID_PROVIDERS` | Permit OpenAI/OpenRouter in production (default `False`) |
| `REVIEW_LLM_PROVIDER` | Force a specific provider for the independent lesson-quality review |
| `HF_TOKEN`, `EMBED_MODEL`, `EMBED_DIM` | RAG embeddings (Hugging Face) |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_PROMPTS_ENABLED` | Optional LLM tracing, cost dashboard and prompt overrides ([docs/architecture/langfuse.md](docs/architecture/langfuse.md)) |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Seeded admin account on startup |
| `CODE_RUNNER_PROVIDER` | `wandbox` (default) or `piston` (self-hosted) for the challenge sandbox |
| `SEQ_URL`, `SEQ_ADMIN_PASSWORD_HASH`, `SEQ_REQUIRE_INGESTION_AUTH` | Structured logging sink (Seq) |
| `NEXT_PUBLIC_SITE_URL` | SEO/canonical URLs — a **build-time** ARG, not a runtime env |
| `SUBSCRIPTION_ENFORCED`, `SUBSCRIPTION_ALLOW_PRODUCTION` | Razorpay subscriptions (off by default) |

See `backend/app/core/config.py` for the full, documented settings model.

---

## Repository layout

```
backend/app/
  api/           shared dependencies + versioned router composition
  core/          configuration, database, security, logging, middleware, exceptions, prompt registry
  domains/       identity, curriculum, learning, mentor, community, administration
                 (each owns its api/, models/, repositories/, schemas/, services/)
  engine/        the open-source "basic" engine (prompts, authoring, Lucy tutor) + the ENGINE_PROVIDER loader
  integrations/  reusable AI, embeddings, email, payment adapters, Langfuse tracing (observability/)
  models/        explicit registry of every domain model for Alembic/create_all
  scripts/       export_pool, import_pool, validate_pool, regen helpers
  seed_data/     bundled seed datasets
  tests/         pytest (unit + live-stack integration)
  main.py        application composition + DBOS workflow registration
backend/migrations/  Alembic environment + versioned schema alterations
frontend/src/
  app/(dashboard)/   learner: dashboard, learn/*, roadmap, chat (Lucy), messages, progress
  app/admin/         admin console: technologies → domain tree → frameworks → content/[id]
  domains/           identity, curriculum, learning, mentor, community, administration
                     (mirror the backend domains; each owns api/, components/, hooks/, store/, lib/)
                     + marketing (frontend-only: public site, blog)
  shared/            api client, session, ui primitives, motion, pwa, site chrome, i18n
content_pool_sample/  MIT sample curriculum for local dev and CI (production pool is private)
docs/              architecture/ decisions/ product/ features/ plans/ ops/ — see docs/README.md
assets/lucy-source/  original Lucy artwork (source for frontend/public/lucy/; not covered by the MIT license)
```

---

## The Content Pool

Praxis924's curriculum is the canonical, portably serializable store (ADR 0015): the database is a
projection of the content-pool folder, and the folder is a faithful, lossless, slug-keyed JSON
representation of every lesson. The production pool lives in a private repository that maintainers
clone into `./praxis924-core` (its `content/` folder is the pool); everyone else uses the sample pool by setting
`CONTENT_POOL_DIR=./content_pool_sample` in `.env` (the default in `.env.example`).

```text
content_pool_sample/
  <technology>/<domain>/
    manifest.json  learning-paths.json  lessons.json  sections.json  exercises.json
```

- **Export (DB → pool):** `python -m app.scripts.export_content_pool <tech> <domain> <out-dir>`.
- **Import (pool → DB):** Admin → **Canonical Content Sync** (pull), or `python -m app.scripts.import_content_pool <pool>/<tech>/<domain> --status draft`.
- **Gate (pre-PR):** `DATABASE_URL=sqlite:///./ci_gate.db python -m app.scripts.ci_content_gate ../content_pool_sample`.
- Imports are **idempotent** (existing lessons skipped, upserted by slug / `slot_key`); contributing
  = drop files → import → live.

See [docs/features/content-pool.md](docs/features/content-pool.md).

---

## Testing

- **`make check`** (~2.5 min, no Docker) — frontend lint + build, backend tests, content gate. Run it
  while you work.
- **`make verify`** (~40 min) — everything above plus the migration-drift check, live-stack
  integration tests and the Playwright suite. Run it once before a PR.
- **Backend** — `make test` (pytest in parallel; live-stack integration is behind the
  `integration` marker).
- **Frontend** — `make test-e2e` (Playwright, desktop + mobile 375px specs for the learner journey,
  admin console, and production acceptance). `next build` type-checks.

What each check covers and how to read a failure: [docs/getting-started/testing.md](docs/getting-started/testing.md).
- **CI** (`ci.yml`) — backend pytest + migration-drift check; frontend lint + build (with
  `NEXT_PUBLIC_SITE_URL` validation); builds ARM images and pushes them to GHCR.

See [docs/ops/testing-policy.md](docs/ops/testing-policy.md) for how much to verify at each stage.

---

## Deployment & CI/CD

- **Production** = a Docker Compose stack behind a TLS reverse proxy. Operators configure their
  own host, domain, cloud resources, and credentials; the repository does not publish live
  deployment identifiers.
- **CD** ([`scripts/auto-deploy.sh`](scripts/auto-deploy.sh)) runs on the server from a timer. When
  `main` has passed CI it downloads that commit's images, backs up the database, restarts the app,
  and rolls back if the new version is unhealthy. Changes with a database migration wait for a person.
- Migrations run with a **pre-flight stamp check** that aborts before running against an unstamped
  production database.

Full runbooks: [docs/ops/production-deployment.md](docs/ops/production-deployment.md) ·
[plans/aws-ec2-deployment-plan.md](docs/plans/aws-ec2-deployment-plan.md).

---

## Documentation

The canonical work tracker (what is done, next, left) is
[`docs/project-plan.md`](docs/project-plan.md). The full index lives in
[docs/README.md](docs/README.md):

- **Getting started** — [everyday `make` commands](docs/getting-started/commands.md), [testing guide](docs/getting-started/testing.md), developer handbook
- **Architecture** — system / DB / API design, content model, learner projection, [AI system](docs/architecture/ai-system.md), [prompts](docs/architecture/prompts.md), [Langfuse](docs/architecture/langfuse.md)
- **Decisions** — 30+ ADRs (RAG, DBOS, exercise identity, content pool, Mentor OS, …)
- **Ops** — runbooks: production deployment, SRE troubleshooting playbook, structured logging
- **Product** — PRD, SRS, experience manifesto, journey audits
- Contributor setup, development workflow, and pull request guidance:
  [`.github/CONTRIBUTING.md`](.github/CONTRIBUTING.md)

---

## Security

- **Auth hardening** — JWT with refresh-token revocation on password change, bcrypt, one shared
  password-strength policy, email verification enforced at login, Redis-backed login/registration
  throttling (fails open), registration enumeration closed, API docs gated outside production.
- **Headers** — CSP + security headers enforced at Nginx; HSTS enabled after TLS is confirmed.
- **LLM safety** — prompt-injection fencing for Lucy's tools, marker-based content guardrails,
  per-learner daily limits (fail-open), `chat_audit_log` on every turn, and no native provider
  classes outside the gateway.
- **Hardening tracker** — open items (scheduled backups, prod observability, secrets hygiene,
  rate limiting on AI generation) are tracked in
  [`docs/project-plan.md` §4](docs/project-plan.md). See also [`.github/SECURITY.md`](.github/SECURITY.md).

---

## Community support

Use GitHub issues and pull requests for community questions and proposed changes.
The project is under development; no support response time or service-level
commitment is promised for the community repository.

## License

Praxis924 application code and project documentation are licensed under the
[MIT License](LICENSE), and so is the sample curriculum in
[`content_pool_sample/`](content_pool_sample/README.md). The production curriculum is not part of
this repository. Existing screenshots, illustrations, and other media have not completed their source and rights
review and are excluded from that grant. Original documentation visuals created for this project,
including the learning-loop diagram above, are covered as project documentation.

## Commercial services

The project may offer paid hosted access, support, implementation, or consulting
as it grows. The MIT License permits those services while keeping the code open
for community use and contributions. It also permits others to offer services
using the software. See [Contributing](.github/CONTRIBUTING.md) for how
contributions are licensed and what that means for any future license change.
For commercial inquiries, contact Jayant Singh at
[jayantsingh924@gmail.com](mailto:jayantsingh924@gmail.com).
