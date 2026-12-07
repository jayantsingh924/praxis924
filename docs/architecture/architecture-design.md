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
- **AI generation** via provider priority **Groq → NVIDIA → Gemini → Hugging Face** (embeddings via HF),
  run as **durable DBOS workflows** (syllabus → per-lesson sections w/ review loop → exercises).
- **RAG grounding** with pgvector (chunk → embed → cosine retrieval, keyword/first-N fallback) + citations.
- **Token-frugal "fill gaps"** regeneration; **lesson-anchored AI tutor** + **AI Teacher chat** with **SSE streaming**.
- **AI-graded coding challenge** and stateless **mock interview**; **learner progress** tracking.
- **Content pool**: export/import the corpus as a git-friendly Markdown + quiz-YAML folder.
- **Contributions**: in-app learner content submission with admin approve/reject review.
- **Alembic** migrations for schema alterations.

Planned but not implemented yet:

- Nginx reverse proxy and S3-compatible file storage.
- `POST /auth/refresh` exchange endpoint.
- Normalized roadmap/task tables; topic/skill tables; audit logs.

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
        Nginx[Nginx Reverse Proxy / SSL - optional/planned]
        FastAPI[FastAPI Backend Gateway]
    end

    subgraph Application Core Services
        AuthService[Auth & Users]
        ContentService[Content/Lesson Service - browse, tutor, challenge, grade]
        GenerationWorkflow[Generation Workflow - DBOS durable: syllabus, sections w/ review loop, exercises]
        RagService[Datasource/RAG Service - chunk, embed, pgvector retrieval]
        TutorChat[AI Tutor & Teacher Chat - SSE]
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
        LLM[LLM Providers - Groq, Gemini, HF]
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
        GeminiAPI[LLM Adapter - Groq, Gemini, HF]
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
- `app/prompts/` retains prompt templates whose ownership is shared or not yet domain-specific.
- `backend/migrations/` contains the Alembic environment and versioned schema alterations.

This organization communicates code ownership without introducing separate services or changing
the single-application deployment model.

---

## 3. Sequence Flows

The two flows below are the primary AI paths that ship today: durable lesson generation and
the streaming AI tutor. Related flows in brief:

- **Fill gaps:** synchronous; generates only missing/empty sections + missing exercise kinds.
- **Mock interview:** stateless turns; the client replays the transcript; final turn returns a score.
- **Content pool:** export DB → Markdown/YAML zip; import zip → DB (idempotent, publishes lessons).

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
    participant AI as LLM Provider (Groq/Gemini/HF)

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

### 3.2 AI Tutor Streaming Flow (SSE)

This sequence shows the lesson-anchored AI tutor: the prompt is grounded in the lesson's own
sections and tokens stream back to the client over Server-Sent Events.

```mermaid
sequenceDiagram
    autonumber
    actor Learner as Learner
    participant Frontend as Next.js App
    participant API as FastAPI Backend
    participant DB as PostgreSQL
    participant AI as LLM Provider (Groq/Gemini/HF)

    Learner->>Frontend: Ask the lesson tutor a question
    Frontend->>API: POST /api/v1/content/items/{id}/tutor/stream
    API->>DB: Load lesson sections for grounding
    DB-->>API: Lesson sections (capped at MAX_SOURCE_CHARS)
    API->>AI: stream_chat(grounded prompt + question)
    loop Token stream
        AI-->>API: Token chunk
        API-->>Frontend: SSE event (token)
        Frontend-->>Learner: Append token to answer
    end
    API-->>Frontend: SSE done event
```
