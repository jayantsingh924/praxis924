# Lucy Agent Runtime Specification

## Purpose
A Lucy turn is executed by a LangGraph graph (replacing the previous straight-line function) that supports conditional branching and cycles while preserving the existing turn contract: persist the user turn, select style, resolve grounding, run the safety guardrail, and write the assistant turn plus an audit-log entry. The graph reaches the LLM only through the `Runnable` adapter over `LLMService`, so per-call failover, the response cache, provider transport requirements, and the no-provider placeholder path stay in force. Each turn has a hard LLM call budget, its tools are exactly four read-only, ownership-scoped tools (Lucy never authors curriculum), and graph state stays request-scoped — no checkpointer holds learner conversation content, so the data-rights export/delete paths keep covering every store.

## Requirements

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
reading learner-specific data MUST be scoped to the learner the turn is for, so a tool cannot
surface another learner's data.

#### Scenario: A tool cannot read another learner's data
- **WHEN** the graph invokes a learner-scoped tool during a turn
- **THEN** the tool returns data belonging only to the learner the turn is for

#### Scenario: No tool mutates curriculum
- **WHEN** any tool available to the graph is invoked
- **THEN** no curriculum or progress record is created, updated, or deleted

### Requirement: Lucy's tool set is exactly four read-only tools
The graph SHALL expose these tools and no others in this change:

1. **curriculum lookup** — resolve or search lessons, backing navigable references.
2. **error-history query** — the learner's past incorrect attempts, ownership-scoped.
3. **practice-exercise fetch** — select an existing exercise to offer.
4. **progress lookup** — the learner's current module and learning phase.

Lucy SHALL NOT author curriculum content: a practice exercise MUST be selected from exercises that
already exist, never generated.

#### Scenario: A practice exercise is selected, not authored
- **WHEN** Lucy offers the learner a practice exercise
- **THEN** the offered exercise is one that already exists in the curriculum
- **AND** no new exercise record is created

#### Scenario: Current module comes from progress, not from the client
- **WHEN** a turn has no explicit curriculum scope supplied by the caller
- **THEN** the graph MAY resolve the learner's current module via the progress lookup tool
- **AND** grounding for that turn is based on the resolved module

### Requirement: Graph state is request-scoped and not separately persisted
The graph SHALL NOT persist conversation state to a store outside the existing chat tables.
Conversation history remains the system of record in Postgres and is read at turn start. No graph
checkpointer that stores learner conversation content SHALL be introduced, so that the data-rights
export and delete paths continue to cover every store holding that content.

#### Scenario: Data rights still cover everything Lucy holds
- **WHEN** a learner exports or deletes their Lucy data
- **THEN** no conversation content survives in any graph-owned store
