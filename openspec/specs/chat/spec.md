# AI Teacher Chat Specification

## Purpose
The AI Teacher chat ("Lucy") lets an authenticated learner hold a persistent, multi-turn conversation with an LLM-backed tutor configured by a chosen `role` (persona, e.g. "General Tutor" or "<Technology> Developer"). Each conversation is a `ChatSession` owning an ordered list of `ChatMessage` rows; user prompts and AI replies are persisted so history survives reloads. Replies can be requested either as a single blocking response or streamed token-by-token over Server-Sent Events. A session can optionally be scoped to a technology/framework/lesson so replies are grounded in that curriculum content (see the "Optional curriculum grounding scope" requirement below); automatic personality/style selection and exercise-attempt error-correction are documented in the separate `lucy-personality` and `lucy-error-correction` specs. This spec documents the general session-based AI Teacher chat only (the lesson-anchored tutor drawer is a separate spec).

## Requirements

### Requirement: Create and list chat sessions
The system SHALL let an authenticated user create a new chat session with a `role` (1–100 chars) via `POST /chat/sessions`, persisting a row in `chat_sessions` owned by that user, and SHALL let the user list their own sessions via `GET /chat/sessions` and fetch a single session with its messages via `GET /chat/sessions/{session_id}`.

#### Scenario: Start a new session
- **GIVEN** an authenticated user
- **WHEN** they `POST /chat/sessions` with `{ "role": "Python Developer" }`
- **THEN** a `chat_sessions` row is created with `user_id` set to the caller and the given `role`, and the created session is returned with HTTP 201

#### Scenario: List own sessions
- **GIVEN** an authenticated user who owns one or more sessions
- **WHEN** they `GET /chat/sessions`
- **THEN** the response lists only their sessions, each including its `messages` (eager-loaded to avoid N+1)

### Requirement: Persist conversation messages
The system SHALL store every user prompt and AI reply as a `ChatMessage` row in `chat_messages` linked to its session, with `sender` set to `"user"` or `"ai"`, a `created_at` timestamp, and (for AI replies) additive metadata recording which response style was used, which curriculum grounding source (if any) was applied, and which `exercise_attempt_id` (if any) the message was grounded in — so that a session's ordered dialog history, including Lucy's style/grounding decisions, can be retrieved and replayed.

#### Scenario: History returned with session
- **GIVEN** a session that already contains prior user and AI messages
- **WHEN** the user fetches `GET /chat/sessions/{session_id}`
- **THEN** the response includes the session's `messages` ordered by creation time, each with `sender`, `content`, and (for AI messages) the style used and any grounding metadata

#### Scenario: Deleting a session removes its messages
- **GIVEN** a session owned by the user
- **WHEN** they `DELETE /chat/sessions/{session_id}`
- **THEN** the session and all of its `chat_messages` rows are removed and HTTP 204 is returned

#### Scenario: Existing clients unaffected by new fields
- **GIVEN** a client that only reads the previously-existing message fields (`id`, `sender`, `content`, `created_at`)
- **WHEN** it receives a message response containing the new additive fields
- **THEN** the previously-existing fields are unchanged in name, type, and meaning

### Requirement: Send a message and receive an AI reply
The system SHALL accept a prompt via `POST /chat/sessions/{session_id}/message`, persist the user message, invoke the LLM with the session's role system prompt plus prior history, persist the AI reply, and return it. The user and AI turns SHALL be committed atomically so that an LLM failure rolls back the user turn and no partial turn is persisted.

#### Scenario: Successful reply
- **GIVEN** an authenticated owner of a session
- **WHEN** they `POST /chat/sessions/{session_id}/message` with a non-empty `content`
- **THEN** the user message is flushed, the LLM is called with the role system prompt and prior history, and a new `ai` message is committed and returned

#### Scenario: LLM unavailable
- **GIVEN** the LLM call raises an error mid-request
- **WHEN** the message is being processed
- **THEN** the transaction is rolled back (the user turn is not persisted) and the endpoint responds with HTTP 503

### Requirement: Stream the AI reply token-by-token over SSE
The system SHALL expose `POST /chat/sessions/{session_id}/message/stream` which persists the user message, then returns a `text/event-stream` response emitting each generated token as a `data: {"t": "<token>"}` SSE event followed by a terminal `data: [DONE]` event, and SHALL persist the accumulated AI reply when the stream ends (including on client disconnect or mid-stream error), storing `"(no response)"` if nothing was generated.

#### Scenario: Tokens streamed then persisted
- **GIVEN** an authenticated owner of a session
- **WHEN** they `POST /chat/sessions/{session_id}/message/stream` with non-empty `content`
- **THEN** the user message is committed, tokens are emitted as `data: {"t": ...}` events ending with `data: [DONE]`, and the full accumulated reply is saved as an `ai` message

#### Scenario: Client disconnects mid-stream
- **GIVEN** a stream that is interrupted (client abort or provider error) before completion
- **WHEN** the generator terminates
- **THEN** any partially accumulated reply is still persisted as an `ai` message (or `"(no response)"` when empty), keeping the transcript consistent

### Requirement: Per-user scoping of sessions
The system SHALL scope every session operation to the authenticated caller, filtering by `user_id`, and SHALL return HTTP 404 "Chat session not found" when a session does not exist or is not owned by the caller, so that users cannot read, message, stream, or delete another user's sessions.

#### Scenario: Accessing another user's session
- **GIVEN** a session owned by a different user
- **WHEN** the caller attempts to get, message, stream, or delete it by id
- **THEN** the system responds with HTTP 404 and performs no action

#### Scenario: Listing is limited to the caller
- **GIVEN** multiple users with sessions
- **WHEN** a user lists sessions via `GET /chat/sessions`
- **THEN** only sessions whose `user_id` matches the caller are returned

### Requirement: Optional curriculum grounding scope on a session
The system SHALL let a learner optionally associate a chat session with a technology/framework (and optionally a specific lesson) at creation or via an explicit per-message override, and WHEN such a scope is present SHALL include relevant lesson section content (capped to a bounded character budget) in the system prompt used to generate that reply.

#### Scenario: Session created with a curriculum scope
- **GIVEN** an authenticated user
- **WHEN** they `POST /chat/sessions` including an optional technology/framework/lesson reference
- **THEN** the session is created with that scope recorded, and subsequent replies in that session include grounded curriculum context when generating a reply

#### Scenario: Session created without a curriculum scope behaves as before
- **GIVEN** an authenticated user
- **WHEN** they `POST /chat/sessions` with only a `role` and no curriculum reference
- **THEN** the session behaves exactly as previously specified (persona-only, ungrounded) with no regression to existing behavior

### Requirement: Message handling logic lives in a service and repository layer
The system SHALL implement chat session/message creation, retrieval, and reply generation (blocking and streaming) via a `chat_repository` (DB access) and a service layer (LLM orchestration, grounding, style selection), rather than inline in the route handler, while preserving all existing request/response contracts and behavior for `POST /chat/sessions`, `GET /chat/sessions`, `GET /chat/sessions/{session_id}`, `DELETE /chat/sessions/{session_id}`, `POST /chat/sessions/{session_id}/message`, and `POST /chat/sessions/{session_id}/message/stream`.

#### Scenario: Existing atomic-commit behavior is preserved after refactor
- **GIVEN** an authenticated owner of a session sends a message and the LLM call fails
- **WHEN** the failure occurs
- **THEN** the transaction is still rolled back and the user turn is not persisted, exactly as before the logic moved into the service/repository layer

#### Scenario: Existing disconnect-safe streaming behavior is preserved after refactor
- **GIVEN** a streaming reply is interrupted mid-stream (client abort or provider error)
- **WHEN** the generator terminates
- **THEN** the accumulated partial reply (or `"(no response)"` sentinel) is still persisted as an `ai` message, exactly as before the logic moved into the service/repository layer
