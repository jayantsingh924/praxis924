## ADDED Requirements

### Requirement: Lucy is callable as an MCP skill
The system SHALL expose Lucy over the Model Context Protocol so an external agentic system can ask
her a question and receive her reply. The exposed surface MUST describe its inputs and outputs so a
caller can discover how to invoke it.

#### Scenario: An external agent asks Lucy a question
- **WHEN** an authorised external agentic system invokes the Lucy skill with a question for a
  known learner
- **THEN** it receives Lucy's reply
- **AND** the turn is persisted exactly as an equivalent REST turn would be

#### Scenario: The skill is discoverable
- **WHEN** an MCP client lists available tools
- **THEN** the Lucy skill is listed with a description of its inputs and outputs

### Requirement: The MCP path reuses the service layer, never bypassing guardrails
The MCP entry point SHALL invoke the same service-layer entry point as the REST route. Ownership
scoping, the safety guardrail, usage limits, and audit logging MUST apply identically on the MCP
path. An MCP caller SHALL NOT be able to reach the graph or the LLM directly.

#### Scenario: Safety applies on the MCP path
- **WHEN** a turn requested over MCP would produce a reply the guardrail flags
- **THEN** the flagged reply is substituted exactly as it would be over REST
- **AND** an audit-log entry records the flag

#### Scenario: Audit logging applies on the MCP path
- **WHEN** any turn is requested over MCP
- **THEN** an audit-log entry for that turn exists

#### Scenario: Usage limits apply on the MCP path
- **WHEN** a turn is requested over MCP for a learner who has reached their daily limit
- **THEN** the request is refused and no LLM call is made

### Requirement: MCP callers present a service token and name the learner they act for
Every MCP invocation SHALL be authenticated with a service token and MUST name exactly one learner
it is acting for, so that learner-scoped grounding, ownership checks, and usage limits remain
expressible on this path. A per-learner JWT SHALL NOT be required, since an external agentic system
holds none. An invocation without a valid service token SHALL be refused, as SHALL one that names
no learner or an unknown learner.

#### Scenario: Unauthenticated invocation is refused
- **WHEN** an MCP client invokes the Lucy skill without a valid service token
- **THEN** the invocation is refused and no turn is produced

#### Scenario: An invocation naming no learner is refused
- **WHEN** an MCP client presents a valid service token but names no learner
- **THEN** the invocation is refused and no turn is produced

#### Scenario: The named learner scopes the turn
- **WHEN** an authenticated MCP caller requests a turn naming learner A
- **THEN** grounding, ownership checks, and the daily limit are applied for learner A
- **AND** the turn is persisted against learner A exactly as an equivalent REST turn would be

### Requirement: An MCP caller cannot reach a learner it does not act for
Ownership scoping SHALL be enforced against the learner named on the invocation, not against the
service token. A caller acting for one learner SHALL NOT be able to read another learner's data by
referencing it.

#### Scenario: A caller cannot reach another learner's data
- **WHEN** an authenticated MCP caller acting for learner A requests a turn referencing learner B's
  exercise attempt
- **THEN** that attempt is not used as grounding, exactly as on the REST path

### Requirement: The service token is a secret and its use is audited
The MCP service token SHALL be supplied by configuration only and MUST NOT be committed to the
repository. Because the token can act for any learner, every MCP-originated turn MUST be recorded
in the audit log in a way that identifies it as MCP-originated.

#### Scenario: An MCP turn is identifiable in the audit log
- **WHEN** a turn is produced through the MCP path
- **THEN** an audit-log entry exists recording that the turn originated over MCP
