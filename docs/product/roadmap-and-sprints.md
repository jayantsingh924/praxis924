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

### Content Pool & Production Curriculum ✅  *(2026-07-23)*
*   **Python Fundamentals is LIVE in production** — 1 technology, 7 learning paths, 62 lessons, 248 sections, 619 exercises, all published.
*   **Canonical `content_pool`**: faithful, slug-keyed JSON (`export_content_pool` / `import_content_pool`) that round-trips `slot_key`, `solution`, `exclusions`, and section scores — the fields the Markdown/DevPedia pool drops. The DB is a projection of the pool; a from-scratch rebuild + idempotency test proved it ([ADR 0015](../decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)).
*   **End-to-end curriculum pipeline** proven once and reusable for every technology: generate → validate → review → freeze → `content_pool` → import → production. No manual SQL. Decisions in ADRs [0012](../decisions/0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md)–[0015](../decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md); execution in the [migration runbook](../ops/python-fundamentals-production-migration-runbook.md).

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

### Installability (PWA) ✅
*   Web app manifest + hand-rolled service worker (no third-party build plugin — `next-pwa`
    was evaluated and rejected for an unmaintained, vulnerable dependency chain): installable
    on Android/desktop, cache-first static assets, network-first pages with an offline
    fallback page. `/api/v1/*` and `/uploads/*` are never cached. Manifest shortcuts + a custom
    in-app install banner; a user-acknowledged update prompt instead of a silent takeover;
    offline queueing of exercise-attempt submissions (Background Sync + foreground fallback);
    Web Push notifications (VAPID) for new followers, achievement unlocks, and a daily
    streak-reminder job — piggybacking on the existing notification trigger points. Push
    delivery no-ops until a real VAPID keypair is generated and set in `.env`. See
    `docs/features/pwa.md` and `openspec/changes/add-pwa-support/` (+ 4 follow-on changes, none
    archived yet).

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

### PWA / Installability
*   Final app icon + iOS splash screens — blocked on a design deliverable
    (`openspec/changes/polish-pwa-branding/`).
*   Generate and configure a real VAPID keypair so Web Push actually delivers (currently
    shipped but no-ops without it — see "Installability (PWA)" above).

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
