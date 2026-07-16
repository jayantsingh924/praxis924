## ADDED Requirements

### Requirement: A Lucy turn is orchestrated as a graph
A Lucy turn SHALL be executed by a LangGraph graph that supports conditional branching and cycles,
replacing the straight-line function. The graph MUST preserve the existing turn contract: the user
turn is persisted, style is selected, grounding is resolved, the safety guardrail runs over the
reply, and the assistant turn plus an audit-log entry are written.

#### Scenario: A simple question still answers in one hop
- **WHEN** a learner asks a question needing no tool
- **THEN** the graph produces a reply without invoking any tool
- **AND** the persisted turn is indistinguishable in shape from the pre-graph implementation

#### Scenario: Existing guardrails still apply
- **WHEN** any turn completes through the graph
- **THEN** the safety guardrail has run over the reply
- **AND** an audit-log entry recording style, grounding source and flag state exists

### Requirement: All LLM access goes through the LLMService Runnable adapter
Graph nodes SHALL reach the LLM only via the `Runnable` adapter over `LLMService`. Per-call
provider failover, the response cache, provider-specific transport requirements, and the
no-provider placeholder path MUST all remain in force for every LLM call made by the graph.

#### Scenario: The graph fails over when the primary provider dies
- **WHEN** the primary provider returns nothing for a turn and a secondary provider is configured
- **THEN** the graph still produces a reply via the secondary provider
- **AND** no error surfaces to the learner

#### Scenario: Graph code cannot bind a single provider
- **WHEN** the codebase is checked
- **THEN** no module outside the LLM service imports a native LangChain provider class
- **AND** the check fails the build if one is introduced

### Requirement: A turn has a hard LLM call budget
Each turn SHALL have a configurable maximum number of LLM calls. When the budget is exhausted, the
graph MUST stop looping and return the best reply produced so far rather than continuing to call
the provider. Budget exhaustion MUST be recorded in the audit log.

#### Scenario: A tool-happy turn is capped
- **WHEN** a turn would exceed its configured LLM call budget
- **THEN** the graph stops calling the provider and returns the best available reply
- **AND** the audit-log entry for that turn records that the budget was exhausted

### Requirement: Tools are read-only and ownership-scoped
Tools exposed to the graph SHALL be read-only with respect to curriculum and learner data. Any tool
reading learner-specific data MUST be scoped to the calling learner, so a tool cannot surface
another learner's data.

#### Scenario: A tool cannot read another learner's data
- **WHEN** the graph invokes a learner-scoped tool during a turn
- **THEN** the tool returns data belonging only to the calling learner

#### Scenario: No tool mutates curriculum
- **WHEN** any tool available to the graph is invoked
- **THEN** no curriculum or progress record is created, updated, or deleted

### Requirement: Graph state is request-scoped and not separately persisted
The graph SHALL NOT persist conversation state to a store outside the existing chat tables.
Conversation history remains the system of record in Postgres and is read at turn start. No graph
checkpointer that stores learner conversation content SHALL be introduced, so that the data-rights
export and delete paths continue to cover every store holding that content.

#### Scenario: Data rights still cover everything Lucy holds
- **WHEN** a learner exports or deletes their Lucy data
- **THEN** no conversation content survives in any graph-owned store
