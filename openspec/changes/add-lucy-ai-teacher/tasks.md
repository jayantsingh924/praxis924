## 1. Step 1 — Basic chatbox (refactor onto service/repository, no new behavior)

- [ ] 1.1 Write regression tests for the current `chat.py` behavior (create/list/get/delete session, blocking message, streaming message, LLM-failure rollback, disconnect-safe persistence) covering every scenario already in `openspec/specs/chat/spec.md`, so the refactor below can be verified against them.
- [ ] 1.2 Create `backend/app/repositories/chat_repository.py` (mirroring `content_repository.py`'s `db`-param-per-method style): `create_session`, `list_sessions_for_user`, `get_session_for_user`, `delete_session`, `add_message`, `list_messages`.
- [ ] 1.3 Create `backend/app/services/lucy_service.py` and move the LLM-orchestration logic (build history, resolve system prompt, call `llm_service.build_chat_messages`/`chat_response`/`stream_chat`, commit/rollback semantics, disconnect-safe persistence in streaming) out of `backend/app/api/v1/chat.py` into it, calling into `chat_repository` for all DB access.
- [ ] 1.4 Rewrite `backend/app/api/v1/chat.py` route handlers to be thin: auth → call `lucy_service`/`chat_repository` → return/stream response.
- [ ] 1.5 Run the tests from 1.1 against the refactored code; fix any behavioral drift until they pass unchanged.

## 2. Step 2 — Chat history persistence hardening

- [ ] 2.1 Confirm/verify `ChatMessage` ordering and eager-loading (`selectinload`) still work correctly through the new repository methods for `GET /chat/sessions` and `GET /chat/sessions/{id}`.
- [ ] 2.2 Add any missing indexes needed for history retrieval at scale (e.g. `chat_messages(session_id, created_at)`) if not already present.

## 3. Step 3 — Personality/style switching

- [ ] 3.1 Resolve the design's open question: locate or add the learner-background signal (check `User`/profile model for an existing tech/business field; if none exists, add a nullable `User.background` enum column via Alembic migration).
- [ ] 3.2 Add a nullable `topper_socratic` opt-in preference field (on `User` or `ChatSession`, per design decision #3) via Alembic migration if it doesn't already have a home.
- [ ] 3.3 Add nullable columns `ChatSession.style_hint`, `ChatMessage.style_used` via Alembic migration (`alembic revision --autogenerate` + review + `alembic upgrade head`).
- [ ] 3.4 Implement `select_style(background, topper_opt_in, message_text, recent_attempts) -> Style` in `lucy_service.py` as a pure function: stress/frustration heuristic first (overrides everything → `motivator`), else `topper_socratic` if opted in, else `tech_grad` if background is technical, else `default`.
- [ ] 3.5 Add a style→system-prompt-fragment mapping (new module or extend `backend/app/prompts/chat_templates.py`) analogous to `CHAT_ROLE_SYSTEM_PROMPTS`, one fragment per style with its rule-first/example-first/counter-question/encouraging instruction.
- [ ] 3.6 Wire `lucy_service` to call `select_style(...)` before building the system prompt, concatenate the style fragment with the existing persona/role prompt, and persist `style_used` on the saved `ChatMessage`.
- [ ] 3.7 Write tests for each of the 5 scenarios in `specs/lucy-personality/spec.md` (tech-grad, default, topper, stress-override, ambiguous-default).

## 4. Step 4 — Curriculum connection (grounding)

- [ ] 4.1 Add nullable `ChatSession.technology_id`/`framework_id`/lesson-reference FK columns (and an optional per-message override field on `ChatMessageCreate`) via Alembic migration.
- [ ] 4.2 Extend `ChatSessionCreate` schema to accept an optional curriculum scope; extend `ChatMessageCreate` to accept an optional per-message grounding override.
- [ ] 4.3 Implement `build_grounding_context(session, override=None)` in `lucy_service.py`: resolve the relevant `ContentItem.sections` for the scoped technology/framework/lesson, concatenate ordered by `order_index`, cap at a `_LUCY_MAX_CONTEXT_CHARS` constant (~3000, matching the tutor's cap).
- [ ] 4.4 Fold the grounding context into the system prompt (with an explicit "answer using the curriculum context below" instruction, modeled on the tutor's grounding instruction) alongside the style fragment and persona prompt.
- [ ] 4.5 Persist `grounding_source` metadata on the saved `ChatMessage` (nullable column, part of the same migration as 4.1) recording what was used for grounding, if anything.
- [ ] 4.6 Write tests for `specs/chat/spec.md`'s new "Optional curriculum grounding scope on a session" requirement (scoped session grounds replies; unscoped session behaves exactly as before — explicit regression check).

## 5. Step 5 — Error-correction logic

- [ ] 5.1 Add nullable `ChatMessage.exercise_attempt_id` FK column via the same migration batch as step 4 (or a follow-up migration).
- [ ] 5.2 Extend `ChatMessageCreate` schema to accept an optional `exercise_attempt_id`.
- [ ] 5.3 Implement `build_error_correction_context(exercise_attempt_id, caller_user_id)` in `lucy_service.py`: load the `ExerciseAttempt` scoped to `caller_user_id` (404/ignore if not owned — do not leak cross-learner data), join to `Exercise` for `question`/`options`/`answer`/`solution`, and produce a grounding fragment describing the submitted vs. correct answer.
- [ ] 5.4 Wire this into the same prompt-assembly path as curriculum grounding (explicit `exercise_attempt_id` takes precedence when present) and persist it via `grounding_source`/`exercise_attempt_id` on the saved message.
- [ ] 5.5 Write tests for all `specs/lucy-error-correction/spec.md` scenarios (owned wrong attempt grounds correction; attempt owned by another learner is ignored; correct attempt referenced doesn't get "correction" framing; free-text mention without an id does not trigger attempt lookup).

## 6. Step 6 — Safety + logging

- [ ] 6.1 Create `backend/app/models/chat_audit_log.py`: flat `type` (String) + `payload` (JSON/JSONB via `.with_variant`, matching `notification.py`'s pattern) + `user_id` FK + `created_at` (indexed); import it in `main.py` so `create_all` picks it up (no migration needed — new table).
- [ ] 6.2 Create `backend/app/repositories/chat_audit_log_repository.py` with a single-purpose `create(...)` method, modeled on `notification_repository.create`.
- [ ] 6.3 Implement a guardrail check function in `lucy_service.py` (keyword/heuristic + system-prompt-instruction combination per design decision #6) covering self-harm, harassment, and direct-cheating-request categories; on a match, substitute a safe fallback reply.
- [ ] 6.4 Wire the guardrail check to run on the fully-accumulated reply (both blocking and streaming paths) before final persistence, exactly at the point where "(no response)" sentinel logic already exists for streaming.
- [ ] 6.5 Wire an audit log write (via `chat_audit_log_repository.create`) after every completed AI turn, recording `user_id`, `session_id`, `style_used`, and whether the safety check flagged the turn.
- [ ] 6.6 Write tests for all `specs/lucy-safety-logging/spec.md` scenarios (pass-through, flagged substitution, every-turn logging, flagged entries distinguishable, no update path exists).

## 7. Step 7 — GDPR: export + delete

- [ ] 7.1 Add `export_lucy_data(user_id)` to `chat_repository.py` (+ audit log repository) returning all `ChatSession`/`ChatMessage`/`chat_audit_log` rows for that user as plain dicts.
- [ ] 7.2 Add `delete_lucy_data(user_id)` to the same repositories: delete the user's `ChatSession` rows (cascades to `ChatMessage` via existing `ondelete="CASCADE"`) and explicitly delete their `chat_audit_log` rows.
- [ ] 7.3 Add `GET /chat/me/export` route (auth: `get_current_user`) returning the JSON export as a downloadable response.
- [ ] 7.4 Add `DELETE /chat/me/data` route (auth: `get_current_user`) performing the deletion and returning HTTP 204.
- [ ] 7.5 Write tests for all `specs/lucy-data-rights/spec.md` scenarios (export with history, export with no history, delete removes only own data, delete doesn't affect other learners, unauthenticated requests rejected).

## 8. Step 8 — Streaming polish + frontend UI

- [ ] 8.1 Extend `ChatMessageOut` schema with the new additive fields (`style_used`, `grounding_source`, `exercise_attempt_id`) so the frontend can read them without breaking existing consumers.
- [ ] 8.2 Extend the `/message/stream` SSE payload to include the selected style once known (either as a trailing metadata event before `[DONE]`, or as a field alongside the final persisted message fetched after stream completion) — decide the exact framing per design decision #8, keeping `{"t": ...}` token events unchanged.
- [ ] 8.3 Update `frontend/src/services/chat-service.ts`: add types for the new fields, add `exportLucyData()` and `deleteLucyData()` calls, add optional curriculum-scope/exercise-attempt params to `createSession`/`sendMessage`.
- [ ] 8.4 Update `frontend/src/app/(dashboard)/chat/page.tsx`: surface the active style (e.g. a small "Lucy is in encouraging mode" indicator) next to AI messages, and add an "Export my data" / "Delete my Lucy data" action (with a confirmation step for delete, given it's a destructive, irreversible action).
- [ ] 8.5 If applicable, add an entry point from the exercise-result UI ("Ask Lucy about this") that opens/creates a Lucy session pre-populated with the relevant `exercise_attempt_id`.
- [ ] 8.6 Manually verify end-to-end in the browser: ask a question in each of the 4 styles (switching background/opt-in/stress signals), verify curriculum grounding on a scoped session, trigger error-correction from a wrong exercise attempt, trigger the safety fallback, and exercise export/delete.

## 9. Final verification

- [ ] 9.1 Run `openspec validate add-lucy-ai-teacher --strict` and fix any spec formatting issues.
- [ ] 9.2 Run backend test suite (`cd backend && uv run pytest -q`) and confirm the migration drift check passes (`scripts/check_migration_drift.sh`).
- [ ] 9.3 Rebuild and smoke-test via Docker Compose (`docker compose up -d --build backend frontend`) before considering the change ready to archive.
