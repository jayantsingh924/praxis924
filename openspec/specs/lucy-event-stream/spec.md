# Lucy Event Stream Specification

## Purpose
Lucy's streaming endpoint emits a structured AG-UI event stream in which every event carries an explicit type — the assistant message lifecycle (start, content delta, end), structured references, an error state, and a terminal completion signal — replacing the previous untyped `data: {"t": token}` chunks and trailing ad-hoc metadata object. Failures arrive as typed error events carrying a machine-readable code, so a client can tell a usage-limit refusal apart from a provider outage and a generic crash. Text already produced survives a broken stream (it is persisted as the assistant turn with an audit-log entry), and grounding provenance is emitted as a structured, navigable reference event rather than a free-text label.

## Requirements

### Requirement: Lucy streams typed AG-UI events
Lucy's streaming endpoint SHALL emit a structured AG-UI event stream. Each event MUST carry an
explicit type. The stream MUST express, at minimum: the assistant message lifecycle (start,
content delta, end), structured references, an error state, and a terminal completion signal.
The previous untyped shape — `data: {"t": token}` chunks followed by one ad-hoc metadata object —
SHALL NOT be emitted.

#### Scenario: A normal reply streams as typed lifecycle events
- **WHEN** a learner sends a message to the streaming endpoint and the provider returns text
- **THEN** the client receives a message-start event, one or more typed content-delta events
  carrying the reply text, and a message-end event, followed by a terminal completion event
- **AND** every event carries an explicit type field

#### Scenario: The legacy token shape is gone
- **WHEN** any event is emitted on the streaming endpoint
- **THEN** it MUST NOT be a bare `{"t": ...}` object
- **AND** reply text MUST be carried only by typed content-delta events

### Requirement: Errors are typed events, not stream failures
A failure during a turn SHALL be delivered as a typed error event on the stream, carrying a
machine-readable code the client can branch on. The client MUST be able to distinguish a
rate-limit/quota refusal from a provider failure and from a generic crash. Discarding the cause
and collapsing every failure into one generic client-side message SHALL NOT be acceptable.

#### Scenario: A daily-limit refusal is distinguishable
- **WHEN** a learner has exhausted their daily usage limit and sends a message
- **THEN** the stream emits a typed error event whose code identifies the refusal as a usage limit
- **AND** the client renders a limit-specific state rather than a generic "couldn't respond" message

#### Scenario: A provider outage is distinguishable from a limit
- **WHEN** every configured LLM provider fails for a turn
- **THEN** the stream emits a typed error event whose code identifies a provider failure
- **AND** that code differs from the usage-limit code

### Requirement: Partial replies survive a broken stream
Text already produced SHALL still be persisted as the assistant turn when a stream ends early —
client disconnect, provider error mid-stream, or a turn ending at its call budget — and the
audit-log entry for that turn MUST still be written.

#### Scenario: Client disconnects mid-reply
- **WHEN** the learner closes the page while Lucy is still streaming
- **THEN** the text produced so far is persisted as the assistant message
- **AND** an audit-log entry for the turn exists

### Requirement: The event stream carries structured references
When a turn is grounded in curriculum content, the stream SHALL emit the grounding provenance as a
structured reference event containing the referenced item's identifier and title, sufficient for
the client to build a navigable link. A free-text label alone SHALL NOT satisfy this requirement.

#### Scenario: A lesson-grounded reply emits a navigable reference
- **WHEN** Lucy answers a turn grounded in a specific lesson
- **THEN** the stream emits a reference event carrying that lesson's id and title
- **AND** the client can construct a link to that lesson from the event alone
