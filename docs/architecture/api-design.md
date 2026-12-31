# API Design - Praxis924

This document describes the API currently implemented by the Praxis924 FastAPI backend.

## Global Specifications

- Base URL: `/api/v1`
- Content type: `application/json`
- Auth: Bearer JWT in `Authorization: Bearer <access_token>`
- Interactive docs: `/docs`
- Health check: `GET /health`

## Authentication

### Register User

- Method: `POST`
- Path: `/auth/register`
- Auth required: No

Request:

```json
{
  "email": "learner@example.com",
  "password": "StrongPassword123!",
  "full_name": "Jane Doe",
  "experience_level": "1-3_years",
  "target_role": "FastAPI Developer",
  "target_companies": "Google, Meta"
}
```

Response `201`:

```json
{
  "id": "e2a39281-a8ef-41da-a7bd-31bd1df8f15d",
  "email": "learner@example.com",
  "full_name": "Jane Doe",
  "experience_level": "1-3_years",
  "target_role": "FastAPI Developer",
  "target_companies": "Google, Meta",
  "roadmap_data": null,
  "is_active": true,
  "created_at": "2026-06-04T17:30:00"
}
```

Allowed `experience_level` values:

- `fresher`
- `1-3_years`
- `3-5_years`
- `senior`

### Login

- Method: `POST`
- Path: `/auth/token`
- Auth required: No

Request:

```json
{
  "email": "learner@example.com",
  "password": "StrongPassword123!"
}
```

Response `200`:

```json
{
  "access_token": "jwt-access-token",
  "refresh_token": "jwt-refresh-token",
  "token_type": "bearer",
  "expires_in": 900
}
```

Refresh: `POST /auth/refresh` with `{ "refresh_token": "..." }` exchanges a valid refresh token for a fresh access/refresh pair (same response shape as login).

## Users

### Get Current Profile

- Method: `GET`
- Path: `/users/me`
- Auth required: Yes

Response `200`:

```json
{
  "id": "e2a39281-a8ef-41da-a7bd-31bd1df8f15d",
  "email": "learner@example.com",
  "full_name": "Jane Doe",
  "experience_level": "1-3_years",
  "target_role": "FastAPI Developer",
  "target_companies": "Google, Meta",
  "roadmap_data": null,
  "is_active": true,
  "created_at": "2026-06-04T17:30:00"
}
```

### Update Current Profile

- Method: `PATCH`
- Path: `/users/me`
- Auth required: Yes

Request:

```json
{
  "full_name": "Jane A. Doe",
  "experience_level": "3-5_years",
  "target_role": "Senior Backend Engineer",
  "target_companies": "Netflix, Stripe"
}
```

Response `200`: updated user profile.

## Chat

Chat endpoints create persistent user-owned sessions and store both user and AI messages. AI responses are generated through the provider-priority `llm_service` (OpenAI → OpenRouter → Groq → NVIDIA → Gemini → Hugging Face; the paid OpenAI/OpenRouter tiers are skipped in production unless `ALLOW_PAID_PROVIDERS=true`) using role-specific system prompts.

### Create Chat Session

- Method: `POST`
- Path: `/chat/sessions`
- Auth required: Yes

Request:

```json
{
  "role": "FastAPI Developer"
}
```

Response `201`:

```json
{
  "id": "5d5c5580-e31f-4a5c-8440-55e11984f264",
  "role": "FastAPI Developer",
  "created_at": "2026-06-04T17:35:00",
  "messages": []
}
```

### List Chat Sessions

- Method: `GET`
- Path: `/chat/sessions`
- Auth required: Yes

Response `200`:

```json
[
  {
    "id": "5d5c5580-e31f-4a5c-8440-55e11984f264",
    "role": "FastAPI Developer",
    "created_at": "2026-06-04T17:35:00",
    "messages": []
  }
]
```

### Get Chat Session

- Method: `GET`
- Path: `/chat/sessions/{session_id}`
- Auth required: Yes

Response `200`: chat session with messages.

### Delete Chat Session

- Method: `DELETE`
- Path: `/chat/sessions/{session_id}`
- Auth required: Yes

Response `204`: deletes the session and its messages (must be owned by the caller).

### Send Message

- Method: `POST`
- Path: `/chat/sessions/{session_id}/message`
- Auth required: Yes

Request:

```json
{
  "content": "Ask me about FastAPI dependency injection."
}
```

Response `200`:

```json
{
  "id": "41a1848a-2f29-4c2a-b080-b1bff5dc34ce",
  "sender": "ai",
  "content": "Great. Explain how dependency overrides help when testing FastAPI routes.",
  "created_at": "2026-06-04T17:36:00"
}
```

## Roadmap

Roadmaps are stored as JSON text in the current user record. The backend generates them through the provider-priority `llm_service` (OpenAI → OpenRouter → Groq → NVIDIA → Gemini → Hugging Face) and falls back to built-in templates if generation or parsing fails.

### Get Current Roadmap

- Method: `GET`
- Path: `/roadmap`
- Auth required: Yes

Response `200`:

```json
[
  {
    "id": "week-1",
    "title": "Week 01: Async/Await & Concurrency Basics",
    "subtitle": "FastAPI Async loop and Event Handlers",
    "status": "active",
    "tasks": [
      {
        "id": "w1-t1",
        "title": "Event loop, coroutines and task scheduling in python",
        "type": "Theory",
        "status": "pending",
        "tag": "Core"
      }
    ]
  }
]
```

### Regenerate Roadmap

- Method: `POST`
- Path: `/roadmap/generate`
- Auth required: Yes

Response `200`: generated roadmap array.

### Update Roadmap Task Status

- Method: `PATCH`
- Path: `/roadmap/task/{task_id}`
- Auth required: Yes

Request:

```json
{
  "status": "completed"
}
```

Response `200`: full updated roadmap array.

## Learner Content (`/content`)

The browse endpoints use **optional auth** — guests can read the full published curriculum
without logging in (a token, if present, is accepted but not required). Only the coding
challenge, code-run, and code-explanation endpoints **require login**.

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| GET | `/content/search?q=` | Optional | Search published lessons (full-text + semantic); needs `q` ≥ 2 chars |
| GET | `/content/technologies` | Optional | List active technologies |
| GET | `/content/technologies/{tech_slug}/frameworks` | Optional | Frameworks under a technology |
| GET | `/content/frameworks/{fw_id}/items` | Optional | Published lessons in a framework |
| GET | `/content/items/{content_id}` | Optional | Full lesson (sections + exercises + citations) |
| GET | `/content/items/{content_id}/challenges` | Required | List the lesson's coding challenges |
| GET | `/content/items/{content_id}/challenges/{challenge_id}` | Required | One coding challenge |
| POST | `/content/items/{content_id}/challenges/{challenge_id}/grade` | Required | Grade a submission for that challenge |
| GET | `/content/items/{content_id}/challenges/{challenge_id}/attempts` | Required | The learner's past attempts |
| POST | `/content/run-code` | Required (entitled) | Run Python in the isolated Piston sandbox → stdout/stderr/exit code |
| POST | `/content/explain-code` | Required | Stream an AI explanation of a code snippet `{ code, language? }` as SSE. Uses one turn of the AI allowance; 503 when Redis is down |
| POST | `/content/items/{id}/explain` | Required | One lesson block explained another way: `{ block_id, style, language }`. Only `style: simpler` is open; `analogy` and `example` return 503. 200 `ready` with the text, or 202 `pending` while another request is writing it (ask again). A saved answer is free, a new one uses one turn of the AI allowance. 409 `LESSON_CHANGED`, 429 limit, 503 when off, or Redis or the AI is down |
| DELETE | `/content/items/{id}/explain` | Admin | Forget one saved explanation (same fields, as query parameters) |

There is no separate lesson-tutor endpoint: lesson Q&A goes through Lucy, the AI mentor
(`/chat/sessions/{id}/message[/stream]` with a `lesson_id` context, plus `/mentor/*`;
code in `backend/app/domains/mentor/`).

## Interview (`/interview`, auth required)

A mock interview built only from lessons the learner has finished. The rules are in
`backend/app/domains/learning/services/interview_service.py`.

| Method | Path | What it does |
|---|---|---|
| GET | `/interview/options` | Technologies and paths with at least one finished lesson. Empty means locked |
| POST | `/interview/sessions` | Start: `{ technology_id, framework_id? }`. `409 INTERVIEW_LOCKED` if nothing there is finished, `503` if the AI could not write questions (nothing saved). Closes an unfinished one |
| GET | `/interview/sessions` | Finished interviews, plus the one in progress |
| GET | `/interview/sessions/{id}` | One interview. The answer key is included only after it is completed |
| POST | `/interview/sessions/{id}/questions/{question_id}/answer` | `{ response }` or `{ skip: true }` for the current question. The last one completes and scores it |
| POST | `/interview/sessions/{id}/abandon` | End without a score |

Rounds, in order: 2 yes/no and 3 multiple choice (from the lessons' own quiz), 2 fill in the
blank, 2 explain (plus at most one follow-up), 1 coding task (languages in `CODE_LANGUAGES`).
The questions, answers and marks are stored as one document in `interview_sessions.history`.

## Progress (`/progress`, auth required)

Per-learner lesson completion and exercise attempts (powers Dashboard/Progress).

| Method | Path | Description |
| --- | --- | --- |
| GET | `/progress/summary` | `{ lessons_completed, lessons_total, completion_pct, exercises_attempted, exercises_correct, accuracy_pct, active_days, streak_days }` |
| GET | `/progress/lessons/completed` | List of completed lesson ids |
| GET | `/progress/lessons/{lesson_id}` | `{ lesson_id, completed, challenge_passed }` |
| POST | `/progress/lessons/{lesson_id}/complete` | Body `{ completed: bool }` |
| POST | `/progress/lessons/{lesson_id}/challenge-passed` | Flag the coding challenge passed |
| POST | `/progress/exercises/{exercise_id}/attempt` | Body `{ answer?, option_index?, content_version?, lesson_id? }`. The server marks it. `409 QUESTION_CHANGED` if the version shown was not kept |
| GET | `/progress/lessons/{lesson_id}/result` | The lesson's quiz score: first try, after revising, new questions |
| GET | `/progress/review-queue` | Lessons due for spaced-repetition review today/overdue |
| POST | `/progress/lessons/{lesson_id}/review` | Mark reviewed; body `{ remembered: bool }` (true advances the interval, false resets to day-1) |

## Chat streaming

In addition to `POST /chat/sessions/{id}/message`, `POST /chat/sessions/{id}/message/stream`
streams the AI reply as SSE and persists it on completion.

## Admin — Content Management (`/admin`, admin role required)

Thin CRUD + generation surface. Full schemas in `/docs`.

| Group | Endpoints |
| --- | --- |
| Technologies | `GET/POST /admin/technologies`, `GET/PATCH/DELETE /admin/technologies/{id}`, `GET/POST /admin/technologies/{id}/frameworks` |
| Frameworks | `GET/PATCH/DELETE /admin/frameworks/{id}` |
| Datasets (RAG) | `POST /admin/frameworks/{id}/datasource` (upload), `GET /admin/frameworks/{id}/datasources`, `DELETE /admin/datasources/{id}` |
| Lessons | `POST/GET /admin/frameworks/{id}/content`, `POST /admin/frameworks/{id}/content/upload`, content `GET/PATCH/DELETE /admin/content/{id}`, `GET /admin/content/{id}/full`, `GET /admin/content/{id}/runs` |
| Ordering | `PATCH /admin/frameworks/{id}/content/reorder`, `POST /admin/frameworks/{id}/content/arrange` (AI) |
| Generation | `POST /admin/frameworks/{id}/syllabus`, **`POST /admin/frameworks/{id}/generate-all`** (`202 Accepted`, durably enqueues a workflow per lesson), **`POST /admin/content/{id}/generate`** (`202 Accepted`, durable DBOS workflow; poll `GET /admin/content/{id}`), `POST /admin/content/{id}/optimize`, **`POST /admin/content/{id}/fill-gaps`** (token-frugal: only missing parts), `POST /admin/content/{id}/publish` |
| Sections/Exercises | `PATCH /admin/content/sections/{id}`, `POST /admin/content/{id}/exercises`, `PATCH/DELETE /admin/content/exercises/{id}`, `PATCH /admin/content/{id}/exercises/reorder` |
| Content pool | Sync with the canonical JSON pool: **`GET /admin/sync/status`**, **`GET /admin/sync/diff`**, **`GET /admin/sync/capabilities`**, **`GET /admin/sync/history`**, **`POST /admin/sync/pull`** (pool → DB), **`POST /admin/sync/push`** (DB → pool; authoring environments only). **`POST /admin/pool/optimize-all`** (background batch-optimize draft lessons). The legacy `GET /admin/pool/export`, `POST /admin/pool/import`, `GET /admin/pool/scan` and `POST /admin/pool/import-dir` routes are deprecated and always refuse — see `docs/features/content-pool.md` |

Note: `generate-all` and `content/{id}/generate` return **`202 Accepted`** because generation runs
asynchronously as durable DBOS workflows; clients poll the lesson's `generation_status` for progress.

## Contributions (`/contributions`)

Community lesson submissions awaiting admin review. Any authenticated learner can submit;
admins triage. Approving a contribution creates a draft `ContentItem` in the chosen framework.

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| POST | `/contributions` | Required | Submit a lesson `{ title, topic?, level, framework_id?, content_markdown, notes? }` → `201` contribution |
| GET | `/contributions/my` | Required | List the caller's own submissions |
| GET | `/contributions/admin?status_filter=` | Admin | List contributions by status (`pending` default / `approved` / `rejected` / `all`) |
| GET | `/contributions/admin/{contribution_id}` | Admin | Full contribution detail (includes `content_markdown`) |
| POST | `/contributions/admin/{contribution_id}/approve` | Admin | Approve `{ framework_id, feedback? }` → creates a draft lesson in that framework |
| POST | `/contributions/admin/{contribution_id}/reject` | Admin | Reject `{ feedback? }` |

Approve/reject return `409 Conflict` if the contribution was already reviewed.

## Direct Messaging (`/messaging`, auth required)

Real-time 1-on-1 and group DMs between users who **mutually follow** (both directions present in
`user_follows`). History and management are REST; live delivery is the WebSocket below. See
`docs/features/direct-messaging.md` for the full design.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/messaging/unread-count` | `{ total_unread }` — single query, powers the header Messages badge |
| GET | `/messaging/conversations` | Conversations for the caller, each with `last_message` + `unread_count`, plus `total_unread` |
| POST | `/messaging/conversations/direct` | Body `{ user_id }` → `201` conversation. **Idempotent**: an existing 1-on-1 with that user is returned, not duplicated |
| POST | `/messaging/conversations/group` | Body `{ title, member_ids }` → `201`. Creator must mutually-follow every member |
| POST | `/messaging/conversations/{id}/members` | Body `{ user_id }` → `204`. Same mutual-follow gate |
| GET | `/messaging/conversations/{id}/messages` | Bounded page, oldest→newest. `?before=<ISO ts>&limit=1..100` (default 50); response carries `next_before` for "load older" |
| POST | `/messaging/conversations/{id}/messages` | Body `{ content }` → `201` message. Persists first, then fans out live |
| POST | `/messaging/conversations/{id}/read` | `204` — advances the caller's `last_read_at` (this is what zeroes unread and emits the read receipt) |

Every read enforces participant-only access; a non-participant gets `403` (`AuthorizationError`).
A non-mutual-follow start/add is rejected the same way.

### WebSocket `/api/v1/messaging/ws`

The platform's only two-way channel. Auth is the JWT offered as a subprotocol on
connect (`Sec-WebSocket-Protocol: praxis924.v1, bearer.<JWT>`; the server selects `praxis924.v1`),
never in the URL, because servers log URLs. An invalid token closes with `1008` (policy violation)
rather than accepting the socket. Frames are small JSON objects.

- **Inbound** (client → server): `join` / `leave` (a room is a conversation id), `typing`
  (`{ state: "start" | "stop" }`), `message`, `read`, `ping` (app-level heartbeat; server replies
  `{"type": "pong"}` so a client can detect a half-open socket and force-reconnect).
- **Outbound** (server → client): `message`, `typing`, `read`, `presence`, `pong`.

Fan-out goes through a **Redis pub/sub backplane** (`messaging_events.py` publishes synchronously,
`ws_manager.py` subscribes and pushes to locally-connected sockets), so a recipient served by a
different worker still receives the event. Redis being down degrades to same-worker delivery and
logs — it never fails the send, because the message is already persisted by then.

Typing and presence are **ephemeral** — broadcast only, never stored.

> **Prod nginx needs its own `location /api/v1/messaging/ws` block** with the
> `Upgrade`/`Connection "upgrade"` headers and no trailing slash on `proxy_pass`. It is committed
> at `docs/ops/nginx/praxis924.conf`; a host rebuild can silently drop it.

## Error Behavior

FastAPI validation errors use the standard `422` response format. Application errors currently use a `detail` string, for example:

```json
{
  "detail": "Chat session not found"
}
```

Common statuses:

- `400`: duplicate registration email
- `401`: missing, invalid, or expired token
- `404`: owned resource not found
- `422`: request validation failed

## Planned But Not Implemented

- Normalized roadmap/task tables (roadmaps are still JSON in `users.roadmap_data`).

> Note: previously-planned **practice session**, **resume analysis**, and standalone
> **coding-submission** APIs were superseded — interview practice is `/interview/sessions`,
> coding practice is the per-lesson `challenges` endpoints, and analytics is `/progress/*`.
