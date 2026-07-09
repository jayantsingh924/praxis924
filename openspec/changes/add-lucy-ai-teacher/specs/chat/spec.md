## ADDED Requirements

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

## MODIFIED Requirements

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
