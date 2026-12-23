# Architecture Design Document - Praxis924

> ⚠️ **Catalog hierarchy superseded (2026-07-21).** The content catalog is now
> Technology → **Domain** → Framework → Lesson → Exercise; `Framework.technology_id`
> was removed. Source of truth: [`content-v2.md`](content-v2.md) +
> [ADR 0011](../decisions/0011-content-v2-domain-hierarchy.md). Technology → Framework
> mentions below are V1 history.

This document presents the high-level design, component boundaries, sequence flows, and deployment configurations of the Praxis924 platform.

## Current Implementation Snapshot

The product evolved from a chat/roadmap MVP into a **lesson-based learning platform with a
shareable content pool**. The diagrams later in this document reflect this shipped design;
the list below summarizes what actually ships today.

Implemented today:

- Next.js 16 / React 19 frontend; FastAPI backend; PostgreSQL **+ pgvector**; Redis (Docker Compose).
- JWT auth; user profile APIs; role-based access (`require_admin`).
- **Content model** Technology → Domain → Framework → ContentItem (4 sections + exercises).
  A Domain owns its Frameworks; Technology is reached via `framework.domain.technology` (ADR 0011).
- **AI generation** via provider priority **OpenAI → OpenRouter → Groq → NVIDIA → Gemini → Hugging Face** (paid OpenAI/OpenRouter skipped in production unless `ALLOW_PAID_PROVIDERS=true`; embeddings via HF),
  run as **durable DBOS workflows** (syllabus → per-lesson sections w/ review loop → exercises).
- **RAG grounding** with pgvector (chunk → embed → cosine retrieval, keyword/first-N fallback) + citations.
- **Token-frugal "fill gaps"** regeneration; **Lucy, the AI mentor** (lesson-anchored Q&A + AI Teacher chat) with **SSE streaming**.
- **AI-graded coding challenge** and stateless **mock interview**; **learner progress** tracking.
- **Content pool**: export/import the corpus as a git-friendly JSON folder (`<tech>/<domain>/{manifest,learning-paths,lessons,sections,exercises}.json`; see [content-pool](../features/content-pool.md)).
- **Contributions**: in-app learner content submission with admin approve/reject review.
- **Alembic** migrations for schema alterations.
- `POST /auth/refresh` token exchange; skill graph tables (`skill_nodes`, `skill_edges`);
  append-only Lucy chat audit log (`chat_audit_log`).
- Host-level Nginx reverse proxy config: [`docs/ops/nginx/praxis924.conf`](../ops/nginx/praxis924.conf).

Planned but not implemented yet:

- S3-compatible file storage.
- Normalized roadmap/task tables; a general (non-chat) audit log.

---

## 1. High-Level Architecture

The platform uses a decoupled frontend-backend architecture. The frontend acts as a single-page app (SPA) for client-side state management, and the backend behaves as a stateless REST and streaming (SSE) gateway.

```mermaid
graph TB
    subgraph Client Layer
        WebClient[Next.js Web Client]
        ZustandStore[Zustand Client State]
    end

    subgraph API Gateway / Routing
        Nginx[Nginx Reverse Proxy / SSL - host-level, docs/ops/nginx]
        FastAPI[FastAPI Backend Gateway]
    end

    subgraph Application Core Services
        AuthService[Auth & Users]
        ContentService[Content/Lesson Service - browse, challenge, grade]
        GenerationWorkflow[Generation Workflow - DBOS durable: syllabus, sections w/ review loop, exercises]
        RagService[Datasource/RAG Service - chunk, embed, pgvector retrieval]
        TutorChat[Lucy AI Mentor Chat - lesson-anchored, SSE]
        RoadmapService[Roadmap Engine]
        InterviewService[Mock Interview - stateless]
        ProgressService[Progress & Spaced-Repetition Review]
        ContribService[Contributions]
        PoolService[Content Pool - export/import]
    end

    subgraph Infrastructure / Storage Layer
        Postgres[(PostgreSQL + pgvector)]
        Redis[(Redis Cache & Session Store)]
        DBOSSys[(DBOS System DB)]
        LLM[LLM Providers - OpenAI, OpenRouter, Groq, NVIDIA, Gemini, HF]
        Embed[HF Embeddings]
    end

    %% Interactions
    WebClient -->|HTTPS / SSE| Nginx
    Nginx --> FastAPI

    FastAPI --> AuthService
    FastAPI --> ContentService
    FastAPI --> GenerationWorkflow
    FastAPI --> RagService
    FastAPI --> TutorChat
    FastAPI --> RoadmapService
    FastAPI --> InterviewService
    FastAPI --> ProgressService
    FastAPI --> ContribService
    FastAPI --> PoolService

    AuthService --> Postgres
    AuthService --> Redis

    ContentService --> Postgres
    ContentService --> LLM

    GenerationWorkflow --> DBOSSys
    GenerationWorkflow --> Postgres
    GenerationWorkflow --> RagService
    GenerationWorkflow --> LLM

    RagService --> Postgres
    RagService --> Embed

    TutorChat --> Postgres
    TutorChat --> LLM

    RoadmapService --> Postgres
    RoadmapService --> LLM

    InterviewService --> LLM

    ProgressService --> Postgres

    ContribService --> Postgres

    PoolService --> Postgres
```

---

## 2. Component Layout & Clean Backend Architecture

The backend follows the principles of Clean Architecture and DDD (Domain-Driven Design). It isolates external frameworks and database concerns from internal domain logic.

```mermaid
graph LR
    subgraph External Frameworks & Infrastructure
        FastAPIRoutes[FastAPI Routes / Controller]
        SQLAlchemyRepo[SQLAlchemy Repositories]
        GeminiAPI[LLM Adapter - OpenAI, OpenRouter, Groq, NVIDIA, Gemini, HF]
    end

    subgraph Interface Adapters
        Controllers[API Schemas & Presenters]
        DBGateways[Repository Interfaces]
    end

    subgraph Application Service Layer
        UseCases[Use Cases / Application Services]
    end

    subgraph Enterprise Core Domain
        Entities[Domain Models & Entities]
    end

    FastAPIRoutes --> Controllers
    Controllers --> UseCases
    UseCases --> DBGateways
    UseCases --> Entities
    SQLAlchemyRepo -->|Implements| DBGateways
    GeminiAPI --> UseCases
```

### Implemented Package Boundaries

The backend is a modular monolith. Business capabilities live in `app/domains/`, with each
domain owning its API routers, models, repositories, schemas, and services. The current domains
are `identity`, `curriculum`, `learning`, `mentor`, `community`, and `administration`; DBOS
workflows live beside the curriculum or learning capability that owns them.

- `app/api/v1/__init__.py` composes domain-exported routers and preserves the public route
  prefixes, tags, and registration order.
- `app/models/__init__.py` imports every domain model for Alembic metadata discovery; `main.py`
  loads this registry before `create_all()`.
- `app/integrations/` holds reusable provider adapters (AI, embeddings, email, and payments).
  Domain-level orchestration and policy remain inside the domain.
- `app/core/` contains cross-cutting runtime concerns; `app/api/deps.py` contains shared FastAPI
  authentication and entitlement dependencies.
- Prompts live next to the code that uses them, two files per place:
  - `prompts.py` holds the prompt text as plain data, with no imports or code: one dict per prompt
    (version, temperature, max_tokens, system, user), the smaller text pieces callers join, and an
    `<AREA>_PROMPT_FALLBACK` dict mapping each Langfuse name to its prompt.
  - `prompts_langfuse.py` turns that map into `PromptSpec`s with `build_specs`. Code imports prompts from here.
  - Places: `app/domains/curriculum/` (code explainer, exercise angles), `app/domains/mentor/` (conversation
    summarizer, Lucy's grounding, safety, scope and language text), and `app/engine/basic/` (the basic engine's
    authoring, planner and tutor prompts). The private engine does the same in `praxis924_engine/authoring/`,
    `roadmap/`, `prompts/` (planners) and `tutor/` (text only).
  - `app/core/prompt_registry.py` is the shared part: the `PromptSpec` type, Langfuse fetch with cache and
    fallback, discovery of every `prompts_langfuse.py`, and prompt-to-trace linking. `app/core/prompt_safety.py`
    fences untrusted text (its preamble is in `app/core/prompts.py`).
  - `app/tests/test_prompt_registry.py` fails if prompt text is written outside a `prompts.py` or logic enters one.
  The code text is the source and the fallback. With `LANGFUSE_PROMPTS_ENABLED`, `prompt_registry`
  serves the Langfuse version with `LANGFUSE_PROMPT_LABEL` (names `app/<name>`, `core/<name>`), cached for
  `LANGFUSE_PROMPT_CACHE_SECONDS`; any Langfuse failure uses the code text. `app/scripts/generate_prompts_langfuse.py`
  pushes changed code prompts as new labelled versions. Each traced LLM generation records `prompt_name` and
  `prompt_version`, and links to the Langfuse prompt version it used; `prompt_registry.find_prompt` recognises the prompt
  from the messages, so call sites pass nothing extra.
- `backend/migrations/` contains the Alembic environment and versioned schema alterations.

This organization communicates code ownership without introducing separate services or changing
the single-application deployment model.

---

## 3. Sequence Flows

The two flows below are the primary AI paths that ship today: durable lesson generation and
Lucy's streaming lesson-anchored chat. Related flows in brief:

- **Fill gaps:** synchronous; generates only missing/empty sections + missing exercise kinds.
- **Mock interview:** stateless turns; the client replays the transcript; final turn returns a score.
- **Content pool:** export DB → JSON pool; import pool → DB (idempotent, publishes lessons).

### 3.1 Lesson Generation Flow (DBOS Durable Workflow)

This sequence shows how a lesson is generated as a resumable DBOS workflow: grounded retrieval
(RAG), section generation through a score/improve review loop, exercise generation, and
persistence of sections, exercises, and citations.

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Admin
    participant Frontend as Next.js App
    participant API as FastAPI Backend
    participant DBOS as DBOS Generation Workflow
    participant RAG as Datasource/RAG Service
    participant DB as PostgreSQL + pgvector
    participant AI as LLM Provider (llm_service chain)

    Admin->>Frontend: Click Generate (lesson)
    Frontend->>API: POST /api/v1/admin/content/{id}/generate
    API->>DBOS: Enqueue durable workflow (concurrency = 1)
    API-->>Frontend: 202 Accepted (generation_status = generating)

    DBOS->>RAG: Retrieve top-K chunks (if framework has dataset)
    RAG->>DB: Vector (cosine) search, keyword/first-N fallback
    DB-->>RAG: Relevant chunks
    RAG-->>DBOS: Grounded source (capped at MAX_SOURCE_CHARS)

    loop For each of 4 sections
        DBOS->>AI: Generate section from grounded source
        AI-->>DBOS: Section draft
        DBOS->>AI: Review (score)
        AI-->>DBOS: Score + suggestions
        alt score < 7 (max 2 rounds)
            DBOS->>AI: Improve section
            AI-->>DBOS: Improved section
        end
    end

    DBOS->>AI: Generate exercises (mcq / fill_blank / calculation)
    AI-->>DBOS: Exercises
    DBOS->>DB: Persist sections + exercises + citations
    DBOS->>DB: Set generation_status = generated
```

### 3.2 Lucy Lesson Chat Streaming Flow (SSE)

This sequence shows Lucy answering a lesson question (there is no separate tutor endpoint):
the prompt is grounded in the current lesson and tokens stream back over Server-Sent Events.

```mermaid
sequenceDiagram
    autonumber
    actor Learner as Learner
    participant Frontend as Next.js App
    participant API as FastAPI Backend
    participant DB as PostgreSQL
    participant AI as LLM Provider (llm_service chain)

    Learner->>Frontend: Ask Lucy a question about the lesson
    Frontend->>API: POST /api/v1/chat/sessions/{id}/message/stream (lesson_id context)
    API->>DB: Load lesson context for grounding
    DB-->>API: Lesson context
    API->>AI: stream_chat(grounded prompt + question)
    loop Token stream
        AI-->>API: Token chunk
        API-->>Frontend: SSE event (token)
        Frontend-->>Learner: Append token to answer
    end
    API-->>Frontend: SSE done event
```
