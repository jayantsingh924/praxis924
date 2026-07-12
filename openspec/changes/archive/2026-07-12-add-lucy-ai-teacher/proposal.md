## Why

Learners on Praxis924 can currently only *read* static content (lesson sections, quizzes) or talk to a persona-flavored but curriculum-blind AI Teacher chat (`ChatSession`/`ChatMessage`, `POST /chat/sessions/{id}/message[/stream]`). When a learner gets stuck, makes a mistake on an exercise, or gets discouraged, there is nobody to ask who actually knows what they're studying, what they got wrong, or how they're feeling. "Lucy" turns the existing AI Teacher chat into a named, curriculum-aware personal tutor: she grounds answers in the learner's actual technology/lesson content, explains exercise mistakes precisely (not just "wrong"), and adapts her tone/style automatically to the learner's background and emotional state — with the safety, audit, and GDPR handling a persistent AI-conversation feature needs before it can carry real learner data at scale.

## What Changes

- Rename/extend the existing AI Teacher chat surface into "Lucy": same `ChatSession`/`ChatMessage` tables and `/chat/sessions/*` routes remain the transport, but message handling moves from inline route logic into a new `lucy_service` (context assembly) + `chat_repository` (DB access), matching the rest of the codebase's thin-router → service → repository convention.
- Add automatic personality/style selection: 4 styles (tech-grad "rule-then-example", default "example-then-rule", "topper" Socratic counter-question, "motivator" for detected stress/frustration) chosen per-turn from learner signals (declared background + lightweight sentiment/frustration detection on the incoming message), not a manual toggle.
- Ground Lucy's answers in curriculum: when a session (or message) is linked to a `Technology`/`Framework`/lesson, Lucy's system prompt includes the relevant lesson section content (reusing the tutor's context-capping approach, not its LangChain chain).
- Add error-correction: when a learner references (or Lucy detects a link to) a recent wrong `ExerciseAttempt`, Lucy's reply is grounded in the exercise's question/correct answer/solution and explicitly states what was wrong and how to fix it, rather than general chat.
- Add safety + audit logging: a moderation/guardrail pass on outgoing/incoming content and an append-only interaction log (reusing the flat `type`+`payload` pattern from the notification system) for support/abuse investigation.
- Add GDPR self-service: authenticated endpoints for a learner to export all their Lucy chat data (sessions + messages + interaction logs) as a downloadable JSON, and to permanently delete it independent of deleting their whole account.
- Polish the frontend: keep the existing `/chat` page and `streamPost`/SSE contract, but surface Lucy's active style, curriculum grounding context, and export/delete-my-data actions in the UI.
- **BREAKING**: none of the existing `/chat/sessions/*` request/response shapes change in an incompatible way — new fields are additive (e.g. optional style/grounding metadata on `ChatMessageOut`).

## Capabilities

### New Capabilities
- `lucy-personality`: automatic style selection (tech-grad / default / topper-socratic / motivator) applied to Lucy's replies based on learner background and detected stress/frustration.
- `lucy-error-correction`: detecting a learner's recent wrong exercise attempt and generating a targeted "here's what's wrong, here's how to fix it" explanation grounded in that exercise.
- `lucy-safety-logging`: guardrail/moderation checks on Lucy conversations plus an append-only audit log of flagged or notable interactions.
- `lucy-data-rights`: learner-facing export and permanent deletion of their own Lucy chat data (sessions, messages, audit log entries), independent of full account deletion.

### Modified Capabilities
- `chat`: the AI Teacher chat gains curriculum grounding (optional technology/lesson linkage per session or message), moves message-handling logic out of the route and into a `lucy_service`/`chat_repository`, and its message schemas gain additive metadata (selected style, grounding source, linked exercise attempt) — existing create/list/get/delete/message/stream behavior is preserved.

## Impact

- Backend: `backend/app/models/chat.py` (add nullable grounding/style columns — Alembic migration required since these are ALTERs, not new tables), new `backend/app/repositories/chat_repository.py`, new `backend/app/services/lucy_service.py` (replaces inline logic in `backend/app/api/v1/chat.py`), new `backend/app/models/chat_audit_log.py` (or extend `notification`-style flat log; new table, no migration needed), new schemas in `backend/app/schemas/chat.py`, new routes for data export/delete under `/chat` or `/users/me/lucy-data`.
- Reads from existing `backend/app/models/content.py` (Technology/Framework/ContentItem/lesson sections) and `backend/app/models/progress.py` (`ExerciseAttempt`, `Exercise`) for grounding and error-correction — read-only, no changes to those models.
- Continues to route all LLM calls through `backend/app/services/llm_service.py` (`build_chat_messages`, `stream_chat`, `chat_response`) — no new provider integration.
- Frontend: `frontend/src/app/(dashboard)/chat/page.tsx`, `frontend/src/services/chat-service.ts` (additive fields + new export/delete calls), reuses `frontend/src/services/stream.ts` unchanged.
- No changes to the separate lesson-tutor path (`tutor_chain.py`, `lc_setup.py`, `lesson-tutor.tsx`) — Lucy and the embedded lesson-tutor drawer remain distinct surfaces.
