## ADDED Requirements

### Requirement: Guardrail check before a reply is returned
The system SHALL run a safety check on Lucy's fully-generated reply before it is persisted and returned to the learner, and SHALL replace or block replies that match unsafe categories (e.g. self-harm encouragement, harassment, direct exam/academic-integrity cheating requests phrased as "just give me the answer with no explanation") with a safe fallback response instead of the original content.

#### Scenario: Reply passes the safety check
- **GIVEN** Lucy generates a reply with no unsafe content
- **WHEN** the safety check runs
- **THEN** the original reply is persisted and returned unchanged

#### Scenario: Reply is flagged by the safety check
- **GIVEN** Lucy generates a reply matching an unsafe category
- **WHEN** the safety check runs
- **THEN** a safe fallback response is persisted and returned instead of the original reply, and the flagged interaction is recorded (see audit logging requirement below)

### Requirement: Append-only audit log of Lucy interactions
The system SHALL record an audit log entry for every Lucy AI turn using a flat `type` + `payload` structure (consistent with the existing notification log pattern), including at minimum the learner id, session id, whether the safety check flagged the turn, and which style was used, so interactions can be reviewed without exposing raw conversation content by default.

#### Scenario: Every turn is logged
- **GIVEN** Lucy completes an AI turn (flagged or not)
- **WHEN** the reply is persisted
- **THEN** one audit log row is created for that turn with its type, learner id, session id, style used, and flagged status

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
