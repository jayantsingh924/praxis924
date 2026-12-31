# Software Requirement Specification (SRS) - Praxis924

## 1. Introduction

### 1.1 Purpose
This document details the functional and non-functional requirements for Praxis924. It is the
implementation baseline for engineering, QA, and design.

### 1.2 System Overview
Praxis924 is a web-based, AI-driven learning platform: a **Next.js 15 / React 19 / TypeScript /
Tailwind / Zustand** frontend, a **FastAPI** backend, **PostgreSQL with `pgvector`**, **Redis**,
and **DBOS** for durable lesson-generation workflows. Generation uses an LLM provider chosen at
startup by priority (**Groq → NVIDIA → Gemini → Hugging Face**); embeddings always use Hugging Face.

---

## 2. Functional Requirements

### 2.1 Identity & Authentication (F-01)
*   **F-01-1**: Users register with email, password, and full name.
*   **F-01-2**: Login (`POST /auth/token`) returns an **access token and a refresh token in the JSON response body**, plus `token_type: "bearer"` and `expires_in`. API requests are authenticated with a **bearer access token** (`Authorization: Bearer …`). There is no token rotation and no HttpOnly-cookie session model.
*   **F-01-3**: Role-Based Access Control with roles `User` and `Admin`. Admin-only endpoints are guarded by `require_admin`. An admin is auto-seeded on startup from `ADMIN_EMAIL` / `ADMIN_PASSWORD` when both are set.
*   **F-01-4**: Onboarding captures roadmap-shaping profile fields: target role, experience level, learning track, goal, focus areas, and target timeline (weeks).

### 2.2 Admin Authoring (F-02)
*   **F-02-1**: Admins CRUD and reorder the **Technology → Framework → ContentItem (lesson)** hierarchy.
*   **F-02-2**: `POST /admin/frameworks/{id}/syllabus` generates an ordered basics→advanced outline and creates lesson **drafts**.
*   **F-02-3**: Lessons may also be created by pasting/uploading JSON (stored as YAML), imported from the content pool, or promoted from an approved contribution.
*   **F-02-4**: `POST /admin/frameworks/{id}/content/arrange` proposes an AI ordering of existing lessons; the admin applies it via the reorder endpoint.

### 2.3 RAG Grounding (F-03)
*   **F-03-1**: An admin uploads a JSON dataset to a framework (`POST /admin/frameworks/{id}/datasource`).
*   **F-03-2**: The dataset is chunked (alpaca-aware), embedded via Hugging Face (`EMBED_MODEL`, dimension `EMBED_DIM = 384`), and stored in `pgvector` as `ContentChunk` rows; indexing runs in the background. Chunks per dataset are capped (`MAX_INDEX_CHUNKS`).
*   **F-03-3**: During generation, retrieval returns the top-K relevant chunks (vector cosine search, with keyword `ILIKE` then first-N fallback) to ground the lesson; citations are persisted.

### 2.4 Lesson Generation (F-04)
*   **F-04-1**: `POST /admin/content/{id}/generate` enqueues a **DBOS durable workflow**; `POST /admin/frameworks/{id}/generate-all` enqueues every not-yet-generated lesson.
*   **F-04-2**: The workflow builds a grounded source, generates **four sections** (`main_explanation`, `practical_explanation`, `key_principles`, `summary`), each passed through an **AI review/improve loop** (score below threshold → improve, capped at a max number of rounds), then generates exercises, persists them with citations, and sets `generation_status = generated`.
*   **F-04-3**: The workflow is checkpointed to Postgres and resumes from its last completed step after a restart. A `GenerationRun` row tracks each attempt. `GENERATION_CONCURRENCY` serializes runs to respect LLM rate limits.
*   **F-04-4**: When the provider is unavailable/quota-exhausted, generation raises `LLMUnavailableError` and leaves the lesson re-runnable (no partial/placeholder content persisted).
*   **F-04-5**: `POST /admin/content/{id}/fill-gaps` regenerates only missing/empty sections and missing exercise kinds (zero LLM calls when complete) and filters out fallback placeholders.

### 2.5 Publish, Browse & Search (F-05)
*   **F-05-1**: `POST /admin/content/{id}/publish` moves a generated lesson `draft → published`.
*   **F-05-2**: Learner-facing endpoints list published Technologies → Frameworks → lessons and return a lesson with its sections, exercises, and sources. Guests may read published curriculum.
*   **F-05-3**: `GET /content/search?q=` performs full-text + semantic search across published lessons.

### 2.6 Practice, Challenge & Tutor (F-06)
*   **F-06-1**: Exercises are of type `mcq`, `fill_blank`, or `calculation`. Attempts are recorded (`POST /progress/exercises/{id}/attempt`).
*   **F-06-2**: `GET /content/items/{id}/challenge` returns an AI-derived coding challenge; `POST /content/items/{id}/grade` returns an **AI grade** for the submission. **No user code is executed on the server.**
*   **F-06-3**: The AI tutor answers grounded in the lesson's own sections. Streaming via SSE (`/tutor/stream`) and a non-streaming variant (`/tutor`) are provided. The grounded context is capped (~3000 chars) to protect tokens-per-minute limits.

### 2.7 AI Teacher Chat (F-07)
*   **F-07-1**: Authenticated users create persisted chat sessions scoped by role.
*   **F-07-2**: Messages may be sent non-streaming (`/sessions/{id}/message`) or streamed token-by-token over SSE (`/sessions/{id}/message/stream`); the assembled reply is persisted.

### 2.8 Mock Interview (F-08)
*   **F-08-1**: An interview asks only about lessons the learner has finished. With none finished, it cannot start and the page says why.
*   **F-08-2**: It runs from easy to hard: yes/no and multiple choice, fill in the blank, explain in your own words (with at most one follow-up), then a coding task where the technology has one.
*   **F-08-3**: Answers and scores stay hidden until the end. The result has a **score (0–100)**, a score per round, the lessons to revise and every right answer.
*   **F-08-4**: Every answer is saved, so an unfinished interview can be continued. Past results are kept.

### 2.9 Roadmap (F-09)
*   **F-09-1**: `GET /roadmap` returns a week-by-week roadmap, generating it on first access.
*   **F-09-2**: When the learner's track has published lessons, the roadmap is built from the real curriculum and lesson tasks reflect actual `LessonProgress`; otherwise an LLM produces a topical roadmap (with a hardcoded fallback). Weeks unlock sequentially; goal-aware checkpoints may be appended.

### 2.10 Progress & Spaced Repetition (F-10)
*   **F-10-1**: `GET /progress/summary` returns lessons completed/total, completion %, exercises attempted/correct, accuracy %, active days, and streak days.
*   **F-10-2**: Lesson completion and challenge-passed flags are recorded per learner.
*   **F-10-3**: `GET /progress/review-queue` lists lessons due for review (spaced repetition). `POST /progress/lessons/{id}/review` with `remembered=true` advances the interval; `false` resets it.

### 2.11 Contributions (F-11)
*   **F-11-1**: Any authenticated user submits a lesson (Markdown) for review; they can list their own submissions.
*   **F-11-2**: Admins list/get/approve/reject. Approval creates a draft `ContentItem` in a chosen framework; rejection records optional feedback.

### 2.12 Content Pool (F-12)
*   **F-12-1**: Admins export published lessons as a zip (Markdown + quiz YAML) and import a pool back; import is idempotent (existing slugs are skipped).
*   **F-12-2**: An on-disk pool folder can be scanned and imported; an opt-in `SEED_POOL_DIR` imports on startup. CLI scripts mirror the export/import/validate operations.

---

## 3. Non-Functional Requirements

### 3.1 Performance & Latency
*   **N-01-1**: Non-LLM API responses should complete quickly under normal load; LLM-bound operations (generation, grading, interview scoring) are inherently slower and run asynchronously where possible.
*   **N-01-2**: Streaming endpoints (tutor, AI Teacher chat, code explanation) emit tokens incrementally over SSE so the UI renders progressively.

### 3.2 Scalability & Throughput
*   **N-02-1**: FastAPI app instances are horizontally scalable.
*   **N-02-2**: The grounded source re-sent in prompts is capped (`MAX_SOURCE_CHARS`) and generation concurrency is limited (`GENERATION_CONCURRENCY`) to stay within free-tier LLM rate limits.
*   **N-02-3**: Dataset chunking is capped (`MAX_INDEX_CHUNKS`) per dataset.

### 3.3 Security
*   **N-03-1**: Passwords are hashed before storage; authentication uses bearer JWT access tokens (default 15-minute expiry) with a separate refresh token (default 7 days).
*   **N-03-2**: The backend refuses to boot in production with an insecure/short `SECRET_KEY`. CORS origins are explicitly configured.
*   **N-03-3**: Secrets live only in `.env` and are never committed.

### 3.4 Reliability & Durability
*   **N-04-1**: Lesson generation is durable: DBOS checkpoints each step to Postgres and resumes after a crash/restart; a provider outage leaves the lesson re-runnable without persisting junk.
*   **N-04-2**: New tables are auto-created on startup (`create_all`); existing-table alterations use Alembic migrations.

---

## 4. System Interface

```
[ Next.js Client ] <--- HTTPS / SSE ---> [ FastAPI ]
                                              |
        +----------------+--------------------+------------------+----------------+
        |                |                    |                  |                |
[ PostgreSQL +      [ Redis ]      [ DBOS system DB ]   [ LLM provider:    [ Hugging Face
   pgvector ]                       (durable runs)        Groq/Gemini/HF ]   embeddings ]
```

### 4.1 Client Interface
*   **Protocol**: REST (JSON) for CRUD; **Server-Sent Events (SSE)** for streamed AI responses (tutor, AI Teacher chat, code explanation).
*   **API clients** inject the bearer JWT; the base URL is env-driven (`NEXT_PUBLIC_API_URL`). Streaming uses a fetch+SSE client rather than the REST client.
