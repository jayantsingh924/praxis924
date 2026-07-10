# Product Vision & Product Requirement Document (PRD) - Praxis924

## 1. Product Vision

**Praxis924** is an AI-powered skill-practice and learning platform. Admins author a structured
**syllabus** (Technology → Framework → Lessons), and the system **AI-generates** each lesson —
four explanatory sections (each passed through an AI review/improve loop) plus interactive
exercises — optionally **grounded in an uploaded dataset via RAG**. Learners browse published
lessons, practice exercises, attempt an AI-graded coding challenge, ask a lesson-anchored AI
tutor, run short mock interviews, and have their progress tracked with a spaced-repetition
review queue. The curriculum is also a portable **content pool** (export/import a git-friendly
folder of Markdown + quiz YAML), so it can be shared and grown across instances.

The product combines:
*   **AI Author**: turns an admin's framework + subject into an ordered basics→advanced syllabus, then generates each lesson via a durable workflow.
*   **AI Tutor**: a lesson-anchored Q&A assistant grounded in the lesson's own sections (streamed token-by-token).
*   **AI Teacher chat**: a role-scoped conversational assistant for free-form learning questions.
*   **AI Evaluator**: derives a small coding challenge from a lesson and grades the learner's submission.
*   **AI Interviewer**: a stateless mock-interview loop (a fixed number of questions, then a single score with feedback).

### 1.1 Long-term Goal
A multi-technology, multi-framework AI learning suite whose curriculum can be authored once,
quality-reviewed by AI, published to learners, and shared between instances as a content pool.

---

## 2. Core Value Proposition & Problem Statement

### 2.1 The Problem
1.  **Curriculum authoring is slow.** Producing structured, consistent lessons (theory, practical examples, key principles, summary, exercises) by hand does not scale across technologies and levels.
2.  **Generated content is uneven.** A single LLM pass produces shallow or inconsistent material with no quality gate.
3.  **Ungrounded generation drifts.** Without grounding in a trusted dataset, generated lessons hallucinate or wander off-topic.
4.  **Learning is passive.** Reading without exercises, a tutor, graded practice, and spaced review leaves knowledge un-reinforced.

### 2.2 The Solution
Praxis924 delivers a closed authoring-to-learning loop:
**Admin builds Technology/Framework → (optional) upload a grounding dataset → AI designs a
syllabus → durable per-lesson generation with an AI review/improve loop → admin reviews,
fills gaps, and publishes → learners browse, practice exercises, attempt the AI-graded
challenge, ask the lesson tutor, run mock interviews → progress + spaced-repetition review.**
Curriculum can be exported/imported as a content pool. Learners (and other contributors) can
submit lessons for admin approval.

---

## 3. Users & Roles

- **Admin** — authors Technologies, Frameworks, and lessons; uploads grounding datasets;
  triggers syllabus + lesson generation; edits sections/exercises; fills gaps; publishes;
  reviews learner contributions; exports/imports the content pool.
- **Learner** — browses published curriculum, completes exercises, attempts the coding
  challenge, uses the tutor and AI Teacher chat, runs mock interviews, follows a roadmap, and
  works a spaced-repetition review queue. Guests may read the published curriculum, but
  progress, tutor, challenge grading, and mock interviews require sign-in.

Roles are an attribute on the `User` record; admin-only routes are guarded by `require_admin`.
An admin is auto-seeded on startup from `ADMIN_EMAIL` / `ADMIN_PASSWORD`.

---

## 4. Feature Set (shipped)

### Feature 1: Identity & Onboarding
*   Email/password registration and login. Login returns an access token and a refresh token in the JSON response body; API calls are authenticated with a bearer token.
*   Onboarding captures profile fields used to build a roadmap: target role, experience level, learning track, goal, focus areas, and target timeline (weeks).

### Feature 2: Admin Authoring & Curriculum
*   Manage **Technology → Framework → ContentItem (lesson)** hierarchy (create / edit / reorder / delete).
*   **Syllabus generation**: `POST /admin/frameworks/{id}/syllabus` asks the LLM for an ordered basics→advanced outline and creates lesson **drafts**.
*   **AI lesson reorder**: propose a basics→advanced order for existing lessons; admin previews and applies it.
*   Lessons can also be created by pasting/uploading JSON, or imported from the content pool, or promoted from an approved contribution.

### Feature 3: RAG Grounding (per framework)
*   Admin uploads a JSON dataset to a framework. It is chunked (alpaca-aware), embedded via Hugging Face, and stored in **pgvector** (indexed in the background).
*   During generation, the top-K relevant chunks are retrieved (vector cosine search, with keyword/first-N fallback) to ground the lesson; citations are persisted.

### Feature 4: Durable Lesson Generation
*   `POST /admin/content/{id}/generate` (and `/frameworks/{id}/generate-all`) runs a **DBOS durable workflow**: build a grounded source → generate 4 sections (`main_explanation`, `practical_explanation`, `key_principles`, `summary`), each with an **AI review/improve loop** (score < threshold → improve, capped rounds) → generate exercises → persist + citations → `generation_status = generated`.
*   The workflow is checkpointed to Postgres and resumes from its last completed step after a restart. A `GenerationRun` row tracks each attempt; a concurrency limit serializes runs to respect LLM rate limits.
*   **Fill gaps** regenerates only missing/empty sections and missing exercise kinds (zero LLM calls when complete) and filters out fallback placeholders so an outage never persists junk.

### Feature 5: Publish & Learner Library
*   Admin publishes a generated lesson (`draft → published`). The learner library browses Technologies → Frameworks → published lessons; the lesson viewer renders the four sections plus tabbed Practice / Code / Sources.
*   Full-text + semantic **search** across published lessons.

### Feature 6: Practice, Challenge & Tutor
*   **Exercises** (`mcq`, `fill_blank`, `calculation`) graded client-side; attempts recorded to drive progress and accuracy.
*   **Coding challenge**: an AI-derived challenge per lesson; the learner's submission is **AI-graded** (no code is executed on the server). Passing marks the lesson's challenge as passed.
*   **AI Tutor**: lesson-anchored Q&A grounded in the lesson's own sections, streamed via SSE; falls back to a non-streaming endpoint.

### Feature 7: AI Teacher Chat
*   Role-scoped chat sessions (persisted) with streamed responses, for free-form learning questions outside a single lesson.

### Feature 8: Mock Interview
*   Stateless: the client replays the transcript each turn. The interviewer asks a fixed number of questions (currently **3**); after the final answer the LLM returns a single score (`/100`) plus written feedback. No interview tables are persisted.

### Feature 9: Roadmap
*   A week-by-week roadmap. When the learner's chosen track has published lessons, the roadmap is built from the real curriculum (each task links to a lesson and reflects real completion); otherwise an LLM generates a topical roadmap. Goal-aware checkpoints (e.g. mock interview, quiz) may be appended per week.

### Feature 10: Progress & Spaced Repetition
*   Progress summary: lessons completed / total, completion %, exercises attempted/correct, accuracy %, active days, and streak.
*   **Review queue**: lessons due for review (spaced repetition); marking a lesson reviewed advances the interval if remembered, or resets it if forgotten.

### Feature 11: Contributions
*   Any authenticated user can submit a lesson (Markdown) for review. Admins list/approve/reject; approval creates a draft lesson in a chosen framework for generation and publishing.

### Feature 12: Content Pool
*   Export all published lessons as a git-friendly folder/zip (Markdown + quiz YAML); import a pool back (idempotent by slug). Available via admin UI, CLI scripts, and an opt-in startup seed directory.
