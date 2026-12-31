# Praxis924 Project Architecture & Status Report

> ⚠️ **Point-in-time report; catalog hierarchy superseded (2026-07-21).** The catalog is
> now Technology → **Domain** → Framework; `Framework.technology_id` was removed. See
> [`content-v2.md`](content-v2.md) + [ADR 0011](../decisions/0011-content-v2-domain-hierarchy.md).

This document is a codebase-grounded architecture and status report for Praxis924. It was produced by inspecting the repository structure, backend FastAPI modules, SQLAlchemy models, service layer, AI pipeline, frontend Next.js routes/services, Docker/infra files, docs, migrations, and tests.

## 1. Executive Summary

Praxis924 is an AI-powered technical skill practice and learning workspace for software engineers. It combines a learner-facing curriculum platform, an admin content-generation console, an AI teacher named Lucy, coding challenges, progress tracking, social/messaging features, PWA support, and production deployment scaffolding.

The core problem it solves is turning a technology curriculum into structured lessons and practice loops: admins define technologies and learning paths, generate or import lesson content, review/edit/publish it, and learners consume lessons with exercises, tutor support, roadmaps, progress tracking, discussions, notes, bookmarks, and coding practice.

Target users:

| User | Needs |
| --- | --- |
| Learners / software engineers | Learn technologies, follow a roadmap, practice lessons, ask an AI tutor, track progress, review spaced-repetition items, and solve coding challenges. |
| Admins / curriculum owners | Manage technologies, frameworks/learning paths, lesson drafts, AI generation, publishing, discussions, reports, users, analytics, trash, and content-pool import/export. |
| Future operators | Deploy, back up, monitor, migrate, and maintain a Postgres/Redis/FastAPI/Next.js SaaS stack. |

Current maturity level: advanced MVP / early Phase 1 product. The codebase has a real application architecture, durable workflows, tests, Docker, production notes, and many product surfaces. It is not yet a polished Phase 1 SaaS because observability, secrets discipline, migration discipline, auth/session hardening, external monitoring, billing/tenant readiness, CI/CD confidence, content QA, and production runbooks still need tightening.

Current implementation status:

| Area | Status | Notes |
| --- | --- | --- |
| Core learner app | Partially complete to complete | Lesson browsing, lesson view, progress, review queue, achievements, roadmap, chat, practice, saved lessons, notes, discussions, PWA hooks exist. |
| Admin console | Partially complete to complete | Content library, users, analytics, discussions, contributions, blog, trash, generation workflows, RAG data sources, lesson editing exist. |
| AI lesson generation | In progress / functional | DBOS durable workflow, LLM abstraction, RAG grounding, scoring/improvement, glossary, MCQ generation, fill-gaps, revise workflows exist. |
| Lucy AI teacher | Functional with safeguards | AG-UI event stream + LangGraph turn runtime + 4 read-only tools + 7-step error correction. Prompt/style/grounding/safety/audit/data-export-delete all present. Answer quality is unmeasured (eval deferred). See ADR 0009 and `openspec/changes/upgrade-lucy-agentic`. |
| Lesson tutor | Removed | Was dead code (imported by nothing, no route existed) long before deletion, while this table called it functional. Lucy owns lesson-anchored tutoring via a `lesson_id`-scoped session. |
| Database | Functional but hybrid | SQLAlchemy models plus Alembic migrations, but startup still uses `Base.metadata.create_all`. |
| Deployment | Partially production-ready | Docker Compose, non-root images, Nginx config, Terraform skeleton, backup scripts exist. Needs real ops hardening. |
| Testing | Moderate | Backend tests cover auth, Lucy, progress, messaging, content deletion, generation integration, social notifications, engagement, users. Frontend tests are not evident. |

Production ready today:

- Dockerized FastAPI, Next.js, Postgres/pgvector, and Redis services.
- JWT-based auth with access/refresh tokens and production `SECRET_KEY` validation.
- Admin role guard on backend and frontend.
- Durable lesson generation using DBOS with run history and failure handling.
- Postgres-backed content/progress/social/messaging data model.
- Nginx reverse proxy example with WebSocket handling, API rate limiting, security headers, and upload size config.
- Health and readiness endpoints.
- Backup/restore scripts and Terraform skeleton for EC2/EBS/S3.

Experimental or not fully hardened:

- AI output quality and automated review beyond section score loops.
- Multi-provider LLM failover behavior under real quota pressure.
- ~~LangChain tutor path vs custom Lucy path consistency.~~ Resolved: the tutor is deleted, and native LangChain provider classes are now banned outside `llm_service.py` with a CI-enforced AST guard (ADR 0009).
- PWA offline write queue and push notifications, which exist but need field validation on real devices.
- Direct messaging and push features are newly added in the worktree and should be tested under multi-user conditions.
- Content versioning is numeric only; full editorial/version history is not implemented.
- Observability is mostly application logging, not full production tracing/metrics/alerts.

Biggest architectural strengths:

- Clear separation between API modules, repositories, models, services, schemas, prompts, and frontend service clients.
- Durable generation workflows with DBOS rather than fragile in-process background tasks.
- RAG grounding with pgvector plus keyword/fallback retrieval and persisted lesson citations.
- Admin generation run history and failure state instead of silent background failures.
- Strong product surface breadth for a learning SaaS: content, progress, review, chat, social, messaging, push, admin analytics, and content QA hooks.
- Non-root production containers and documented Nginx/EC2 deployment strategy.

Biggest technical debt:

- Hybrid schema management: Alembic exists, but `Base.metadata.create_all` still runs at startup.
- Some docs/config comments disagree with code, especially LLM provider priority.
- Secrets/key hygiene needs review: `backend/private_key.pem` and `backend/public_key.pem` are present as untracked files in the worktree.
- No obvious frontend unit/e2e test suite.
- Auth tokens are stored in `localStorage`, which is simple but increases XSS blast radius.
- Rate limiting is mostly Nginx-level and not targeted per auth/generation/user action.
- Raw JSON stored in `Text` columns in several places instead of typed JSONB.
- AI system has multiple overlapping paths: custom `llm_service`, LangChain tutor chain, provider docs, and config comments are not fully unified.

## 2. Overall Architecture

Praxis924 is a containerized full-stack web application:

```text
Browser / PWA
    |
    v
Next.js 16 App Router frontend
    |
    | REST, SSE, WebSocket
    v
FastAPI backend under /api/v1
    |
    +--> SQLAlchemy repositories/services
    |       |
    |       v
    |   PostgreSQL 16 + pgvector
    |
    +--> Redis
    |       +--> LLM response cache
    |       +--> messaging WebSocket backplane
    |
    +--> DBOS
    |       +--> durable lesson-generation workflows
    |       +--> scheduled streak reminder workflow
    |
    +--> External AI/code/email/push APIs
```

### Main Runtime Layers

| Layer | Implementation | Responsibility |
| --- | --- | --- |
| Frontend | `frontend/src/app`, Next.js 16, React 19, Tailwind | Learner UI, admin console, auth shell, PWA registration, API calls, streaming UI, WebSocket messaging. |
| Backend API | `backend/app/api/v1`, FastAPI | Authenticated REST/SSE/WebSocket API grouped by product module. |
| Backend domain services | `backend/app/services` | AI orchestration, generation, data-source indexing, messaging, push, code execution, achievements, progress workflows. |
| Persistence | `backend/app/models`, `backend/app/repositories`, Postgres | Relational data, vector embeddings, progress, content, messaging, audit logs. |
| AI layer | `llm_service.py`, `llm_runnable.py`, `lucy_service.py`, `lucy_tools.py`, `prompts.py` / `prompts_langfuse.py` per domain | Lesson generation, curriculum generation, Lucy chat (LangGraph turn + 4 tools), grading, interviews, roadmaps, metadata extraction. |
| Durable workflow | DBOS in `generation_workflow.py` and `streak_reminder_workflow.py` | Crash-resumable generation and scheduled push reminders. |
| Redis | `settings.REDIS_URL` | LLM response cache and real-time messaging pub/sub. |
| Deployment | Docker Compose, Nginx docs, Terraform skeleton | Local/prod topology, reverse proxy, EC2/EBS/S3 plan. |

### Request Flow

```mermaid
flowchart TD
  U[User Browser] --> F[Next.js Frontend]
  F --> A[FastAPI /api/v1]
  A --> R[Repositories]
  R --> DB[(Postgres + pgvector)]
  A --> S[Services]
  S --> Redis[(Redis)]
  S --> LLM[LLM Providers]
  S --> Code[Wandbox or Piston]
  A --> WS[WebSocket Manager]
  WS --> Redis
```

### Content Generation Flow

```mermaid
flowchart TD
  Admin[Admin clicks Generate] --> API[POST /api/v1/admin/content/:id/generate]
  API --> Run[Create GenerationRun queued]
  Run --> DBOS[DBOS Queue lesson_generation]
  DBOS --> Ground[Retrieve RAG chunks or raw_content]
  Ground --> Sections[Generate, score, improve sections]
  Sections --> Glossary[Generate glossary]
  Glossary --> Plan[Extract metadata and plan exercises]
  Plan --> MCQ[Generate MCQs]
  MCQ --> Persist[Persist sections, exercises, citations]
  Persist --> Done[Mark lesson generated]
```

### Real-Time Messaging Flow

```mermaid
flowchart LR
  ClientA[Client A] --> WS1[Backend worker WebSocket]
  ClientA --> API[POST message]
  API --> DB[(Postgres)]
  API --> Pub[Redis pub/sub]
  Pub --> WS1
  Pub --> WS2[Other backend worker]
  WS1 --> ClientB[Recipient sockets]
  WS2 --> ClientC[Recipient sockets]
```

### Deployment Topology

```text
Internet
  |
  v
Nginx :80/:443
  |-- /                  -> 127.0.0.1:3000 Next.js
  |-- /api/*             -> 127.0.0.1:8000 FastAPI
  |-- /api/v1/messaging/ws -> FastAPI WebSocket upgrade

Docker Compose:
  frontend :3000
  backend  :8000
  db       :5432, pgvector
  redis    :6379
```

## 3. Technology Stack

| Technology | Where | Why it is used | Important packages/files | Alternatives |
| --- | --- | --- | --- | --- |
| Python 3.14 | Backend | Modern Python runtime for FastAPI and services. | `backend/pyproject.toml`, `backend/Dockerfile` | Python 3.12/3.13 would be more conservative. |
| FastAPI | Backend API | Async-friendly API framework with OpenAPI docs and dependency injection. | `backend/app/main.py`, `backend/app/api/v1/*`, domain routers | Django REST Framework, Flask. |
| SQLAlchemy 2 | ORM | Declarative models, repositories, Postgres access. | `backend/app/domains/*/models/*`, `backend/app/domains/*/repositories/*` | Django ORM, SQLModel. |
| Alembic | Migrations | Versioned database schema changes. | `backend/migrations/*` | Flyway, raw SQL migrations. |
| PostgreSQL 16 | Database | Primary relational store. | `docker-compose.yml` | MySQL, SQLite for dev only. |
| pgvector | Vector search | Stores dataset embeddings for RAG retrieval. | `ContentChunk.embedding`, startup `CREATE EXTENSION` | External vector DB: Pinecone, Weaviate, Qdrant. |
| Redis | Cache/backplane | LLM response cache and messaging fan-out. | `llm_service.py`, `messaging_events.py`, `ws_manager.py` | Memcached for cache, Postgres LISTEN/NOTIFY for events. |
| DBOS | Durable workflows | Crash-resumable generation steps and scheduled jobs. | `generation_workflow.py`, `streak_reminder_workflow.py` | Celery/RQ/Temporal/Arq. |
| Pydantic Settings | Config | Environment-driven settings with production safety validation. | `backend/app/core/config.py` | Dynaconf, environs. |
| python-jose + bcrypt | Auth | JWT creation/validation and password hashing. | `core/security.py`, `api/deps.py` | Authlib, PyJWT, Argon2. |
| LangChain / LangGraph | Lucy's turn runtime | Graph for the tool cycle (call -> observe -> decide). Reaches the LLM ONLY via `llm_runnable.py`; native provider classes are banned and CI enforces it (ADR 0009). | `llm_runnable.py`, engine tutor (`run_turn`), `lucy_tools.py` | Hand-rolled tool loop — revisit if the tools/7-step protocol are ever descoped. |
| Groq/NVIDIA/Gemini/HF | LLM providers | Text generation, grading, curriculum, chat. Reached ONLY through `LLMService._chat` (per-call failover + cooldowns + Redis cache). | `llm_service.py` | OpenAI, Anthropic, self-hosted models. |
| Hugging Face embeddings | RAG embeddings | Feature extraction for `ContentChunk.embedding`. | `embeddings.py` | OpenAI embeddings, local sentence-transformers. |
| Wandbox/Piston | Code execution | Remote sandbox for Python execution. | `code_runner.py` | Judge0, custom sandbox, Docker firecracker. |
| PyWebPush | Push notifications | Web Push delivery. | `push_service.py`, `push.py` | Firebase Cloud Messaging. |
| Next.js 16 | Frontend | App Router, server/build pipeline, standalone output. | `frontend/src/app`, `next.config.js` | Vite SPA, Remix. |
| React 19 | UI | Component rendering. | `frontend/package.json` | React 18, Vue, Svelte. |
| Tailwind CSS | Styling | Utility CSS with custom design tokens. | `globals.css`, `tailwind.config.js` | CSS modules, Chakra, MUI. |
| Zustand | Client state | Lightweight auth/UI/chat dock stores. | `frontend/src/shared/session`, `frontend/src/shared/store`, `frontend/src/domains/*/store` | Redux Toolkit, Jotai. |
| Axios | API client | REST calls with auth/refresh interceptors. | `api-client.ts` | Fetch wrapper, React Query mutations. |
| React Query | Data fetching | Installed; usage appears limited/not central. | `@tanstack/react-query` | SWR, custom hooks. |
| Monaco Editor | Code UI | Coding challenge editor. | `code-editor.tsx` | CodeMirror. |
| Mermaid | Diagrams | Render diagrams in lesson markdown. | `package.json`, markdown renderer | D3/custom SVG. |
| Docker Compose | Runtime | Local/prod service orchestration. | `docker-compose.yml` | Kubernetes, ECS. |
| Nginx | Reverse proxy | TLS, routing, API buffering, WebSocket handling, rate limiting. | `docs/ops/nginx/praxis924.conf` | Caddy, Traefik, cloud LB. |
| Terraform | Infra skeleton | EC2/EBS/S3/IAM reproducibility. | `infra/terraform/*` | Pulumi, CloudFormation. |

## 4. Folder Structure

| Path | Purpose | Important files | Relationships |
| --- | --- | --- | --- |
| `/backend` | FastAPI application, migrations, Docker image. | `pyproject.toml`, `app/main.py`, `Dockerfile`, `migrations/` | Serves `/api/v1`, talks to Postgres/Redis/LLMs. |
| `/backend/app/api/v1` | HTTP/WebSocket route modules. | `admin.py`, `content.py`, `chat.py`, `auth.py`, `messaging.py` | Depends on schemas, repositories, services, auth deps. |
| `/backend/app/core` | Cross-cutting backend plumbing. | `config.py`, `database.py`, `security.py`, `exceptions.py` | Used by every API/service/model layer. |
| `/backend/app/models` | SQLAlchemy model definitions. | `content.py`, `user.py`, `progress.py`, `messaging.py`, `engagement.py` | Mapped to Postgres tables and migrations. |
| `/backend/app/repositories` | Database access abstractions. | `content_repository.py`, `user_repository.py`, `progress_repository.py` | Called by API/service modules. |
| `/backend/app/schemas` | Pydantic request/response schemas. | `content.py`, `chat.py`, `user.py`, `messaging.py` | API serialization boundary. |
| `/backend/app/services` | Business logic and integrations. | `llm_service.py`, `generation_workflow.py`, `lucy_service.py`, `datasource_service.py` | Coordinates repositories, LLMs, Redis, DBOS, external APIs. |
| `prompts.py` + `prompts_langfuse.py` (in `domains/curriculum`, `domains/mentor`, `engine/basic`) | Every LLM prompt, as plain data next to the code that uses it, built into versioned `PromptSpec` objects. | `prompts.py` (text), `prompts_langfuse.py` (specs); shared code in `core/prompt_registry.py` (Langfuse) and `core/prompt_safety.py` (fencing) | Imported by `llm_service.py`, the basic engine and Lucy. |
| `/backend/app/tests` | Backend pytest suite. | `test_auth.py`, `test_lucy_*`, `test_messaging.py` | Validates major backend behavior. |
| `/frontend` | Next.js frontend. | `package.json`, `next.config.js`, `Dockerfile`, `src/app` | Calls backend REST/SSE/WebSocket APIs. |
| `/frontend/src/app` | App Router pages/layouts. | `(dashboard)/*`, `admin/*`, `login`, `register`, `practice` | Defines learner/admin/public routes. |
| `/frontend/src/domains/<domain>` | Domain modules that mirror `backend/app/domains` (identity, curriculum, learning, mentor, community, administration; plus frontend-only marketing). | `api/*-service.ts`, `components/`, `hooks/`, `store/`, `lib/`, `curriculum/types.ts` | Each feature's API client, UI, state and logic live in one place. |
| `/frontend/src/shared` | Cross-cutting code with no domain knowledge (the backend `core/` equivalent). | `api/api-client.ts`, `session/use-auth-store.ts`, `ui/modal.tsx`, `ui/markdown/markdown.tsx` | Used by every domain. Must not import domains (enforced by ESLint). |
| `/frontend/public` | Static PWA assets. | `manifest.json`, `sw.js`, icons, `offline.html` | Used by root layout PWA registration. |
| `/docs` | Product, architecture, ops, features, decisions. | `docs/ops/production-deployment.md`, `docs/architecture/*` | Prior documentation and runbooks. |
| `/openspec` | Specs and change proposals. | `specs/*`, `changes/*` | Product/architecture design history. |
| `/infra/terraform` | AWS infra skeleton. | `main.tf`, `variables.tf`, `user_data.sh` | EC2/EBS/S3 backup deployment plan. |
| `/scripts` | Ops scripts. | `db-backup.sh`, `db-restore.sh`, `check_migration_drift.sh` | Database maintenance and migration checks. |
| `/content_pool` | Portable curriculum export/import area. | `README.md` | Can seed backend via `SEED_POOL_DIR`. |
| `/backend/data_source` | Local raw data source placeholder (git-ignored, excluded from the backend image). | `.gitkeep` | Raw corpora are intentionally not committed. |

## 5. Backend Deep Dive

### Application Startup

`backend/app/main.py` constructs the FastAPI app and performs important boot-time work:

- Configures logging.
- Enables the `vector` Postgres extension.
- Calls `Base.metadata.create_all(bind=engine)`.
- Seeds an admin user through `seed_admin` when `ADMIN_EMAIL` and `ADMIN_PASSWORD` are configured.
- Optionally imports a content pool from `SEED_POOL_DIR`.
- Marks orphaned `DataSourceStatus.indexing` rows as failed after a restart because raw uploaded bytes are not persisted.
- Purges expired soft-deleted content and expired read notifications.
- Launches DBOS so durable workflows resume.
- Starts the messaging WebSocket Redis subscriber.
- Mounts `/uploads` for profile photos.
- Includes the `/api/v1` router.

### API Modules

| Module | Prefix | Responsibilities |
| --- | --- | --- |
| `auth.py` | `/auth` | Register, login, refresh, forgot password, reset password. |
| `users.py` | `/users` | Current profile, profile update, avatar upload, email verification. |
| `admin.py` | `/admin` | Content pool, technologies, frameworks, curriculum generation, data sources, syllabus, generation, lesson editing, exercises, challenges, moderation, trash. |
| `admin_users.py` | `/admin/users` | User list/stats/create/update/delete/progress/activity/re-engagement. |
| `admin_analytics.py` | `/admin/analytics` | Overview metrics. |
| `content.py` | `/content` | Public/learner content browse/search, lesson view, challenges, grading, code run, code explain. |
| `chat.py` | `/chat` | Lucy sessions, messages, streaming, data export/delete. |
| `roadmap.py` | `/roadmap` | User roadmap retrieval/generation/task updates. |
| `interview.py` | `/interview` | Mock interview: options, sessions, answers, result. |
| `progress.py` | `/progress` | Summary, lesson completion, exercise attempts, achievements, review queue. |
| `contributions.py` | `/contributions` | Learner lesson submissions and admin approval/rejection. |
| `activity.py` | `/activity` | Session heartbeat and end events. |
| `social.py` | `/social` | People search/profile/follow/feed/progress/achievements. |
| `notifications.py` | `/notifications` | Notification list/read/delete. |
| `engagement.py` | `/engagement` | Lesson notes, likes, bookmarks, saved lessons, issue reports, discussions. |
| `messaging.py` | `/messaging` | Conversations, messages, read state, WebSocket. |
| `push.py` | `/push` | VAPID key and push subscription management. |

### Authentication and Authorization

`core/security.py` provides:

- `bcrypt` password verification and hashing.
- HS256 access tokens with `type=access`.
- HS256 refresh tokens with `type=refresh`.
- Email verification tokens bound to user and email.
- Password reset tokens bound to user and email.

`api/deps.py` provides:

- `get_current_user`: validates Bearer token, token type, UUID subject, active user.
- `get_optional_user`: returns user for public endpoints if a valid token exists.
- `require_admin`: checks `UserRole.admin`.

Frontend auth is persisted in `localStorage` via `use-auth-store.ts`; Axios injects the access token and uses refresh token retry on 401.

### Repositories

Repository modules isolate database operations:

- `content_repository.py`: technologies, frameworks, lessons, sections, exercises, trash, content deletion/purge.
- `user_repository.py`: user CRUD and profile updates.
- `progress_repository.py`: lesson progress, review schedules, achievements, streaks.
- `engagement_repository.py`: notes, likes, bookmarks, comments, issue reports.
- `messaging_repository.py`: conversations, participants, messages, unread counts.
- `notification_repository.py`: notification CRUD and retention.
- `follow_repository.py`: follow graph.
- `chat_repository.py` and `chat_audit_log_repository.py`: Lucy data and audit logs.

### Generation Workflow

There are two generation implementations:

- `content_generation.py`: older synchronous/background-style generation helpers plus syllabus/restructure/revision functions.
- `generation_workflow.py`: current durable DBOS workflow path for full generation, fill gaps, and lesson revision.

Current API generation endpoints enqueue DBOS workflows through:

- `enqueue_lesson_generation`
- `enqueue_fill_gaps`
- `enqueue_lesson_revise`

The workflow writes `GenerationRun` rows and mirrors state on `ContentItem.generation_status`.

### Data Source and RAG

`datasource_service.py`:

- Parses uploaded JSON data.
- Converts Alpaca-style records into text chunks.
- Caps chunks using `MAX_INDEX_CHUNKS`.
- Stores chunks first so keyword/fallback search works even if embeddings fail.
- Embeds chunks through `EmbeddingService` when `HF_TOKEN` is available.
- Retrieves chunks via vector cosine distance, keyword fallback, then first-chunk fallback.
- Persists citations during generation in `LessonCitation`.

`embeddings.py` uses Hugging Face feature extraction through the HF router and expects `EMBED_DIM=384` for `sentence-transformers/all-MiniLM-L6-v2`.

### Lucy AI Teacher

`lucy_service.py` owns Lucy's product-specific behavior:

- Chooses style based on learner experience, explicit style hint, topper opt-in, and stress markers.
- Builds curriculum grounding from lesson, framework, or technology.
- Builds exercise error-correction context only when the exercise attempt belongs to the caller.
- Adds safety instructions from `domains/mentor/prompts.py`.
- Uses heuristic safety classification for self-harm/harassment markers and direct answer-cheating requests.
- Persists messages and audit logs.
- Supports self-service export and deletion of Lucy data.

### Lesson Tutor — REMOVED

There is no separate lesson tutor. `tutor_chain.py`, `core/lc_setup.py` and
`components/lesson-tutor.tsx` were deleted; they were imported by nothing and **no tutor route ever
existed**, while this section, `specs/tutor` and `CLAUDE.md` all described it differently. Lucy owns
lesson-anchored tutoring: open `/chat?lesson_id=...` and `lucy_service.build_grounding_context` folds
that lesson's sections into her system prompt — with the safety, audit, cache and failover behaviour
the separate path never had.

Its provider singleton bound ONE provider at build time and silently lost `LLMService`'s per-call
failover. That anti-pattern is now banned outright and CI enforces it — see
[ADR 0009](../decisions/0009-langgraph-over-a-runnable-never-native-providers.md).

### Background Jobs

| Job | Implementation | Behavior |
| --- | --- | --- |
| Lesson generation | DBOS workflow and queue | Durable full generation with checkpointed steps. |
| Fill gaps | DBOS workflow | Generates only missing sections/exercises and preserves existing content. |
| Revise lesson | DBOS workflow | Revises existing non-empty sections with partial failure tolerance. |
| Data source indexing | Background task/service style | Parses and embeds uploaded JSON; restart during indexing marks source failed. |
| Streak reminders | DBOS scheduled workflow | Runs daily at 18:00 UTC and sends push reminders to users with streaks at risk. |
| Startup retention | FastAPI lifespan | Purges expired trash and read notifications on boot. |

## 6. Frontend Deep Dive

### Frontend Architecture

The frontend is a Next.js 16 App Router application. Most pages are client components that call typed service modules under `frontend/src/domains/<domain>/api` (shared HTTP plumbing in `frontend/src/shared/api`). See `folder-structure-and-strategy.md` → Frontend Strategy for the layering rules.

High-level layout:

```text
frontend/src/app
  layout.tsx                  root metadata, PWA registration, update banner, offline sync
  page.tsx                    public landing/home
  login/register/...          auth flows
  (dashboard)/layout.tsx      learner app shell
  admin/layout.tsx            admin shell and role guard
```

### Learner UI

Learner routes:

| Route | Purpose |
| --- | --- |
| `/dashboard` | Learner home/dashboard. |
| `/search` | Content search. |
| `/chat` | Lucy AI Teacher. |
| `/messages` | Direct/group messaging surface. |
| `/roadmap` | Personalized roadmap. |
| `/learn` | Learning library entry. |
| `/learn/technologies/[techSlug]` | Technology-specific learning paths. |
| `/learn/frameworks/[fwId]` | Lessons under a framework/path. |
| `/learn/frameworks/[fwId]/interview` | Redirects to `/mock-interview?path=`. |
| `/learn/lessons/[lessonId]` | Lesson reader with sections, exercises, notes, discussions, tutor. |
| `/practice/[lessonId]` | Coding challenge practice (`?tab=challenge`). Without it, redirects to the lesson's Quiz screen. |
| `/mock-interview` | Mock technical interview. |
| `/progress` | Progress and achievements. |
| `/saved` | Bookmarked lessons. |
| `/notes` | User notes. |
| `/profile` | Profile, avatar, email verification, push settings. |
| `/people`, `/people/[userId]` | Still present, but `next.config.js` redirects old `/people` links to `/messages`. |
| `/contribute` | Learner lesson contribution. |

`(dashboard)/layout.tsx` provides:

- Desktop sidebar and mobile bottom nav.
- Header account menu.
- Admin Console link for admins.
- Activity heartbeat every 30 seconds while visible.
- Profile refresh once per session.
- Focus mode to hide app shell during reading.
- `ChatDock`, `MessageToaster`, `NotificationBell`, `MessagesNavBadge`, `ProfileSidePanel`.

### Admin Console

Admin routes:

| Route | Purpose |
| --- | --- |
| `/admin` | Content library. |
| `/admin/technologies/[techId]` | Technology details and learning paths. |
| `/admin/frameworks/[fwId]` | Framework/path setup, data sources, lessons, syllabus generation. |
| `/admin/content/[contentId]` | Lesson review/edit/generate/publish/exercises/challenges/citations/run history. |
| `/admin/users` | User list and stats. |
| `/admin/users/[userId]` | User profile/progress/activity. |
| `/admin/analytics` | Admin analytics overview. |
| `/admin/contributions` | Review learner contributions. |
| `/admin/discussions` | Discussion reports/moderation. |
| `/admin/blog` and `/admin/blog/[slug]` | Blog/admin article pages. |
| `/admin/trash` | Restore or purge soft-deleted content. |

`admin/layout.tsx` enforces admin access by checking auth state and, if needed, refreshing `/users/me`. This is a UI guard only; backend endpoints also use admin dependencies.

### State Management

| Store | File | Responsibility |
| --- | --- | --- |
| Auth | `use-auth-store.ts` | Access token, refresh token, user profile, activity session id in `localStorage`. |
| UI | `use-ui-store.ts` | Sidebar collapsed state, focus mode, active lesson id. |
| Chat dock | `use-chat-dock-store.ts` | Floating chat dock state. |

### API Layer

`api-client.ts` defines a shared Axios instance:

- `API_BASE_URL` defaults to `http://localhost:8000/api/v1` on localhost, otherwise `/api/v1`.
- Adds Bearer access token from Zustand.
- On 401, attempts `/auth/refresh`, updates store, retries original request.
- Clears auth and redirects to `/login` if refresh fails.

Service modules map frontend workflows to backend endpoints:

| Service | Purpose |
| --- | --- |
| `admin-service.ts` | Admin content, curriculum, generation, data sources, challenges, issue reports, discussion moderation, trash. |
| `content-service.ts` | Learner browse/search/lesson/challenge/code endpoints. |
| `auth-service.ts` | Auth/profile/avatar/email/password flows. |
| `chat-service.ts` | Lucy sessions/messages/export/delete. |
| `progress-service.ts` | Completion, exercise attempts, review queue, achievements. |
| `roadmap-service.ts` | Roadmap fetch/generate/update. |
| `engagement-service.ts` | Notes, likes, bookmarks, saved lessons. |
| `discussion-service.ts` | Lesson comments and reports. |
| `messaging-service.ts` | Conversations, messages, read state. |
| `use-messaging-socket.ts` | WebSocket client behavior. |
| `push-service.ts` | VAPID public key and subscriptions. |
| `notification-service.ts` | Notification center. |
| `activity-service.ts` | Heartbeats and session end. |
| `stream.ts` | Fetch-based streaming helper. |

## 7. Database Design

The database is PostgreSQL with SQLAlchemy ORM models and Alembic migrations. UUID primary keys are common. Most models use timezone-aware timestamps. Several relationships use cascade delete.

### Main Tables

| Table | Model | Purpose | Key relationships |
| --- | --- | --- | --- |
| `users` | `User` | Accounts, profile, role, onboarding, roadmap data. | Referenced by progress, chat, follows, messaging, notifications, contributions. |
| `technologies` | `Technology` | Top-level curriculum category. | Has many frameworks. |
| `frameworks` | `Framework` | Learning path under a technology. | Has many content items and data sources. |
| `content_items` | `ContentItem` | Lesson drafts/published lessons. | Has sections, exercises, generation runs, citations. |
| `lesson_sections` | `LessonSection` | Generated lesson sections. | Belongs to content item. |
| `exercises` | `Exercise` | Generated/manual lesson exercises. | Belongs to content item; attempts reference it. |
| `data_sources` | `DataSource` | Uploaded framework corpus. | Has many content chunks. |
| `content_chunks` | `ContentChunk` | RAG chunk with optional vector. | Belongs to data source and framework. |
| `lesson_citations` | `LessonCitation` | Persisted retrieved chunks for a generation run. | Belongs to lesson; references run/chunk/source nullable. |
| `generation_runs` | `GenerationRun` | Durable generation attempt history. | Belongs to lesson/framework. |
| `lesson_progress` | `LessonProgress` | Per-user lesson completion and challenge pass state. | User + lesson. |
| `exercise_attempts` | `ExerciseAttempt` | Per-user exercise submissions. | User + exercise + optional lesson. |
| `review_schedules` | `ReviewSchedule` | Spaced repetition schedule. | User + lesson. |
| `lesson_challenges` | `LessonChallenge` | Persisted coding challenge summaries/details. | Belongs to lesson. |
| `challenge_attempts` | `ChallengeAttempt` | Code submissions and AI grading results. | User + challenge + lesson. |
| `chat_sessions` | `ChatSession` | Lucy sessions with optional curriculum scope. | User; has chat messages. |
| `chat_messages` | `ChatMessage` | Lucy conversation messages. | Session; optional exercise attempt. |
| `chat_audit_log` | `ChatAuditLog` | Lucy safety/style/grounding audit events. | User + session. |
| `lesson_notes` | `LessonNote` | User notes on lessons/sections. | User + content item + optional section. |
| `lesson_likes` | `LessonLike` | Lesson likes. | User + content item. |
| `lesson_bookmarks` | `LessonBookmark` | Saved lessons. | User + content item. |
| `discussion_comments` | `DiscussionComment` | Lesson discussions, threaded by parent. | User + content item + optional parent. |
| `discussion_reports` | `DiscussionReport` | Comment reports. | User + comment. |
| `content_issue_reports` | `ContentIssueReport` | Learner issue reports on lesson content. | User + content item + optional section. |
| `lesson_contributions` | `LessonContribution` | Learner-submitted content for admin review. | Submitter, optional reviewer/framework. |
| `user_follows` | `UserFollow` | Social follow graph. | Follower + followee. |
| `conversations` | `Conversation` | Direct/group message container. | Has participants and messages. |
| `conversation_participants` | `ConversationParticipant` | Conversation membership and read state. | Conversation + user. |
| `messages` | `Message` | Direct/group messages. | Conversation + sender. |
| `notifications` | `Notification` | Non-message notification center. | User + optional actor. |
| `push_subscriptions` | `PushSubscription` | Browser push endpoints. | User. |
| `user_achievements` | `UserAchievement` | Achievement unlocks. | User. |
| `user_sessions` | `UserSession` | Login/activity sessions. | User. |
| `lesson_time_spent` | `LessonTimeSpent` | Per-user per-lesson active seconds. | User + lesson. |

### Important Constraints and Indexes

- `technologies.slug` is unique and indexed.
- `frameworks` has unique `(technology_id, slug)`.
- `content_items` has unique `(framework_id, slug)`.
- Many foreign keys use `ondelete="CASCADE"` to delete child rows with parent content/users.
- Soft deletion exists on technologies, frameworks, and content items via `deleted_at`.
- Generation run status and workflow id are indexed.
- User email is unique and indexed.
- Many user/content/date fields are indexed for dashboard and list queries.
- `ContentChunk.embedding` is a pgvector column. The code orders by cosine distance but no explicit vector index was observed in the model file; migrations should be checked before large corpus scaling.

### ER Diagram

```mermaid
erDiagram
  users ||--o{ lesson_progress : tracks
  users ||--o{ exercise_attempts : submits
  users ||--o{ chat_sessions : owns
  users ||--o{ lesson_notes : writes
  users ||--o{ user_follows : follows
  users ||--o{ conversation_participants : joins
  technologies ||--o{ frameworks : contains
  frameworks ||--o{ content_items : contains
  frameworks ||--o{ data_sources : grounds
  data_sources ||--o{ content_chunks : chunks
  content_items ||--o{ lesson_sections : has
  content_items ||--o{ exercises : has
  content_items ||--o{ lesson_citations : cites
  content_items ||--o{ generation_runs : generated_by
  content_items ||--o{ lesson_challenges : has
  content_items ||--o{ discussion_comments : discusses
  exercises ||--o{ exercise_attempts : attempted
  lesson_challenges ||--o{ challenge_attempts : attempted
  chat_sessions ||--o{ chat_messages : contains
  chat_sessions ||--o{ chat_audit_log : audits
  conversations ||--o{ conversation_participants : has
  conversations ||--o{ messages : contains
  users ||--o{ notifications : receives
  users ||--o{ push_subscriptions : owns
```

## 8. AI System

### AI Entry Points

| Capability | Files | Current behavior |
| --- | --- | --- |
| Lesson generation | `generation_workflow.py`, `content_generation.py`, `llm_service.py` | Generates sections, scores/improves, extracts metadata, plans MCQs, creates glossary, persists run history. |
| Curriculum/path generation | `admin.py`, `llm_service.py`, `prompts/curriculum_*` | Drafts learning paths, gap review, granularity review, syllabus generation, metadata. |
| Syllabus restructure | `content_generation.py`, `llm_service.py` | Takes external feedback and proposes/apply lesson list changes. |
| Fill gaps | `generation_workflow.py` | Generates missing/empty parts only. |
| Lesson revision | `generation_workflow.py`, `content_generation.py` | Revises one section, one exercise, or all non-empty lesson sections. |
| Lucy AI Teacher | `lucy_service.py`, `mentor/prompts_langfuse.py` | Role/style-specific chat with grounding, error correction, safety logging, export/delete. |
| Coding challenges | `llm_service.py`, `challenge_service.py` | Generates challenge list/full challenge and grades code submissions. |
| Mock interview | `interview.py`, `interview_service.py`, `llm_service.py` | Builds questions from finished lessons, marks each answer, scores the result. |
| Roadmap | `roadmap.py`, `llm_service.py` | Generates goal-aware multi-week roadmap JSON. |
| Code explain | `content.py`, `llm_service.py` | Explains submitted code. |

### Prompt Architecture

Prompt files:

Each place that has prompts keeps two files next to its code:

- `prompts.py`: the prompts' text and settings as plain data, plus `<AREA>_PROMPT_FALLBACK` (Langfuse name -> prompt).
- `prompts_langfuse.py`: builds a `PromptSpec` for each prompt; code imports prompts from here.

The places are `domains/curriculum/` (code explainer, exercise angles), `domains/mentor/` (summarizer, Lucy's
grounding, safety, scope and language text, and the builders that join them with fenced context) and
`engine/basic/` (the basic engine's prompts and its prompt provider).

Shared code in `core/`:

- `core/prompt_registry.py`: the `PromptSpec` type, Langfuse prompt management with the code text as fallback,
  discovery of every `prompts_langfuse.py`, and prompt-to-trace linking.
- `core/prompt_safety.py`: untrusted-data fencing (logic); its preamble text is in `core/prompts.py`.

### Provider Abstraction

`LLMService` supports:

- Groq via OpenAI-compatible API.
- NVIDIA NIM via OpenAI-compatible API.
- Google Gemini via `google-genai`.
- Hugging Face Inference Providers router.

Important code-authoritative priority in `llm_service.py`:

```text
Groq -> NVIDIA -> Gemini -> Hugging Face
```

This chain is now stated identically in `.env.example`, `README.md`, `CLAUDE.md`, `ai-system.md`,
and ADR-0003 (all corrected 2026-07-18 — several previously omitted NVIDIA, and `.env.example`
had NVIDIA first). Code remains authoritative if they ever diverge again.

There is no longer a second, LangChain-specific provider chain. `core/lc_setup.py` — which bound
one provider at build time and bypassed this failover — was deleted along with the standalone
lesson tutor; LangChain/LangGraph now reach the LLM only through `integrations/ai/llm_runnable.py`, and
a CI test fails the build if any module imports a native provider class. See
[ADR-0009](../decisions/0009-langgraph-over-a-runnable-never-native-providers.md).

### Caching, Retry, Fallback

`llm_service.py` includes:

- Redis response cache keyed by messages, temperature, and max tokens.
- Cache TTL of 3600 seconds.
- Provider cooldown map for known-down providers.
- HTTP retry/backoff behavior.
- Special handling for non-retryable 400/401/402/403/404.
- Groq rate-limit handling with retry-delay parsing.
- Deterministic fallback behavior when no LLM is configured in some methods.

Critical nuance: when an LLM is configured but fails during generation, generation should fail rather than persist placeholder content. This is enforced through `LLMUnavailableError` and workflow failure states.

### Token Limits and Prompt Size

- `MAX_SOURCE_CHARS = 3000` caps source material sent to lesson generation.
- Lucy and tutor context caps are also 3000 chars.
- The cap exists because source is sent repeatedly to providers with quota/token limits.
- `MAX_INDEX_CHUNKS` limits dataset indexing.

### Review and Scoring

Generation uses:

- Four-section `SECTION_PLAN`.
- `SCORE_THRESHOLD = 7`.
- `MAX_IMPROVE_ROUNDS = 2`.
- For each generated section: generate, score, improve while below threshold.

Limitations:

- Section scoring is LLM-based and not independently validated.
- No human approval workflow is enforced before publishing beyond admin UI flow.
- No automated factuality/citation validation beyond RAG retrieval and citations.
- Exercises are validated for basic answerability, especially MCQ answer matching options.

### Exercise Generation

The model enum supports:

- `mcq`
- `fill_blank`
- `calculation`

Current planner behavior in `exercise_planner.py`: all new generation is MCQ-only. Legacy fill-blank/calculation rows may exist, and admin/enum/schema still support them, but new generation intentionally forces `ExerciseType.mcq`.

### AI Limitations

- Provider priority documentation mismatch can mislead operators.
- Different AI pathways have different safety, caching, and failover behavior.
- JSON parsing from LLM output is defensive but still brittle.
- No global AI cost accounting dashboard.
- No per-user/admin quota controls for expensive generation endpoints.
- No automated red-team suite for prompt injection in RAG datasets.
- RAG source data supports JSON uploads, but not robust document/PDF ingestion.
- Prompt versions are not stored with `GenerationRun`; reproducing a run later may be hard.

## 9. Content Generation Pipeline

### Full Generation Sequence

```mermaid
sequenceDiagram
  participant Admin
  participant Frontend
  participant API as FastAPI Admin API
  participant DB as Postgres
  participant DBOS
  participant RAG as DataSource Retrieval
  participant LLM

  Admin->>Frontend: Click Generate
  Frontend->>API: POST /admin/content/{id}/generate
  API->>DB: Create GenerationRun queued
  API->>DBOS: Enqueue generate_lesson_workflow
  API-->>Frontend: 202 / lesson generating
  DBOS->>DB: Mark run and lesson generating
  DBOS->>RAG: Retrieve chunks by title/topic
  RAG->>DB: Read ContentChunks
  DBOS->>DB: Replace LessonCitation rows
  loop For each section
    DBOS->>LLM: Generate section
    DBOS->>LLM: Score section
    alt score below threshold
      DBOS->>LLM: Improve section
      DBOS->>LLM: Re-score
    end
  end
  DBOS->>DB: Replace LessonSection rows
  DBOS->>LLM: Generate glossary
  DBOS->>LLM: Extract metadata
  DBOS->>LLM: Generate MCQ exercise slots
  DBOS->>DB: Replace Exercise rows
  DBOS->>DB: Mark generated, increment version, finish run
```

### Data Stored During Generation

| Step | Stored data |
| --- | --- |
| Enqueue | `generation_runs` row with `queued`, `kind`, `attempt`, `workflow_id`; lesson `generation_status=generating`. |
| Grounding | `lesson_citations` rows denormalizing snippets/source names and chunk refs. |
| Sections | `lesson_sections` rows with section type, content, score, rounds, order. |
| Glossary | JSON-encoded list on `content_items.glossary`. |
| Exercises | `exercises` rows, currently MCQ-only for new generation. |
| Finish | `content_items.generation_status=generated`, version increment, run `generated`. |
| Failure | Lesson and run marked `failed`, error truncated to 1000 chars, admin email attempted. |

### Publishing

Publishing is separate from generation. Admin calls `POST /admin/content/{content_id}/publish`, which changes lesson visibility to learners. Learner content endpoints filter by `ContentStatus.published` and `deleted_at is NULL`.

## 10. Current Features

| Feature | Status | Implementation | Notes |
| --- | --- | --- | --- |
| Registration/login | Completed | `/auth/register`, `/auth/token`, frontend auth pages | JWT access/refresh. |
| Password reset | Completed | `/auth/forgot-password`, `/auth/reset-password` | Email/log fallback depends on SMTP. |
| Email verification | Completed | `/users/me/email/verify/*` | Token bound to email. |
| Profile/avatar | Completed | `/users/me`, `/users/me/avatar`, `/uploads` | Local volume storage. |
| Admin role | Completed | `require_admin`, `admin/layout.tsx` | Backend is authoritative. |
| Technology management | Completed | Admin CRUD endpoints/UI | Soft delete supported. |
| Framework/path management | Completed | Admin CRUD/reorder/metadata | Learning level/path metadata exists. |
| Curriculum generation | Partially complete | `/generate-curriculum`, gap/granularity prompts | Needs quality review workflow. |
| Syllabus generation | Completed | `/frameworks/{fw_id}/syllabus` | Creates draft lessons. |
| RAG data-source upload | Partially complete | JSON upload/index/embed/retrieve | JSON only; raw bytes not persisted for resume. |
| Lesson generation | Completed / evolving | DBOS workflow | Durable and auditable, but AI quality is variable. |
| Fill gaps | Completed | DBOS workflow | Token-frugal missing-part generation. |
| AI lesson revise | Completed | DBOS plus section/exercise revise | Partial failure friendly for lesson revise. |
| Lesson publishing | Completed | `/publish` | Manual admin action. |
| Lesson browsing | Completed | `/content/technologies`, frameworks/items | Published only. |
| Lesson reader | Completed | `/learn/lessons/[lessonId]` | Sections, exercises, notes/discussions/tutor components. |
| Exercises | Partially complete | `exercises`, attempts | New generated exercises are MCQ-only. |
| Coding challenges | Completed / experimental | challenge generation, code runner, AI grader | External sandbox and LLM grader dependencies. |
| Code execution | Completed / external-dependent | Wandbox/Piston | Not local execution. |
| Lucy AI Teacher | Completed / evolving | chat sessions/messages/stream/export/delete | Has safety and audit logs. |
| Mock interview | Completed | `/interview/sessions` | LLM-dependent. |
| Roadmap | Completed | `/roadmap` | Stored as JSON string on user. |
| Progress tracking | Completed | summary, completed lessons, attempts | Includes streaks and accuracy. |
| Spaced repetition | Completed | review queue/review endpoint | Interval index model. |
| Achievements | Completed | catalog/service/user achievements | Backend tests exist. |
| Notes | Completed | engagement notes endpoints | Per lesson/section. |
| Likes/bookmarks | Completed | engagement state/saved | Saved lessons page. |
| Discussions | Completed | comments/reports/moderation | Admin moderation exists. |
| Content issue reports | Completed | report issue/admin status | Useful QA loop. |
| Contributions | Completed | submit/admin approve/reject | Converts approved content into lessons. |
| Social follow | Completed | follow/unfollow/feed/profile | Messaging gated by mutual follows. |
| Direct/group messaging | In progress / recently added | REST + WebSocket + Redis | Needs multi-worker/user QA. |
| Notifications | Completed | notification center/read/delete | Messages intentionally separate. |
| Push notifications | In progress | VAPID subscriptions, streak reminders | Requires real-device/prod validation. |
| PWA install/offline | In progress | manifest, service worker, offline queue | Needs browser QA. |
| Admin analytics | Partially complete | overview endpoint/page | Depth unknown without inspecting metrics details. |
| Trash/restore/purge | Completed | soft delete + retention purge | Retention runs on boot. |
| Content pool import/export | Completed | admin pool endpoints/scripts | Portable seed/import mechanism. |
| Blog admin | Partially complete | frontend routes/data | Public blog redirects to admin. |
| CI/CD | Partially complete | `.github/workflows/ci.yml`, `deploy.yml` exist | Workflow details should be audited before relying on it. |
| Backups | Partially complete | scripts + Terraform S3 bucket | Needs scheduled production verification. |

## 11. Current AI Capabilities

| Capability | Input | Output | Prompt/workflow | Limitations |
| --- | --- | --- | --- | --- |
| Generate learning paths | Technology and target profile | Draft paths/framework metadata | Curriculum designer prompts | Requires human review; doc/code priority mismatch. |
| Review curriculum gaps | Existing path drafts | Suggestions and revised paths | Gap reviewer prompt | Quality not independently scored. |
| Generate syllabus | Framework, subject, notes | Draft `ContentItem` lessons | `generate_syllabus` | Max 30 lessons; sync LLM call. |
| Arrange lessons | Existing lessons | Proposed order/rationale | LLM service | Admin must apply; output can be imperfect. |
| Restructure syllabus | Existing lessons + feedback | Preview plan then apply | `restructure_syllabus` | Deletions possible; skips mid-generation lessons. |
| Generate lesson sections | Title/topic/source/level | Four structured markdown sections | DBOS workflow and `SECTION_PLAN` | LLM factuality risk. |
| Score/improve sections | Generated content | Score 0-10 and revisions | `score_section`, `improve_section` | LLM self-review is not objective. |
| Generate glossary | Lesson content | Term/definition JSON | Best-effort workflow step | Non-fatal if absent. |
| Generate exercises | Lesson metadata/content | MCQ exercises | Exercise planner + LLM | New generation forced to MCQ-only. |
| Fill gaps | Existing partial lesson | Missing sections/exercises | DBOS fill-gaps workflow | Depends on current expected plan. |
| Revise section/exercise/lesson | Existing content + instruction | Updated content | LLM revise prompts | Admin instruction quality matters. |
| Generate coding challenges | Lesson/source | Challenge summaries/full problem | LLM challenge prompts | AI-generated challenge correctness must be reviewed. |
| Grade code | Challenge + code | Passed, scores, feedback | AI grader prompt | LLM grading is not deterministic; code runner separately runs code. |
| Lucy chat | User message, history, role, scope | Tutor response | Lucy prompts/style/grounding/safety | Custom safety is heuristic, not exhaustive. |
| Error correction | Exercise attempt id | Targeted help | Attempt ownership checked | Only works for owned attempts. |
| Mock interview | Finished lessons, answers | Questions and marks | Interview prompts | LLM-dependent quality. |
| Roadmap | User role/experience/goal/focus | JSON weeks/tasks | Roadmap prompt | Stored as JSON string. |

## 12. API Documentation

All versioned routes are under `/api/v1`.

### Auth and Users

| Method | Path | Purpose | Auth |
| --- | --- | --- | --- |
| POST | `/auth/register` | Register user. | Public |
| POST | `/auth/token` | Login and create tokens. | Public |
| POST | `/auth/forgot-password` | Request reset. | Public |
| POST | `/auth/reset-password` | Reset password with token. | Public |
| POST | `/auth/refresh` | Refresh token. | Public with refresh token |
| GET | `/users/me` | Current profile. | User |
| PATCH | `/users/me` | Update profile/onboarding. | User |
| POST | `/users/me/avatar` | Upload profile photo. | User |
| POST | `/users/me/email/verify/request` | Request verification email. | User |
| POST | `/users/me/email/verify/confirm` | Confirm email verification. | User |

### Admin Content and Generation

| Method | Path | Purpose | Auth |
| --- | --- | --- | --- |
| GET | `/admin/pool/export` | Export content pool. | Admin |
| POST | `/admin/pool/import` | Import uploaded pool. | Admin |
| GET | `/admin/pool/scan` | Scan mounted pool. | Admin |
| POST | `/admin/pool/import-dir` | Import mounted pool dir. | Admin |
| POST | `/admin/pool/optimize-all` | Optimize pool content. | Admin |
| POST/GET | `/admin/technologies` | Create/list technologies. | Admin |
| GET/PATCH/DELETE | `/admin/technologies/{tech_id}` | Read/update/delete technology. | Admin |
| POST | `/admin/technologies/{tech_id}/generate-curriculum` | Generate path drafts. | Admin |
| POST | `/admin/technologies/{tech_id}/generate-curriculum/gaps` | Review curriculum gaps. | Admin |
| POST/GET | `/admin/technologies/{tech_id}/frameworks` | Create/list frameworks. | Admin |
| GET/PATCH/DELETE | `/admin/frameworks/{fw_id}` | Read/update/delete framework. | Admin |
| POST | `/admin/frameworks/{fw_id}/generate-metadata` | Generate framework metadata. | Admin |
| PATCH | `/admin/technologies/{tech_id}/frameworks/reorder` | Reorder frameworks. | Admin |
| GET | `/admin/frameworks/{fw_id}/datasources` | List data sources. | Admin |
| POST | `/admin/frameworks/{fw_id}/datasource` | Upload/index data source. | Admin |
| DELETE | `/admin/datasources/{ds_id}` | Delete data source. | Admin |
| POST | `/admin/frameworks/{fw_id}/syllabus` | Generate draft lesson syllabus. | Admin |
| POST | `/admin/frameworks/{fw_id}/generate-all` | Queue all pending/failed lessons. | Admin |
| GET/POST | `/admin/frameworks/{fw_id}/content` | List/create content. | Admin |
| POST | `/admin/frameworks/{fw_id}/content/upload` | Upload lesson source. | Admin |
| PATCH | `/admin/frameworks/{fw_id}/content/reorder` | Reorder lessons. | Admin |
| POST | `/admin/frameworks/{fw_id}/content/arrange` | AI arrange lesson order. | Admin |
| POST | `/admin/frameworks/{fw_id}/restructure` | Preview restructure. | Admin |
| POST | `/admin/frameworks/{fw_id}/restructure/apply` | Apply restructure. | Admin |
| GET/PATCH/DELETE | `/admin/content/{content_id}` | Read/update/delete lesson. | Admin |
| GET | `/admin/content/{content_id}/full` | Full lesson with sections/exercises/citations. | Admin |
| POST | `/admin/content/{content_id}/optimize` | Legacy optimize content. | Admin |
| POST | `/admin/content/{content_id}/generate` | Queue full generation. | Admin |
| GET | `/admin/content/{content_id}/runs` | Generation run history. | Admin |
| POST | `/admin/content/{content_id}/publish` | Publish lesson. | Admin |
| POST | `/admin/content/{content_id}/fill-gaps` | Queue gap fill. | Admin |
| GET | `/admin/content/{content_id}/challenges` | List/generate challenge summaries. | Admin |
| GET | `/admin/content/{content_id}/challenges/{challenge_id}` | Get full challenge. | Admin |
| POST | `/admin/content/{content_id}/challenges/regenerate` | Regenerate challenges. | Admin |
| POST | `/admin/content/{content_id}/challenges/{challenge_id}/regenerate` | Regenerate one challenge. | Admin |
| PATCH | `/admin/content/sections/{section_id}` | Update section. | Admin |
| POST | `/admin/content/sections/{section_id}/revise` | AI revise section. | Admin |
| POST | `/admin/content/{content_id}/revise` | Queue lesson revision. | Admin |
| POST | `/admin/content/{content_id}/exercises` | Create exercise. | Admin |
| PATCH | `/admin/content/exercises/{exercise_id}` | Update exercise. | Admin |
| POST | `/admin/content/exercises/{exercise_id}/revise` | AI revise exercise. | Admin |
| DELETE | `/admin/content/exercises/{exercise_id}` | Delete exercise. | Admin |
| PATCH | `/admin/content/{content_id}/exercises/reorder` | Reorder exercises. | Admin |
| GET | `/admin/content/{content_id}/issue-reports` | List issue reports. | Admin |
| PATCH | `/admin/content/issue-reports/{report_id}` | Update report status. | Admin |
| GET | `/admin/discussions/reports` | Reported comments. | Admin |
| POST | `/admin/discussions/comments/{comment_id}/hide` | Hide comment. | Admin |
| POST | `/admin/discussions/comments/{comment_id}/unhide` | Unhide comment. | Admin |
| DELETE | `/admin/discussions/comments/{comment_id}` | Delete comment. | Admin |
| GET | `/admin/trash` | List trash. | Admin |
| POST | `/admin/trash/{kind}/{item_id}/restore` | Restore trash item. | Admin |
| DELETE | `/admin/trash/{kind}/{item_id}` | Purge trash item. | Admin |

### Learner Content

| Method | Path | Purpose | Auth |
| --- | --- | --- | --- |
| GET | `/content/search` | Search published lessons. | Optional/user |
| GET | `/content/technologies` | List active technologies. | Public/optional |
| GET | `/content/technologies/{tech_slug}/frameworks` | List frameworks. | Public/optional |
| GET | `/content/frameworks/{fw_id}` | Framework details. | Public/optional |
| GET | `/content/frameworks/{fw_id}/items` | Published lesson list. | Public/optional |
| GET | `/content/items/{content_id}` | Learner lesson detail. | Public/optional |
| GET | `/content/items/{content_id}/challenges` | Challenge list with solve stats. | User |
| GET | `/content/items/{content_id}/challenges/{challenge_id}` | Full challenge. | User |
| POST | `/content/items/{content_id}/challenges/{challenge_id}/grade` | Grade challenge code. | User |
| GET | `/content/items/{content_id}/challenges/{challenge_id}/attempts` | Challenge attempts. | User |
| POST | `/content/run-code` | Run Python code in external sandbox. | User |
| POST | `/content/explain-code` | Explain code. | User |

### Learning, Chat, Social, Messaging

| Module | Endpoints |
| --- | --- |
| Progress | `/progress/summary`, `/progress/lessons/completed`, `/progress/lessons/{lesson_id}`, `/progress/lessons/{lesson_id}/complete`, `/progress/lessons/{lesson_id}/challenge-passed`, `/progress/exercises/{exercise_id}/attempt`, `/progress/achievements`, `/progress/review-queue`, `/progress/lessons/{lesson_id}/review` |
| Chat/Lucy | `/chat/sessions`, `/chat/sessions/{session_id}`, `/chat/sessions/{session_id}/message`, `/chat/sessions/{session_id}/message/stream`, `/chat/me/export`, `/chat/me/data` |
| Roadmap | `/roadmap`, `/roadmap/generate`, `/roadmap/task/{task_id}` |
| Interview | `/interview/options`, `/interview/sessions` |
| Engagement | `/engagement/lessons/{lesson_id}/notes`, `/engagement/notes`, `/engagement/notes/{note_id}`, `/engagement/lessons/{lesson_id}/state`, `/engagement/lessons/{lesson_id}/like`, `/engagement/lessons/{lesson_id}/bookmark`, `/engagement/lessons/saved`, `/engagement/lessons/{lesson_id}/report-issue`, `/engagement/lessons/{lesson_id}/comments`, `/engagement/comments/{comment_id}/report` |
| Contributions | `/contributions`, `/contributions/my`, `/contributions/admin`, `/contributions/admin/{id}`, approve/reject endpoints |
| Social | `/social/search`, `/social/me/counts`, `/social/feed`, `/social/{user_id}`, counts/follow/unfollow/followers/following/progress/achievements |
| Notifications | `/notifications`, `/notifications/{id}/read`, `/notifications/read-all`, delete single/all |
| Messaging | `/messaging/unread-count`, `/messaging/conversations`, `/messaging/conversations/direct`, `/messaging/conversations/group`, members, messages, read, `/messaging/ws` |
| Push | `/push/vapid-public-key`, `/push/subscribe` GET/POST/DELETE |
| Activity | `/activity/heartbeat`, `/activity/session/end` |
| Admin users/analytics | `/admin/users*`, `/admin/analytics/overview` |

## 13. Current Admin Workflow

Typical admin flow from empty system to published lessons:

1. Log in as seeded/admin user.
2. Open `/admin`.
3. Create a Technology.
4. Open `/admin/technologies/[techId]`.
5. Create Frameworks manually or generate curriculum path drafts.
6. Optionally run curriculum gap review and apply suggested learning paths.
7. Open `/admin/frameworks/[fwId]`.
8. Optionally upload a JSON data source for RAG grounding.
9. Generate a syllabus for the framework or create/upload lesson drafts manually.
10. Optionally arrange or restructure lesson order.
11. Open `/admin/content/[contentId]`.
12. Click Generate.
13. Watch `generation_status` and run history.
14. Review sections, citations, glossary, exercises, and challenge list.
15. Use edit/revise/fill-gaps/regenerate challenge tools as needed.
16. Review learner issue reports if any.
17. Publish the lesson.
18. Use `/admin/discussions`, `/admin/contributions`, `/admin/users`, `/admin/analytics`, and `/admin/trash` for ongoing operations.

## 14. Current Learner Workflow

Typical learner flow:

1. Register or log in.
2. Complete onboarding/profile preferences.
3. Land on `/dashboard`.
4. Browse `/learn`, search `/search`, or follow `/roadmap`.
5. Open a technology, framework, and lesson.
6. Read generated sections and citations.
7. Use notes/bookmarks/likes/discussion.
8. Answer exercises and record attempts.
9. Ask Lucy through `/chat` or the dock, optionally scoped to curriculum/lesson.
10. Use lesson tutor for lesson-specific questions.
11. Practice coding challenges through `/practice/[lessonId]`.
12. Run code in the external sandbox and submit for AI grading.
13. Review progress, achievements, streaks, and spaced-repetition queue.
14. Follow/message other learners when mutual follow constraints are satisfied.
15. Enable PWA installation/push notifications if supported.

## 15. Security Review

Implemented protections:

- Passwords are hashed with bcrypt.
- JWTs include token type and expiry.
- Production refuses default/weak `SECRET_KEY`.
- Admin-only backend routes use `require_admin`.
- User ownership is checked for sensitive Lucy error-correction context.
- Messaging direct/group start is gated by mutual follow.
- Uploaded avatars are size-limited by config.
- Code execution is remote via Wandbox/Piston, not local host execution.
- Nginx config adds basic security headers and API rate limiting.
- Containers run as non-root users.

Risks and missing protections:

| Risk | Severity | Notes / recommendation |
| --- | --- | --- |
| JWTs in `localStorage` | High | XSS can steal tokens. Consider HttpOnly secure cookies with CSRF strategy for production. |
| No targeted auth rate limiting in app | High | Add per-IP/per-account login/reset throttles. Nginx generic limit is not enough. |
| Secret material in worktree | High | `backend/private_key.pem` and `backend/public_key.pem` are present as untracked files. Ensure private keys never enter git and rotate if exposed. |
| Hybrid schema creation | High | Startup `create_all` can hide migration drift. Use Alembic-only in production. |
| CORS defaults include localhost | Medium | Production env must set exact origins. |
| CSP allows `'unsafe-inline'` and `'unsafe-eval'` | Medium | Current Nginx CSP is permissive. Tighten after auditing Next.js/runtime needs. |
| No clear account lockout/session revocation | Medium | Refresh tokens are stateless; cannot revoke individual sessions without extra store. |
| LLM prompt injection via uploaded datasets | Medium | Add dataset sanitation, citation review, and prompt-injection evals. |
| AI grading trust | Medium | Treat AI grading as advisory; add deterministic tests for generated coding challenges. |
| Upload validation | Medium | Data-source JSON validation exists, but broader file type/security validation should be explicit. |
| Observability/audit gaps | Medium | Admin actions and content publishing need structured audit trail beyond generation runs. |

## 16. Performance Review

Strengths:

- Postgres connection pool uses `pool_size=10`, `max_overflow=5`, `pool_pre_ping=True`.
- Redis caches identical LLM responses.
- Generation concurrency is configurable and defaults to 1 to respect provider limits.
- RAG source text is capped to reduce token pressure.
- Docker logs rotate with `json-file` max-size/max-file.
- Next.js builds standalone output.

Bottlenecks:

- LLM generation is slow and provider-quota-bound.
- Lesson generation can make many sequential LLM calls per lesson.
- Vector search may need explicit ivfflat/hnsw indexes before large corpora.
- Startup `create_all`, retention purge, content pool import, and DBOS launch all happen in lifespan.
- Data-source indexing embeds synchronously in service code and raw bytes are not durable across restart.
- Redis cache TTL is short and not semantic; minor prompt changes miss cache.
- Frontend has many client-side pages; bundle size should be monitored.

Scaling recommendations:

- Move long data-source indexing to DBOS/Celery/queue with durable input storage.
- Add vector indexes and benchmark retrieval.
- Add per-provider queues/rate limiters and generation budget controls.
- Add structured JSON logs, request IDs, metrics, traces, alerting.
- Split DBOS worker capacity from API web workers if generation load grows.
- Add CDN/static asset caching for frontend.

## 17. Deployment Architecture

### Docker Compose

`docker-compose.yml` defines:

- `db`: `pgvector/pgvector:pg16`, volume `praxis924_pgdata`, localhost-bound port 5432.
- `redis`: `redis:7-alpine`, volume `praxis924_redisdata`, localhost-bound port 6379.
- `backend`: built from `backend/Dockerfile`, localhost-bound port 8000, depends on healthy db/redis, mounts content pool read-only and uploads volume.
- `frontend`: built from `frontend/Dockerfile`, localhost-bound port 3000, depends on backend health.

### Production Images

Backend:

- Multi-stage build using `uv`.
- Alpine Python 3.14 runtime.
- Non-root `appuser`.
- Healthcheck on `/health`.

Frontend:

- Node 20 Alpine.
- Builds Next standalone.
- Non-root `nextjs`.
- Healthcheck on `/`.
- `NEXT_PUBLIC_API_URL` is a build arg.

### Nginx

`docs/ops/nginx/praxis924.conf`:

- Proxies `/` to Next.js.
- Proxies `/api/` to FastAPI with no trailing slash in `proxy_pass`.
- Special WebSocket location for `/api/v1/messaging/ws`.
- Disables proxy buffering for API/SSE.
- Sets `client_max_body_size 100m`.
- Adds basic rate limiting and security headers.
- Expects Certbot to add TLS.

### Terraform

`infra/terraform/main.tf` is a skeleton for:

- AWS default VPC/subnet.
- Ubuntu EC2.
- Security group allowing SSH from admin CIDR and HTTP/HTTPS globally.
- IAM role for S3 backups.
- Encrypted root EBS.
- Separate protected data EBS volume.
- Elastic IP.
- Encrypted/versioned/private S3 backup bucket with lifecycle retention.

The file explicitly says the running production box was provisioned manually and this skeleton needs review before applying. It has **never been applied** — no state, manages nothing. As of 2026-07-16 `terraform validate` passes but `plan` has never run (no AWS credentials). Importing the live box is **rejected**, not merely deferred — see [ADR 0008](../decisions/0008-terraform-unapplied-skeleton-for-account-migration.md). Note the data EBS above describes the *module*; production has no data volume (Postgres sits on the root disk).

### Backups

Scripts exist for:

- Local DB backup/restore.
- S3 DB backup/restore.
- Volume identity checks.
- Migration drift checks.

Backups should be scheduled and restore-tested before production launch.

## 18. Technical Debt

### High

| Issue | Impact | Recommended solution |
| --- | --- | --- |
| `Base.metadata.create_all` in production startup | Can mask missing migrations and create schema drift. | Make Alembic the only production schema path; keep create_all only for tests/dev behind flag. |
| LLM provider priority mismatch between docs/env and code | Operators may configure wrong provider expectations. | Update comments/docs or code; add a startup log/test asserting priority. |
| Secrets/key files in backend worktree | Accidental commit or exposure risk. | Remove/rotate, add patterns to `.gitignore`, document key generation/storage. |
| Token storage in `localStorage` | XSS compromises account tokens. | Move to HttpOnly cookies or harden CSP and token lifetimes. |
| No app-level throttling for auth/generation | Abuse/cost risk. | Add Redis-backed rate limits per IP/user/endpoint. |
| AI generation lacks prompt/version provenance | Hard to reproduce/debug output. | Store prompt version/model/provider/token metadata in `GenerationRun`. |

### Medium

| Issue | Impact | Recommended solution |
| --- | --- | --- |
| Multiple AI stacks (`llm_service` and LangChain tutor) | Inconsistent failover, safety, logging. | Centralize provider abstraction or explicitly document separate contracts. |
| JSON stored in text columns | Validation/query limitations. | Migrate options/glossary/roadmap/scores to JSONB where useful. |
| Data-source indexing is not durable | Restart loses uploaded bytes and marks failed. | Persist uploads and make indexing durable. |
| PWA/offline/push needs real-device QA | User-facing reliability risk. | Add manual QA checklist and automated browser tests. |
| Frontend tests not evident | Regression risk in complex UI. | Add Playwright smoke tests and component tests for critical flows. |
| CSP too permissive | XSS blast radius. | Tighten CSP after testing Next/Monaco/Mermaid requirements. |
| Admin/publishing audit trail incomplete | Compliance/debugging gap. | Add admin action audit table. |
| Vector search indexing unknown | Retrieval may degrade at scale. | Add pgvector index migration and query benchmarks. |

### Low

| Issue | Impact | Recommended solution |
| --- | --- | --- |
| Blog route redirects to admin blog | Public content strategy unclear. | Decide whether blog is admin-only or public. |
| Exercise enum supports legacy types not generated | Confusing UI/API semantics. | Label legacy support or remove from creation UI. |
| Some generated docs contain encoding artifacts | Lower documentation polish. | Normalize file encoding and replace mojibake. |
| Retention jobs run on boot only | Cleanup cadence depends on deploy/restart. | Move retention to scheduled workflow. |

## 19. Missing Features Before Phase 1 Is Truly Production Ready

| Priority | Missing feature | Why it matters | Complexity | Suggested order |
| --- | --- | --- | --- | --- |
| P0 | Secrets cleanup and rotation plan | Prevent accidental credential exposure. | Low/Medium | 1 |
| P0 | Alembic-only production migration path | Prevent schema drift/data loss surprises. | Medium | 2 |
| P0 | Auth/session hardening | Protect real users. | Medium/High | 3 |
| P0 | App-level rate limits for auth and generation | Abuse/cost control. | Medium | 4 |
| P0 | Production monitoring/alerting | Know when generation, DB, Redis, or frontend fails. | Medium | 5 |
| P0 | Backup schedule and restore drill | Database is the crown jewel. | Medium | 6 |
| P0 | CI gates verified | Prevent broken deploys. | Medium | 7 |
| P1 | Frontend smoke/e2e tests | Critical flows are UI-heavy. | Medium | 8 |
| P1 | AI generation observability | Debug provider cost, failures, quality. | Medium | 9 |
| P1 | Content QA workflow | Prevent low-quality AI content from being published. | Medium/High | 10 |
| P1 | Prompt/model/version tracking | Reproducibility and audit. | Medium | 11 |
| P1 | Admin audit trail | Accountability for destructive/publishing actions. | Medium | 12 |
| P1 | Error UX polish | SaaS reliability perception. | Medium | 13 |
| P1 | PWA/push device QA | Avoid broken install/offline/push experience. | Low/Medium | 14 |
| P1 | Search improvements | Learners need fast discovery. | Medium | 15 |
| P1 | Content version history | Editors need rollback/diff. | Medium/High | 16 |
| P1 | Notification preferences | Push/email control is expected. | Medium | 17 |
| P1 | Privacy/data export beyond Lucy | Users need broader account data rights. | Medium | 18 |
| P2 | Multi-tenant/org model | SaaS scaling and customer isolation. | High | Later |
| P2 | Billing/subscription | SaaS monetization. | High | Later |
| P2 | Advanced analytics | Product insight and admin value. | Medium/High | Later |
| P2 | Content taxonomy/tagging | Better browse/search/recommendations. | Medium | Later |
| P2 | Deterministic challenge test cases | AI grading alone is not enough. | Medium/High | Later |

## 20. Future Roadmap

### Phase 1 Remaining

- Stabilize production operations: migrations, secrets, backups, monitoring, rate limits.
- Add frontend smoke tests for login, admin generate/publish, learner lesson/exercise, Lucy, messaging.
- Normalize AI provider docs and startup logs.
- Add prompt/model metadata to generation runs.
- Add content QA review status before publish.
- Harden PWA/push/offline with real device tests.
- Add admin audit trail.
- Add restore-tested backup automation.

### Phase 2

- Rich content versioning with diffs/rollback.
- More deterministic challenge evaluation with generated tests.
- Better search and taxonomy.
- Learner recommendation engine based on progress/weak areas.
- Notification preferences and email digests.
- More robust ingestion: Markdown, PDFs, docs, URLs, GitHub repos.
- AI content review pipeline for factuality, difficulty, prerequisites, and citation coverage.

### Phase 3

- Multi-tenant organizations/classes/cohorts.
- Billing/subscription/entitlements.
- Instructor dashboards and cohort analytics.
- Team assignments and assessments.
- More scalable worker architecture separated from API pods.
- Full observability stack and SLOs.

### Long-Term Vision

Praxis924 can become a full AI-native technical learning operating system: admins curate and govern curriculum, AI accelerates content creation and tutoring, learners get adaptive practice and feedback, and the platform continuously improves content quality based on attempts, discussions, reports, and outcomes.

## 21. Recommendations

As lead architect, I would not build billing, multi-tenancy, or large new social features next. The product already has a wide surface area. The biggest value now is making the existing core trustworthy.

Build next:

1. Production hardening sprint: secrets, migrations, backup restore drill, rate limiting, observability.
2. AI reliability sprint: provider priority cleanup, generation run metadata, prompt versions, cost/error logging, content QA states.
3. Test confidence sprint: backend full suite in CI plus Playwright smoke tests for critical learner/admin flows.
4. Content workflow sprint: review states, version history, publish checklist, rollback.

Refactor next:

- Move production schema creation away from `create_all`.
- Unify or clearly separate `llm_service` and LangChain tutor provider behavior.
- Migrate JSON-in-text fields where querying/validation matters.
- Make data-source indexing durable by persisting uploaded raw source or moving indexing fully into DBOS.

Do not build yet:

- Billing.
- Multi-tenant organizations.
- Complex recommendation systems.
- More messaging/social breadth.
- More exercise types until MCQ/challenge quality and deterministic grading are strong.

Biggest risk:

- AI-generated content quality and operational reliability. A generation failure is recoverable, but bad generated content that looks plausible can damage user trust.

Biggest value:

- A polished admin-to-publish loop with visible quality signals, easy revision, citations, run history, and safe publishing. That is the engine that makes the learner product scalable.

