# Database Design - Praxis924

This document describes the database schema currently implemented by the backend and the intended next schema expansion.

## Current Storage Model

New tables are created at startup via SQLAlchemy `Base.metadata.create_all` (in `app.main`).
*Altering* existing tables is done with **Alembic** (`backend/migrations/`, baseline `0001_baseline`);
see `CLAUDE.md`. PostgreSQL (with the **pgvector** extension) runs in Docker Compose; unit tests use
a SQLite fixture.

Implemented tables:

- **Identity / chat:** `users`, `chat_sessions`, `chat_messages`
- **Content:** `technologies`, `frameworks`, `content_items`, `lesson_sections`, `exercises`
- **RAG:** `data_sources`, `content_chunks` (vector column), `lesson_citations`
- **Generation:** `generation_runs` (one per DBOS generation attempt)
- **Progress:** `lesson_progress`, `exercise_attempts`, `review_schedules` (spaced repetition)
- **Contributions:** `lesson_contributions` (community submissions awaiting admin review)

Roadmap data is still stored as JSON text in `users.roadmap_data` (not yet normalized).

## Current ERD

```mermaid
erDiagram
    users ||--o{ chat_sessions : owns
    chat_sessions ||--o{ chat_messages : contains
    technologies ||--o{ frameworks : has
    frameworks ||--o{ content_items : has
    frameworks ||--o{ data_sources : grounds
    data_sources ||--o{ content_chunks : chunks
    content_items ||--o{ lesson_sections : has
    content_items ||--o{ exercises : has
    content_items ||--o{ lesson_citations : cites
    content_items ||--o{ generation_runs : tracks
    users ||--o{ lesson_progress : tracks
    users ||--o{ exercise_attempts : records
    users ||--o{ review_schedules : schedules
    content_items ||--o{ lesson_progress : of
    content_items ||--o{ review_schedules : of
    exercises ||--o{ exercise_attempts : of
```

## Tables

### users

Stores authentication details and profile fields used for personalization.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key, generated with `uuid.uuid4` |
| `email` | String(255) | Unique, indexed, required |
| `password_hash` | String(255) | Required |
| `full_name` | String(255) | Required |
| `experience_level` | Enum `ExperienceLevel` | `fresher`, `junior` (`1-3_years`), `mid` (`3-5_years`), `senior` |
| `target_role` | String(100) | Required |
| `target_companies` | String(512) | Optional text field, also used by onboarding for skills/targets |
| `roadmap_data` | String/Text | JSON-serialized roadmap array |
| `goal` | String(40) | Onboarding: `interview_prep` / `skill_enhancement` / `job_switch` / `certification` |
| `learning_track` | String(100) | Onboarding: primary technology slug |
| `focus_areas` | String(512) | Onboarding: comma-separated focus topics |
| `target_timeline_weeks` | Integer | Onboarding: desired plan length in weeks |
| `onboarding_completed` | Boolean | Defaults to `false` |
| `role` | Enum `UserRole` | `user` or `admin`, defaults to `user` |
| `is_active` | Boolean | Defaults to `true` |
| `created_at` | DateTime | Defaults to current UTC time |
| `updated_at` | DateTime | Updated on modification |

### chat_sessions

Stores a user-owned AI chat thread.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key, generated with `uuid.uuid4` |
| `user_id` | UUID | Foreign key to `users.id`, cascade delete |
| `role` | String(100) | Role context for the AI prompt |
| `created_at` | DateTime | Defaults to current UTC time |

### chat_messages

Stores user and AI messages for a chat session.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key, generated with `uuid.uuid4` |
| `session_id` | UUID | Foreign key to `chat_sessions.id`, cascade delete |
| `sender` | String(50) | Expected values: `user` or `ai` |
| `content` | Text | Message body |
| `created_at` | DateTime | Defaults to current UTC time |

### Content domain (summary)

| Table | Key columns | Notes |
| --- | --- | --- |
| `technologies` | `id, name, slug, description, icon, is_active, order_index` | Top level |
| `frameworks` | `id, technology_id→technologies, name, slug, is_active` | Under a technology |
| `content_items` | `id, framework_id→frameworks, title, slug, topic, summary, level(enum), order_index, content_format, raw_content, optimized_content, status(enum draft/optimized/published), generation_status(enum pending/generating/generated/failed), generation_error, version, created_by` | A "lesson" |
| `lesson_sections` | `id, lesson_id→content_items, section_type(enum: main_explanation/practical_explanation/key_principles/summary), content, score, rounds, order_index` | 4 per lesson |
| `exercises` | `id, lesson_id→content_items, exercise_type(enum: mcq/fill_blank/calculation), question, options(JSON string), answer, solution, order_index` | N per lesson |

### RAG domain (summary)

| Table | Key columns | Notes |
| --- | --- | --- |
| `data_sources` | `id, framework_id→frameworks, name, status(enum), chunk_count, embedded, error` | Uploaded dataset |
| `content_chunks` | `id, data_source_id, framework_id, text, embedding Vector(EMBED_DIM), order_index` | pgvector-indexed |
| `lesson_citations` | `id, lesson_id, run_id (SET NULL), chunk_id (SET NULL), data_source_id (SET NULL), source_name, snippet, score, method(vector/keyword/fallback), order_index` | Grounding provenance |
| `generation_runs` | `id, lesson_id, framework_id, workflow_id, status(enum queued/generating/generated/failed), attempt, chunks_used, error, queued/started/finished_at` | One per DBOS attempt |

### Progress domain (summary)

| Table | Key columns | Notes |
| --- | --- | --- |
| `lesson_progress` | `id, user_id→users, lesson_id→content_items, completed, challenge_passed, completed_at` | Unique `(user_id, lesson_id)` |
| `exercise_attempts` | `id, user_id→users, exercise_id→exercises, lesson_id, is_correct, answer, created_at` | One row per submission |
| `review_schedules` | `id, user_id→users, lesson_id→content_items, interval_index, next_review_date, last_reviewed_at, created_at, updated_at` | Spaced repetition; unique `(user_id, lesson_id)`. `interval_index` points into `SPACED_INTERVALS` = [1, 3, 7, 14, 30] days |

### Contributions domain (summary)

| Table | Key columns | Notes |
| --- | --- | --- |
| `lesson_contributions` | `id, submitter_id→users, framework_id→frameworks (SET NULL), title, topic, level, content_markdown, notes, status(enum pending/approved/rejected), reviewer_id→users (SET NULL), review_feedback, reviewed_at, created_at, updated_at` | Community-submitted lessons; on approval an admin creates a draft `content_items` row |

## Relationships

- A user can own many chat sessions.
- A chat session can contain many chat messages.
- Deleting a user cascades through chat sessions and messages.
- Deleting a chat session cascades through its messages.

## Current Indexes and Constraints

- `users.email` is unique and indexed.
- Foreign keys enforce ownership between users, sessions, and messages.
- Application logic restricts users to their own chat sessions.

## Planned Schema Expansion

Most of the original expansion is now implemented (content, RAG, generation, and progress
tables all exist; coding/interview practice are stateless rather than table-backed). Remaining:

- Normalize `users.roadmap_data` into `roadmaps` + `roadmap_tasks`.
- `topics` / `skills` so roadmap tasks tie to measurable skills.
- `audit_logs` for admin actions.

## Migration Notes

Alembic is configured (`backend/alembic.ini`, `backend/migrations/`) with baseline `0001_baseline`;
existing databases are stamped at it. **New tables** still come from `create_all` on startup;
**alterations** (columns, enums) go through `alembic revision --autogenerate` + `alembic upgrade head`.
This replaces the old "reset the DB for any schema change" approach.
