# Praxis924 Engineering Status

Last updated: 2026-07-23  
Companion document: [`architecture/codebase-report.md`](architecture/codebase-report.md)

> **2026-07-23 — Python Fundamentals is LIVE in production.** The full curriculum pipeline ran end
> to end and the first technology shipped: **1 technology, 7 learning paths, 62 lessons, 248 sections,
> 619 exercises**, all published. The curriculum was generated → reviewed → frozen → captured to the
> canonical `content_pool` (faithful slug-keyed JSON) and imported into production via
> `import_content_pool` — no manual SQL, no copy-paste. Migration was gated (backup + restore-verify →
> inventory → import → verify counts → frontend restart → UI verification) and confirmed serving
> end-to-end through the public domain; 23 existing users untouched; pre-migration `pg_dump` retained.
> The reusable pipeline (generate → validate → review → freeze → content_pool → import → production)
> and its decisions are in ADRs [0012](decisions/0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md)–[0015](decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)
> and the [migration runbook](ops/python-fundamentals-production-migration-runbook.md).
> **Next: 24–48h stabilization soak + visual-render spot-check, then the next technology on the same pipeline.**
>
> _(Prior — 2026-07-21 — V2 baseline reset: production was reset to a clean empty v2 baseline; 22
> accounts preserved. See [`postmortems/2026-07-21-v2-baseline-migration.md`](postmortems/2026-07-21-v2-baseline-migration.md).)_

This is the weekly operating document for Praxis924. The architecture report explains how the system works; this file answers the execution questions: what is finished, what is tested, what is production-ready, what is blocked, and what should happen next.

## 1. Current Snapshot

| Item | Status |
| --- | --- |
| Current product stage | Advanced MVP / early Phase 1 SaaS |
| Approx current version | v0.8, inferred from feature breadth and remaining hardening |
| Current focus | Lesson quality, production hardening, schema consistency, real-time social polish |
| Most important next build | AI Review + Taxonomy system |
| Main product risk | Existing feature surface is broad; reliability and content quality now matter more than adding more features |
| Main engineering risk | Production hardening gaps: migrations, secrets, monitoring, backups, targeted rate limits |
| Backend test coverage | Moderate and meaningful |
| Frontend test coverage | Weak / not evident |
| CI status by config | Backend tests + migration drift check; frontend lint/build; Docker image publish on `main` |
| Phase 1 progress | Roughly 70-75% feature-complete, 55-65% production-ready |

## 2. Feature Completion Matrix

Legend: `Done` = implemented; `Partial` = implemented but incomplete or not fully wired; `No` = absent; `N/A` = not required for Phase 1.

| Feature | Backend | Frontend | Tested | Production Ready | Notes |
| --- | --- | --- | --- | --- | --- |
| Registration/login | Done | Done | Done | Partial | JWT + refresh works; localStorage token storage is a production risk. |
| Password reset | Done | Done | Partial | Partial | Depends on SMTP config; dev logs links. |
| Email verification | Done | Done | Done | Partial | Needs real SMTP/domain setup. |
| Profile/avatar | Done | Done | Done | Partial | Local volume uploads; needs storage/backups policy. |
| Admin role/access | Done | Done | Partial | Partial | Backend guard exists; frontend guard is convenience. |
| Technology management | Done | Done | Partial | Partial | Soft delete exists; taxonomy validation missing. |
| Framework/path management | Done | Done | Partial | Partial | Metadata and reorder exist. |
| Curriculum generation | Done | Done | Partial | No | No quality gate or taxonomy guard yet. |
| Syllabus generation | Done | Done | Partial | Partial | Generates drafts; needs review metrics. |
| RAG data-source upload/index | Done | Done | Partial | Partial | JSON only; upload bytes are not durable across restart. |
| Lesson generation | Done | Done | Partial | Partial | DBOS durable flow exists; content quality gate missing. |
| Fill gaps | Done | Done | Partial | Partial | Good operational feature; needs review integration. |
| Lesson revision | Done | Done | Partial | Partial | Section/exercise/lesson revision exists. |
| Publishing | Done | Done | Partial | Partial | Manual publish exists; no publish checklist or audit trail. |
| Lesson browsing | Done | Done | Partial | Partial | Published-only browse works. |
| Lesson reader | Done | Done | Partial | Partial | Rich UI exists; needs e2e coverage. |
| Exercises | Done | Done | Done | Partial | New AI generation is MCQ-only; legacy types remain. |
| Coding challenges | Done | Done | Partial | Partial | External sandbox + AI grader; deterministic challenge tests missing. |
| Code execution | Done | Done | Partial | Partial | Wandbox/Piston dependency. |
| Lucy AI Teacher | Done | Done | Done | Done | AG-UI stream + LangGraph runtime + 4 read-only tools + 7-step correction. Safety is 4/4 but still deliberately heuristic (marker-based, no classifier call — see CLAUDE.md). Quality is UNMEASURED: eval deferred with phase 5 of `upgrade-lucy-agentic`. |
| Lesson tutor | Removed | Removed | Removed | Removed | Deleted (was dead code). Lucy owns lesson-anchored tutoring via a `lesson_id`-scoped session. |
| Mock interview | Done | Done | Partial | Partial | LLM-dependent; no deep evaluation tests evident. |
| Roadmap | Done | Done | Partial | Partial | Stored as JSON string; generated by LLM. |
| Progress tracking | Done | Done | Done | Partial | Summary, completions, attempts, streaks. |
| Spaced repetition/review queue | Done | Done | Partial | Partial | Exists; not the same as AI content review. |
| Achievements | Done | Done | Done | Partial | Backend coverage exists. |
| Notes/bookmarks/likes | Done | Done | Done | Partial | Engagement suite implemented. |
| Discussions/moderation | Done | Done | Done | Partial | Reports and admin moderation exist. |
| Content issue reports | Done | Done | Partial | Partial | Useful QA loop, but not a systematic quality gate. |
| Learner contributions | Done | Done | Partial | Partial | Submit/approve/reject flow exists. |
| Social follow/profile | Done | Partial | Done | Partial | People is being folded into Messaging. |
| Direct/group messaging | Done | Done | Done backend | Partial | Backend verified; awaiting manual two-browser visual test. |
| Notification center | Done | Done | Done backend | Partial | Messages separated from bell; manual check pending. |
| Push notifications | Done | Done | Partial | No | VAPID/subscription flow exists; needs device/prod validation. |
| PWA install/update/offline | Done | Done | Partial | No | Manifest/SW/offline queue exist; needs browser QA. |
| Admin analytics | Done | Done | Partial | Partial | Overview exists; metrics depth limited. |
| Trash/restore/purge | Done | Done | Done | Partial | Retention runs on boot, not scheduled. |
| Content pool import/export | Done | Done | Done | Partial | Good seed/import mechanism. |
| Blog/admin articles | Partial | Partial | No | No | Public blog strategy unclear. |
| Monitoring/alerting | No | No | No | No | Required before serious production. |
| Structured logging/request IDs | No | No | No | No | Logs exist, but not production observability. |
| Backups | Partial | N/A | No | No | Scripts/IaC exist; restore drill required. |
| Payments | N/A | N/A | N/A | N/A | Not Phase 1. |
| Multi-tenancy | N/A | N/A | N/A | N/A | Phase 3 or later. |

## 3. Phase 1 Checklist

| Phase 1 capability | Status | Backend | Frontend | Notes |
| --- | --- | --- | --- | --- |
| Auth basics | Done | Done | Done | Register/login/refresh/reset. |
| Admin bootstrap | Done | Done | Done | Seeded admin from env. |
| User profile/onboarding | Done | Done | Done | Track/profile fields exist. |
| Technology CRUD | Done | Done | Done | Taxonomy guard missing. |
| Framework CRUD | Done | Done | Done | Learning path metadata exists. |
| Lesson draft creation | Done | Done | Done | Manual/upload/syllabus. |
| Lesson generation | Done | Done | Done | Durable via DBOS. |
| Lesson publishing | Done | Done | Done | Needs checklist/audit. |
| Learner lesson consumption | Done | Done | Done | Reader exists. |
| Basic exercises | Done | Done | Done | MCQ current path. |
| Progress tracking | Done | Done | Done | Completion/streak/accuracy. |
| Lucy AI Teacher | Done | Done | Done | Best-tested AI assistant path (256-test suite). Roadmap steps 1-8 shipped except MCP exposure + DeepEval, deferred — see `openspec/changes/upgrade-lucy-agentic/tasks.md` §5. |
| Coding challenges | Partial | Done | Done | Needs deterministic grading/test cases. |
| RAG grounding | Partial | Done | Done | JSON-only and indexing durability gaps. |
| Content issue reports | Done | Done | Done | Reactive QA exists. |
| AI content quality gate | Missing | No | No | Approved plan exists in `docs/plans/ai-content-qa-and-taxonomy-check.md`. |
| Taxonomy validation | Missing | No | No | Approved plan exists. |
| Review dashboard | Missing | No | No | Should be part of AI Review implementation. |
| Prompt versioning | Missing | No | No | Needed for generation/review reproducibility. |
| Admin audit log | Missing | No | No | Needed for publish/delete/review actions. |
| Search | Partial | Done | Done | Basic text/vector search; no advanced ranking/taxonomy. |
| Analytics | Partial | Done | Done | Overview exists, not mature product analytics. |
| Notifications | Partial | Done | Done | Bell exists; push not production ready. |
| Messaging | Partial | Done | Done | Built; manual visual checks pending. |
| PWA support | Partial | Done | Done | Needs real-device validation. |
| CI | Partial | Done | Done | Config exists; should verify green on current branch. |
| Backups | Partial | N/A | N/A | Scripts exist; schedule/restore drill missing. |
| Monitoring | Missing | No | No | Required for Phase 1 production. |
| Payments | Not required | N/A | N/A | Defer until after Phase 1 reliability. |
| Multi-tenant orgs | Phase 3 | N/A | N/A | Do not build yet. |

## 4. Current Active Refactors / Workstreams

| Workstream | Status | Source | Next action |
| --- | --- | --- | --- |
| AI content quality gate + taxonomy check | Approved, not implemented | `docs/plans/ai-content-qa-and-taxonomy-check.md` | Implement deterministic validators, review runs, admin panel, taxonomy table. |
| Database schema standardization | Active / partially done | `docs/backlog.md`, `openspec/changes/standardize-db-schema` | Next: pgvector HNSW index, then JSONB migration, then enum/string cleanup. |
| Direct messaging | Built, backend verified | `docs/backlog.md`, `openspec/changes/add-direct-messaging` | Manual two-browser visual test; archive spec; handle deferred race/refcount follow-ups later. |
| Fold People into Messaging | Implemented/build-verified, not fully cleaned | `docs/backlog.md`, `openspec/changes/fold-people-into-messaging` | Manual visual pass; delete old `people/*` files if still intended; archive. |
| Separate notifications from messages | Implemented/backend-verified | `docs/backlog.md`, `openspec/changes/separate-notifications-and-messages` | Manual two-browser check; archive. |
| Lucy error-correction cache | Proposed | `openspec/changes/add-lucy-error-correction-cache` | Decide after AI Review or implement as cost-saving slice. |
| PWA support/push/offline/update polish | In progress across specs | `openspec/changes/add-pwa-*`, `docs/features/pwa.md` | Real-device QA and production VAPID validation. |
| Safe DB migration deploy | Planned/partial | `openspec/changes/safe-db-migration-deploy` | Make Alembic-only production path explicit. |

## 5. Current Known Issues

### Critical

| Issue | Impact | Owner/next action |
| --- | --- | --- |
| No production observability/alerting | Failures in generation, Redis, DB, or frontend can go unnoticed. | Add request IDs, structured logs, metrics, alerts. |
| No verified backup restore drill | Data loss risk despite backup scripts. | Schedule backups and perform restore test. |
| Potential secret hygiene issue | `backend/private_key.pem` and `backend/public_key.pem` are present as untracked files. | Confirm purpose, remove/ignore/rotate if needed. |

### High

| Issue | Impact | Owner/next action |
| --- | --- | --- |
| AI content review system missing | Generated lessons can be published without independent quality gate. | Implement approved AI Review plan. |
| Taxonomy validation missing | Admins can create frameworks as top-level technologies. | Implement lookup-first taxonomy classifier. |
| Startup still uses `Base.metadata.create_all` | Can hide migration drift and weaken production discipline. | Move production to Alembic-only schema management. |
| Auth tokens stored in `localStorage` | XSS can steal access and refresh tokens. | Evaluate HttpOnly cookie migration or stronger CSP/token hardening. |
| No targeted app-level rate limiting | Auth and AI generation can be abused or cause provider cost spikes. | Add Redis-backed per-IP/per-user limits. |

### Medium

| Issue | Impact | Owner/next action |
| --- | --- | --- |
| MCQ planner is basic and MCQ-only | Exercise coverage is narrow. | Keep MCQ for Phase 1; add deterministic quality checks before new types. |
| ~~Tutor split between Lucy and LangChain~~ | Resolved — the LangChain tutor was dead code and is deleted. | Everything routes through Lucy's safety/audit/cache path. |
| LLM provider priority docs disagree with code | Operators may configure wrong provider expectation. | Update `.env.example` and comments or adjust code. |
| Data-source indexing is not durable | Restart during indexing loses raw bytes and marks failed. | Persist uploads or move indexing to DBOS with durable input. |
| Vector search likely full-scans at scale | RAG retrieval may degrade with corpus growth. | Add pgvector HNSW/IVFFLAT index migration. |
| Direct messaging race/focus issues deferred | Duplicate direct conversations or socket churn possible. | Add `dm_key`, per-socket room refs, root socket owner later. |
| Push/PWA not production validated | Install/offline/push may behave inconsistently across devices. | Manual browser/device matrix. |
| Admin audit trail missing | Destructive/publish actions are not centrally auditable. | Add `admin_audit_logs`. |

### Low

| Issue | Impact | Owner/next action |
| --- | --- | --- |
| Blog route redirects to admin blog | Product intent unclear. | Decide public blog strategy. |
| Retention purges run on boot only | Cleanup depends on deploy/restart cadence. | Move to scheduled DBOS job. |
| Some docs contain encoding artifacts | Documentation polish issue. | Normalize encoding during docs cleanup. |
| Legacy exercise types still in enum | Can confuse future implementers. | Mark legacy or remove after migration. |

## 6. AI Prompt Inventory

| Prompt / AI function | File | Used by | Status |
| --- | --- | --- | --- |
| Lucy role system prompts | private engine `tutor/prompts.py` (basic: `backend/app/engine/basic/prompts.py`) | `lucy_service.py` via the engine | Active |
| Lucy style prompts | private engine `tutor/prompts.py` | `lucy_service.py` via the engine | Active |
| Lucy grounding instruction | `backend/app/domains/mentor/prompts.py` | `lucy_service.py` | Active |
| Lucy error-correction instruction | private engine `tutor/prompts.py` (basic: `backend/app/engine/basic/prompts.py`) | `lucy_service.py` via the engine | Active |
| Lucy safety instruction | `backend/app/domains/mentor/prompts.py` | `lucy_service.py` | Active |
| ~~Lesson tutor system prompt~~ | ~~`backend/app/services/tutor_chain.py`~~ | — | Removed (file deleted; was unreferenced) |
| Section generation prompt | `backend/app/services/llm_service.py::generate_section` | DBOS generation | Active |
| Section scoring prompt | `backend/app/services/llm_service.py::score_section` | DBOS generation | Active |
| Section improvement prompt | `backend/app/services/llm_service.py::improve_section` | DBOS generation | Active |
| Section revision prompt | `backend/app/services/llm_service.py::revise_section` | Admin revise | Active |
| Exercise revision prompt | `backend/app/services/llm_service.py::revise_exercise` | Admin revise | Active |
| Lesson metadata extraction | `backend/app/services/llm_service.py::extract_lesson_metadata` | Exercise planner | Active |
| Exercise generation prompt | `backend/app/services/llm_service.py::generate_exercises` | DBOS generation | Active, MCQ-only planner upstream |
| Glossary generation prompt | `backend/app/services/llm_service.py::generate_glossary` | DBOS generation | Active, best-effort |
| Syllabus designer | `backend/app/engine/basic/prompts.py` (production: private engine `prompts/prompts.py`) | `generate_syllabus` | Active |
| Framework metadata prompt | `backend/app/services/llm_service.py::generate_framework_metadata` | Admin framework metadata | Active |
| Curriculum designer | `backend/app/engine/basic/prompts.py` (production: private engine `prompts/prompts.py`) | Curriculum generation | Active |
| Learning path designer | `backend/app/engine/basic/prompts.py` (production: private engine `prompts/prompts.py`) | Learning path metadata | Imported/available |
| Curriculum gap reviewer | `backend/app/engine/basic/prompts.py` (production: private engine `prompts/prompts.py`) | Curriculum gap review | Active |
| Curriculum granularity reviewer | `backend/app/engine/basic/prompts.py` (production: private engine `prompts/prompts.py`) | Curriculum review | Active |
| Lesson arranger | `backend/app/services/llm_service.py::arrange_lessons` | Admin arrange | Active |
| Syllabus restructure prompt | `backend/app/services/llm_service.py::restructure_syllabus` | Admin restructure | Active |
| Challenge list prompt | `backend/app/services/llm_service.py::generate_challenge_list` | Challenge generation | Active |
| Full coding challenge prompt | `backend/app/services/llm_service.py::generate_coding_challenge` | Practice challenges | Active |
| Code grading prompt | `backend/app/services/llm_service.py::grade_code` | Challenge submit | Active, advisory |
| Mock interview questions prompt | `backend/app/integrations/ai/llm_service.py::interview_plan` | Mock interview | Active |
| Mock interview marking prompt | `backend/app/integrations/ai/llm_service.py::interview_grade` | Mock interview | Active |
| Roadmap generation prompt | `backend/app/services/llm_service.py::generate_roadmap` | Learner roadmap | Active |
| Planned lesson review prompt | Proposed `llm_service.review_lesson` | AI Review plan | Approved, not implemented |
| Planned taxonomy classifier prompt | Proposed `llm_service.classify_technology` | Taxonomy plan | Approved, not implemented |

Prompt management gaps:

- Prompt versions are not currently stored on generation runs.
- Provider/model/token metadata is not consistently stored with AI outputs.
- Lucy has audit logs, but generation prompts do not have comparable audit metadata.
- Planned AI Review explicitly adds `prompt_version`, `review_model`, and `review_provider`.

## 7. AI Cost / Call Shape Analysis

Exact dollar cost depends on provider, model, and plan. This table captures the call count and token-pressure shape so cost can be managed.

| AI feature | Providers | Approx calls per user action | Approx token shape | Caching | Cost risk |
| --- | --- | --- | --- | --- | --- |
| Full lesson generation | Groq/NVIDIA/Gemini/HF via `llm_service` | Usually 4 section generations + 4 scores + 0-8 improvements + metadata + glossary + ~10 exercise calls = about 20 calls worst/common | Each section/exercise call sends up to ~3k source chars plus prompt; output can be long | Redis response cache for identical chat payloads | High |
| Fill gaps | Same | Only missing sections/exercises; 0 to many calls | Similar per missing item | Redis | Medium |
| Lesson revise | Same | One call per revised section + scoring | Existing section + source | Redis | Medium |
| Section revise | Same | 1 revise + 1 score | One section + source | Redis | Low/Medium |
| Exercise revise | Same | 1 call | Existing exercise + source | Redis | Low |
| Curriculum generation | Same | 1-3 calls depending on draft/gap/granularity flow | Medium structured JSON prompts | Redis | Medium |
| Syllabus generation | Same | 1 call | Subject/framework prompt; structured JSON | Redis | Low/Medium |
| Arrange/restructure | Same | 1 call | Lesson catalog; grows with syllabus size | Redis | Medium |
| Lucy normal chat | Same | 1 call per message | History + style + grounding up to ~3k chars | Redis for identical payloads, usually low hit rate | Medium |
| Lucy streaming | Same | 1 streaming call | Similar to chat | Usually no meaningful cache benefit | Medium |
| Lesson tutor | LangChain Groq/Gemini/HF | 1 streaming call per query | Lesson context up to ~3k chars + history | No custom Redis cache in this path | Medium |
| Challenge list | Same | 1 call | Lesson source excerpt | Redis | Low/Medium |
| Full challenge generation | Same | 1 call | Lesson source + selected challenge | Redis | Low/Medium |
| Code grading | Same | 1 call per submit | Challenge + submitted code | Redis possible but unique code means low hit | Medium |
| Mock interview | Same | 1 call per question + 1 evaluation | Transcript grows each turn | Redis low hit | Medium |
| Roadmap generation | Same | 1 call | User profile/goals | Redis | Low |
| Embedding data source | Hugging Face embeddings | 1 call per batch of up to 32 chunks | Dataset-size dependent, capped by `MAX_INDEX_CHUNKS` | No Redis cache | Medium/High for large uploads |
| Planned AI lesson review | Explicit review provider or normal chain | 1 extra call per reviewed lesson | Full generated lesson content | Could use Redis but should store review run | Medium/High |
| Planned taxonomy classify | Lookup first, LLM on miss only | 0 calls on known names, 1 on unknown | Tiny prompt | Approved results become DB cache | Low |

Cost-control recommendations:

1. Store provider/model/tokens/cost estimates on `GenerationRun` and planned `LessonReviewRun`.
2. Keep `generate-all` review skipped by default as proposed.
3. Implement Lucy error-correction cache after AI Review if repeated wrong-answer explanations become common.
4. Add per-admin generation budgets and queue visibility before broad beta.
5. Track cache hit rate; Redis cache is only valuable if repeated payloads actually happen.

## 8. Database Growth Plan

Today the model layer defines about 34 application tables.

### Today

| Area | Existing tables |
| --- | --- |
| Users/auth/profile | `users` |
| Curriculum/content | `technologies`, `frameworks`, `content_items`, `lesson_sections`, `exercises`, `data_sources`, `content_chunks`, `lesson_citations`, `generation_runs` |
| Progress/review | `lesson_progress`, `exercise_attempts`, `review_schedules`, `user_achievements` |
| Challenges | `lesson_challenges`, `challenge_attempts` |
| Lucy/chat | `chat_sessions`, `chat_messages`, `chat_audit_log` |
| Engagement | `lesson_notes`, `lesson_likes`, `lesson_bookmarks`, `discussion_comments`, `discussion_reports`, `content_issue_reports` |
| Social/messaging | `user_follows`, `conversations`, `conversation_participants`, `messages` |
| Notifications/push/activity | `notifications`, `push_subscriptions`, `user_sessions`, `lesson_time_spent` |
| Contributions | `lesson_contributions` |

### Phase 1 Expected Additions

| Table / change | Purpose | Priority |
| --- | --- | --- |
| `lesson_review_runs` | Store deterministic + AI quality review history per lesson/generation. | P0 |
| `taxonomy_entries` | Lookup-first technology/framework/library classification. | P0 |
| `generation_runs.review_status` | Show review pending/completed/failed/skipped from existing run history. | P0 |
| `admin_audit_logs` | Record publish/delete/review/admin changes. | P1 |
| JSONB migration for `exercises.options`, `content_items.glossary` | Make structured fields queryable and safer. | P1 |
| pgvector HNSW/IVFFLAT index on `content_chunks.embedding` | Scale RAG retrieval. | P1 |

### Phase 2 Expected Additions

| Table / change | Purpose |
| --- | --- |
| `framework_review_runs` | Curriculum sequence review: prerequisites, difficulty progression, coverage. |
| `learning_objectives` | First-class objectives tied to lessons/exercises. |
| `lesson_versions` | Full editorial history, diff, rollback. |
| `prompt_versions` or prompt metadata table | Central prompt registry if inline constants become hard to manage. |
| `notification_preferences` | User control over email/push/in-app categories. |
| `search_index_metadata` | Better ranking/taxonomy/search analytics if needed. |

### Phase 3 Expected Additions

| Table / change | Purpose |
| --- | --- |
| `organizations`, `memberships`, `roles` | Multi-tenant SaaS. |
| `plans`, `subscriptions`, `invoices` | Billing/entitlements. |
| `cohorts`, `assignments`, `assessment_runs` | Team/classroom learning. |
| `recommendation_events`, `recommendations` | Adaptive learning. |
| `experiment_assignments`, `ab_test_events` | Product experimentation. |
| `analytics_events` / warehouse export | Deeper product analytics. |

Schema principles going forward:

- Production schema should be Alembic-only.
- Use JSONB for structured queryable data.
- Store prompt/model/provider metadata with AI-created artifacts.
- Add indexes with each new FK/query path, not after slow queries appear.
- Prefer append-only run/history tables for AI review/generation over overwriting single status blobs.

## 9. Technical Decision Log

| Decision | Current choice | Why | Revisit when |
| --- | --- | --- | --- |
| Backend framework | FastAPI | Good fit for API-heavy Python app with OpenAPI and DI. | If monolith moves to Django-style admin/ORM needs. |
| Frontend framework | Next.js App Router | Rich product UI, standalone production build, routing conventions. | If app becomes pure SPA and Next complexity stops helping. |
| Primary database | PostgreSQL | Relational integrity, JSON, extensions, production maturity. | Unlikely. |
| Vector search | pgvector in Postgres | Keeps MVP simple; no separate vector DB. | Corpus or retrieval latency outgrows Postgres. |
| Durable workflows | DBOS | Generation is long-running and must survive crashes. | If worker ecosystem needs Temporal/Celery breadth. |
| Cache/backplane | Redis | LLM cache and WebSocket pub/sub. | If message volume requires dedicated broker. |
| LLM abstraction | Custom `llm_service` | Provider failover, caching, cooldowns, structured prompt logic. | When OpenAI-compatible provider standardization becomes enough. |
| Lesson tutor | LangChain LCEL | Quick streaming lesson-grounded chain. | If safety/audit consistency requires Lucy path unification. |
| AI provider priority | Code currently Groq -> NVIDIA -> Gemini -> HF | Groq has been more reliable under current constraints. | Update docs/config comments to match. |
| Exercise generation | MCQ-only for new lessons | Reliable answer validation and simpler learner UX. | After MCQ quality gate and deterministic challenge checks mature. |
| Code execution | Remote Wandbox/Piston | Avoid executing learner code on app host. | If reliability/cost requires self-hosted sandbox. |
| Auth token storage | `localStorage` | Simple frontend implementation. | Before public production; consider HttpOnly cookies. |
| Schema migrations | Alembic + currently `create_all` startup | Practical during early dev. | Now; production should be Alembic-only. |
| Content review | Planned advisory review runs | Human stays in loop; avoids auto-applying AI suggestions. | If review signal becomes trusted enough for stricter gates. |
| Taxonomy | Planned lookup-first table + LLM fallback | Avoids LLM cost for known classification. | If taxonomy needs deeper hierarchy. |
| No LangGraph yet | Simpler direct workflows | Current AI flows are understandable without graph orchestration. | Phase 2/3 multi-step review agents or curriculum-level workflows. |
| No billing yet | Deferred | Reliability/content quality matters more now. | After Phase 1 production polish. |
| No multi-tenancy yet | Deferred | Current product needs single-instance polish. | Phase 3 SaaS expansion. |

## 10. Testing and CI Status

### Backend Tests Present

| Area | Test files |
| --- | --- |
| Auth/users/profile | `test_auth.py`, `test_users.py`, `test_profile_email_change.py` |
| Lucy | `test_chat.py`, `test_lucy_data_rights.py`, `test_lucy_error_correction.py`, `test_lucy_grounding.py`, `test_lucy_personality.py`, `test_lucy_safety_logging.py` |
| Generation/content | `test_generation_integration.py`, `test_curriculum_generation.py`, `test_exercise_planner.py`, `test_content_deletion.py`, `test_pool_format.py` |
| Progress/social/engagement | `test_progress_integration.py`, `test_social_notifications.py`, `test_people_browse.py`, `test_engagement.py` |
| Messaging | `test_messaging.py` |
| Admin users | `test_admin_users_presence.py` |

### CI Defined

`.github/workflows/ci.yml` currently defines:

- Backend pytest run with `uv run python -m pytest -q`.
- Postgres/pgvector service for migration drift checks.
- Migration drift check via `scripts/check_migration_drift.sh`.
- Frontend `npm run lint --if-present`.
- Frontend `npm run build`.
- Docker image build/push to GHCR on push to `main`.

### Testing Gaps

| Gap | Risk | Recommendation |
| --- | --- | --- |
| Frontend e2e tests absent | UI regressions in admin/learner flows. | Add Playwright smoke suite. |
| PWA/push manual matrix absent | Device/browser surprises. | Test Chrome/Edge/Safari mobile/desktop. |
| AI quality tests limited | Prompt changes can regress silently. | Add golden-structure tests and review-run metrics. |
| Production deploy verification unclear | CI may pass while deployment breaks. | Add post-deploy health/readiness checks. |
| Load/concurrency tests absent | Messaging/generation race issues may hide. | Add small multi-user WebSocket and generation queue tests. |

## 11. Next 10 Engineering Tasks

1. Implement deterministic lesson validators from the AI Review plan.
2. Add `LessonReviewRun` model/migration and `GenerationRun.review_status`.
3. Add `llm_service.review_lesson` with prompt/provider/version metadata.
4. Add admin review-run endpoints and `LessonQualityPanel`.
5. Add taxonomy table, seed file, lookup-first service, and classify endpoint.
6. Wire taxonomy check into create-Technology UI.
7. Run and document a local backup restore drill.
8. Remove or quarantine local key files and update ignore/secrets guidance.
9. Add Redis-backed rate limiting for auth and generation endpoints.
10. Add Playwright smoke tests for login, admin generate/publish, learner lesson, Lucy, and messaging.

## 12. Current Sprint Recommendation

### Sprint 1: AI Review + Taxonomy

Goal: make generated content trustworthy enough for an admin workflow.

Deliverables:

- Deterministic validators.
- Independent AI review run.
- Review run history and quality badge.
- Admin review panel.
- Taxonomy lookup-first classifier.
- Technology creation warning/nest-as-framework action.

Definition of done:

- New migrations apply cleanly.
- Backend tests cover validators, review storage, taxonomy lookup, and classify fallback behavior.
- Admin can see latest review and prior review history.
- `generate-all` skips review by default; single lesson generation can run review.

### Sprint 2: Production Hardening

Goal: make the app safe to run for real users.

Deliverables:

- Alembic-only production schema path.
- Backup schedule and restore proof.
- Structured logs/request IDs.
- Basic metrics and alerts.
- Targeted auth/generation rate limits.
- Secrets cleanup.
- CI green verification on current branch.

### Sprint 3: Content Quality Workflow

Goal: turn review signals into editorial operations.

Deliverables:

- Publish checklist.
- Admin audit log.
- Prompt/model metadata on generation runs.
- Review metrics in analytics.
- Lesson version history design.

### Sprint 4: Learner Polish

Goal: improve learner trust and usability.

Deliverables:

- Better search/ranking.
- Lesson UI polish and performance pass.
- PWA/push validation.
- Recommendation-lite based on progress/review queue.

## 13. Management Summary

Praxis924 is no longer just an AI lesson generator. It is becoming an AI Curriculum Operating System: curriculum generation, RAG, lesson generation, Lucy, tutor, roadmap, mock interview, challenges, progress, messaging, social, PWA, analytics, and admin workflows are all present.

The next stage is not more surface area. The next stage is professional reliability:

- Know when the system breaks.
- Know whether generated content is good.
- Know which AI prompt/model produced which artifact.
- Know that data can be restored.
- Know that migrations are controlled.
- Know that the core flows do not regress.

The most important product bet is the admin-to-publish loop. If that loop feels trustworthy, Praxis924 has a strong foundation. If it feels unpredictable, every learner-facing feature downstream inherits that uncertainty.

