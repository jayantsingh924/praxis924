# AI Teacher Chat — Delta

## MODIFIED Requirements

### Requirement: Stream the AI reply token-by-token over SSE
The system SHALL expose `POST /chat/sessions/{session_id}/message/stream` which persists the user message, then returns a streaming response carrying **AG-UI structured events** — typed events for message lifecycle (start / content delta / end), tool calls, state, citations, and errors — instead of the previous ad-hoc `data: {"t": "<token>"}` shape with a trailing untyped metadata event. The old `{"t": ...}` shape and the untyped trailing metadata event SHALL be retired with no dual-emit compatibility window, because the stream has exactly one in-repo consumer deployed atomically with the backend. The system SHALL persist the accumulated AI reply when the stream ends (including on client disconnect or mid-stream error), storing `"(no response)"` if nothing was generated. Failures SHALL be emitted as a typed AG-UI **error event** carrying a distinguishable state (e.g. provider unavailable vs. rate-limited) rather than being collapsed into an indistinguishable generic failure, and the stream SHALL always close cleanly.

#### Scenario: Reply streamed as typed AG-UI events then persisted
- **GIVEN** an authenticated owner of a session
- **WHEN** they `POST /chat/sessions/{session_id}/message/stream` with non-empty `content`
- **THEN** the user message is committed, the response emits AG-UI events beginning with a message-start event, followed by content-delta events carrying the generated text, and terminated by a message-end event, and the full accumulated reply is saved as an `ai` message

#### Scenario: Old untyped token shape is no longer emitted
- **GIVEN** a streamed Lucy turn
- **WHEN** the emitted events are inspected
- **THEN** no `data: {"t": "<token>"}` event and no untyped trailing metadata event are emitted; every emitted event carries an AG-UI event type

#### Scenario: Client disconnects mid-stream
- **GIVEN** a stream that is interrupted (client abort or provider error) before completion
- **WHEN** the generator terminates
- **THEN** any partially accumulated reply is still persisted as an `ai` message (or `"(no response)"` when empty), keeping the transcript consistent

#### Scenario: Failure is surfaced as a typed error event
- **GIVEN** a streamed turn that fails (e.g. the provider chain yields nothing, or the learner is over a usage limit)
- **WHEN** the failure is detected
- **THEN** an AG-UI error event carrying a distinguishable failure state is emitted before the stream closes, so the client can render the rate-limited case differently from a crash

### Requirement: Send a message and receive an AI reply
The system SHALL accept a prompt via `POST /chat/sessions/{session_id}/message`, persist the user message, invoke the LLM with the session's role system prompt plus a **bounded** view of prior history, persist the AI reply, and return it. The replayed history SHALL be bounded by a **token budget** (not a message count), and SHALL NOT re-send the session's entire transcript. Turns that fall outside the budgeted window SHALL be represented by the session's persisted running summary (see "Overflowed history collapses into a stable persisted summary"). The user and AI turns SHALL be committed atomically so that an LLM failure rolls back the user turn and no partial turn is persisted.

#### Scenario: Successful reply
- **GIVEN** an authenticated owner of a session
- **WHEN** they `POST /chat/sessions/{session_id}/message` with a non-empty `content`
- **THEN** the user message is flushed, the LLM is called with the role system prompt and the budgeted history view, and a new `ai` message is committed and returned

#### Scenario: Long session does not re-send the whole transcript
- **GIVEN** a session whose accumulated transcript exceeds the configured token budget
- **WHEN** the learner sends another message
- **THEN** the prompt contains only the turns that fit the token budget plus the session's persisted summary of the overflow, and the full transcript is NOT re-sent

#### Scenario: One oversized turn is bounded by tokens, not by count
- **GIVEN** a session containing a single very large turn (e.g. a long pasted code block) that alone exceeds the token budget
- **WHEN** the next reply is generated
- **THEN** the window is computed from the token budget so the oversized turn cannot blow the prompt budget, rather than from a fixed number of messages

#### Scenario: LLM unavailable
- **GIVEN** the LLM call raises an error mid-request
- **WHEN** the message is being processed
- **THEN** the transaction is rolled back (the user turn is not persisted) and the endpoint responds with HTTP 503

### Requirement: Optional curriculum grounding scope on a session
The system SHALL let a learner optionally associate a chat session with a technology/framework (and optionally a specific lesson) at creation or via an explicit per-message override, and WHEN such a scope is present SHALL include relevant lesson section content (capped to a bounded character budget) in the system prompt used to generate that reply. WHEN no lesson scope is supplied, the system SHALL infer the learner's current lesson from their `LessonProgress` rather than answering ungrounded. The grounding step SHALL additionally return the material it folded in as **structured, navigable references** (at minimum a stable content id, a human-readable title, and a deep link to the lesson), emitted on a typed AG-UI citation event rather than being resolved to a label and discarded. The references SHALL be derived deterministically from the resolved grounding source; the model SHALL NOT be asked to author citations, since the grounding instruction explicitly tells it not to mention that context was provided and LLM-authored references invite hallucinated sources.

#### Scenario: Session created with a curriculum scope
- **GIVEN** an authenticated user
- **WHEN** they `POST /chat/sessions` including an optional technology/framework/lesson reference
- **THEN** the session is created with that scope recorded, and subsequent replies in that session include grounded curriculum context when generating a reply

#### Scenario: Session created without a curriculum scope behaves as before
- **GIVEN** an authenticated user
- **WHEN** they `POST /chat/sessions` with only a `role` and no curriculum reference
- **THEN** the session behaves exactly as previously specified (persona-only, ungrounded) with no regression to existing behavior

#### Scenario: Grounded reply returns navigable references
- **GIVEN** a reply grounded in a lesson's section content
- **WHEN** the reply is streamed
- **THEN** a typed citation event is emitted carrying the grounding source's content id, title, and deep link, and the client renders it as a clickable reference the learner can follow to that lesson

#### Scenario: Citations are not authored by the model
- **GIVEN** a grounded reply
- **WHEN** the citation references are assembled
- **THEN** they are taken from the grounding step's own resolved source records, and the model is not prompted to emit citations in its answer text

#### Scenario: Current lesson inferred when the session is unscoped
- **GIVEN** a learner with `LessonProgress` indicating a lesson currently in progress, messaging Lucy in a session with no `lesson_id`
- **WHEN** grounding is resolved for the turn
- **THEN** the system infers that lesson as the grounding scope and its references are returned like an explicitly scoped session's

## ADDED Requirements

### Requirement: Overflowed history collapses into a stable persisted summary
The system SHALL maintain, per `ChatSession`, a running summary of the conversation turns that have fallen outside the token-budgeted history window. The summary SHALL be generated **only when the window overflows**, SHALL be persisted on the session, and SHALL NOT be regenerated on every turn — because `LLMService` keys its Redis response cache on `sha256(messages)`, so a summary whose text changes per turn would make every cache lookup miss. For a given conversation prefix the summary SHALL be stable (byte-identical) across turns until the window overflows again.

#### Scenario: Summary produced on overflow and reused
- **GIVEN** a session whose history first exceeds the token budget
- **WHEN** the overflowing turns are collapsed
- **THEN** a summary is generated once, persisted on the `ChatSession`, and included in the prompt for subsequent turns without being regenerated

#### Scenario: Stable summary keeps the LLM response cache effective
- **GIVEN** two turns whose conversation prefix and budgeted window are identical
- **WHEN** the prompt messages are assembled for each
- **THEN** the summary text is byte-identical between them, so `sha256(messages)` matches and the Redis LLM response cache can hit

#### Scenario: Short session carries no summary
- **GIVEN** a session whose whole transcript fits inside the token budget
- **WHEN** a reply is generated
- **THEN** no summary is generated or persisted, and the full (in-budget) history is replayed as before
