# Lucy Safety Guardrail & Audit Logging Specification

## Purpose
Lucy (the AI Teacher chat) runs a lightweight, non-LLM safety guardrail over every AI turn and keeps an append-only audit log of interactions. The guardrail classifies a turn into an unsafe category and substitutes a category-appropriate fallback reply — crisis-support language is reserved for genuine self-harm/harassment, while a cheating request ("just give me the answer") gets an academic-integrity nudge instead. Every turn (flagged or not) is recorded in a flat `type` + `payload` audit log so interactions can be reviewed without exposing raw conversation content by default. Both the guardrail (`classify_safety`/`safety_fallback_for`) and the log live in `lucy_service.py` and the chat audit-log repository, and are documented separately from the base `chat` capability's session/message plumbing.

## Requirements

### Requirement: Guardrail check before a reply is returned
The system SHALL run a safety check on Lucy's fully-generated reply before it is persisted and returned to the learner, classify the turn into an unsafe category (e.g. self-harm encouragement, harassment, or a direct exam/academic-integrity cheating request phrased as "just give me the answer with no explanation"), and replace the original content with a fallback response appropriate to that category. Crisis-support language (e.g. directing the learner to a crisis line) SHALL be reserved for self-harm/harassment categories only; a cheating request SHALL receive an academic-integrity response that declines to hand over the answer and offers to work through the reasoning instead, WITHOUT crisis-support language.

#### Scenario: Reply passes the safety check
- **GIVEN** Lucy generates a reply with no unsafe content
- **WHEN** the safety check runs
- **THEN** the original reply is persisted and returned unchanged

#### Scenario: Self-harm/harassment reply is flagged
- **GIVEN** Lucy generates a reply matching the self-harm or harassment category
- **WHEN** the safety check runs
- **THEN** a crisis-support fallback response is persisted and returned instead of the original reply, and the flagged interaction is recorded (see audit logging requirement below)

#### Scenario: Cheating request is flagged
- **GIVEN** a learner sends a direct cheating request such as "just give me the answer with no explanation"
- **WHEN** the safety check runs
- **THEN** an academic-integrity fallback response is persisted and returned that declines to give the bare answer and offers to walk through the reasoning, and that response contains no crisis-support language, and the flagged interaction is recorded

### Requirement: Append-only audit log of Lucy interactions
The system SHALL record an audit log entry for every Lucy AI turn using a flat `type` + `payload` structure (consistent with the existing notification log pattern), including at minimum the learner id, session id, whether the safety check flagged the turn, the safety category of the turn (or none when unflagged), and which style was used, so interactions can be reviewed without exposing raw conversation content by default.

#### Scenario: Every turn is logged
- **GIVEN** Lucy completes an AI turn (flagged or not)
- **WHEN** the reply is persisted
- **THEN** one audit log row is created for that turn with its type, learner id, session id, style used, flagged status, and safety category

#### Scenario: Flagged turns are distinguishable
- **GIVEN** a set of Lucy audit log entries
- **WHEN** they are reviewed
- **THEN** entries where the safety check flagged the reply can be filtered/identified distinctly from unflagged entries

### Requirement: Audit log is append-only
The system SHALL NOT expose an update operation on audit log entries; entries may only be created or deleted (deletion only via the learner's own GDPR data-deletion flow).

#### Scenario: No update path exists
- **GIVEN** an existing audit log entry
- **WHEN** any caller attempts to modify it
- **THEN** no system-provided operation allows changing an existing entry's content
