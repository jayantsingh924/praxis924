# AI Teacher Chat Specification

## Purpose
The AI Teacher chat lets an authenticated learner hold a persistent, multi-turn conversation with an LLM-backed tutor configured by a chosen `role` (persona, e.g. "General Tutor" or "<Technology> Developer"). Each conversation is a `ChatSession` owning an ordered list of `ChatMessage` rows; user prompts and AI replies are persisted so history survives reloads. Replies can be requested either as a single blocking response or streamed token-by-token over Server-Sent Events. This spec documents the general session-based AI Teacher chat only (the lesson-anchored tutor is a separate spec).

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
The system SHALL store every user prompt and AI reply as a `ChatMessage` row in `chat_messages` linked to its session, with `sender` set to `"user"` or `"ai"` and a `created_at` timestamp, so that a session's ordered dialog history can be retrieved and replayed.

#### Scenario: History returned with session
- **GIVEN** a session that already contains prior user and AI messages
- **WHEN** the user fetches `GET /chat/sessions/{session_id}`
- **THEN** the response includes the session's `messages` ordered by creation time, each with `sender` and `content`

#### Scenario: Deleting a session removes its messages
- **GIVEN** a session owned by the user
- **WHEN** they `DELETE /chat/sessions/{session_id}`
- **THEN** the session and all of its `chat_messages` rows are removed and HTTP 204 is returned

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
