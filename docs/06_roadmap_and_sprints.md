# Development Roadmap & Sprint Plan - Praxis924

This document reframes the plan around what is **built and shipped** today versus **near-term
follow-ups**. The centerpiece of the product — admin authoring plus an AI generation pipeline,
grounded by RAG and made durable with DBOS — is complete, not future work.

---

## 1. What's Built (shipped)

### Foundation — Identity & Infrastructure ✅
*   FastAPI backend (thin routers → services → repositories), PostgreSQL + `pgvector`, Redis, Docker Compose.
*   Next.js 15 / React 19 / TypeScript app with Tailwind and a Zustand auth store. (No component-library dependency.)
*   Email/password auth: login returns access + refresh tokens in the JSON body; bearer-token API auth; RBAC (`User` / `Admin`); admin auto-seeded on startup.
*   Hybrid schema management: `create_all` for new tables, Alembic for altering existing ones.

### Admin Authoring & Curriculum ✅
*   Full **Technology → Framework → ContentItem (lesson)** CRUD + manual and AI-assisted lesson reordering.
*   **AI syllabus generation**: an ordered basics→advanced outline that creates lesson drafts.
*   Lessons also creatable via JSON paste/upload, content-pool import, or approved contributions.

### RAG Grounding ✅  *(done — this is a shipped core feature, not a future phase)*
*   Per-framework JSON dataset upload → background chunking (alpaca-aware) → Hugging Face embeddings → `pgvector` storage.
*   Retrieval (vector cosine search, keyword + first-N fallback) grounds generation; citations persisted.

### Durable Lesson Generation (the centerpiece) ✅
*   **DBOS durable workflow**: grounded source → 4 sections (each through an AI review/improve loop) → exercises → persist + citations → `generated`.
*   Checkpointed to Postgres and crash-resumable; `GenerationRun` history; concurrency limit for rate-limit safety.
*   **Fill gaps** (token-frugal regenerate of only what's missing) and content **optimize** (single + batch background).
*   `LLMUnavailableError` keeps lessons re-runnable on provider outage/quota.

### Learner Experience ✅
*   Publish (`draft → published`); learner library + split-pane lesson viewer (sections + Practice / Code / Sources tabs); guest read access.
*   Full-text + semantic search across published lessons.
*   Interactive exercises (`mcq`, `fill_blank`, `calculation`) with recorded attempts.
*   AI-graded coding challenge per lesson (graded by LLM; no server-side code execution).
*   Lesson-anchored AI tutor (SSE streaming) and role-scoped AI Teacher chat (persisted, SSE).
*   Stateless mock interview (3 questions → single score + feedback).
*   Roadmap (curriculum-linked when available, else LLM topical; sequential unlock; goal-aware checkpoints).
*   Progress summary (completion %, accuracy, streak, active days) and a spaced-repetition review queue.

### Sharing & Community ✅
*   **Content pool** export/import (Markdown + quiz YAML; idempotent; admin UI + CLI + opt-in startup seed).
*   **Contributions**: learners submit lessons; admins approve (→ draft lesson) / reject.

---

## 2. Near-Term Follow-Ups

These build on the shipped base; none are blockers for current use.

### Generation & Quality
*   Surface review-loop scores and per-section regeneration controls in the admin UI.
*   Richer citation rendering in the learner Sources tab.
*   Broader dataset formats beyond JSON/alpaca for grounding.

### Learner Engagement
*   Notifications/reminders for due spaced-repetition reviews.
*   Configurable mock-interview length and per-dimension scoring breakdown.
*   Deeper analytics on the progress dashboard (per-topic accuracy trends).

### Platform Hardening
*   Caching of expensive read paths (Redis) for the learner library and search.
*   Observability around DBOS runs and LLM provider failover.
*   Expanded automated test coverage (unit + live-stack integration).

---

## 3. Sprint Framing (forward work)

Sprints are scoped against the follow-ups above, not a from-scratch build.

### Sprint A — Authoring polish
*   Expose review scores + per-section regenerate; improve generation-run visibility.

### Sprint B — Learner engagement
*   Review-queue reminders; configurable interview length + dimension breakdown; progress analytics.

### Sprint C — Hardening
*   Read-path caching; DBOS/provider observability; integration-test expansion.

---

*Removed from the previous plan: ShadCN UI, Celery, S3/object-storage uploads, the resume
analyzer, the sandboxed/containerized code-execution runner, and the weakness-detection engine —
none of these exist in the product. RAG and `pgvector` are shipped, not "future expansion."*
