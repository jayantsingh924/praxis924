## ADDED Requirements

### Requirement: Lucy's answer quality is measured, not just her plumbing
The system SHALL provide a metric-based evaluation harness that scores Lucy's actual replies
against a fixed scenario set. The harness MUST measure, at minimum: faithfulness of a grounded
reply to the curriculum context it was given, relevancy of the reply to the learner's question, and
adherence to the selected response style. Assertions that only check persistence, ownership, or
event plumbing SHALL NOT satisfy this requirement.

#### Scenario: A grounded reply is scored for faithfulness
- **WHEN** the harness runs a scenario whose turn is grounded in known curriculum content
- **THEN** it produces a faithfulness score for that reply against that context

#### Scenario: Style adherence is scored
- **WHEN** the harness runs a scenario that forces the Socratic style
- **THEN** it produces a style-adherence score reflecting whether the reply asked a guiding
  question rather than answering directly

### Requirement: The evaluation suite runs against a fixed scenario set
Evaluation SHALL run against a versioned, checked-in set of scenarios covering at least: an
ungrounded question, a lesson-grounded question, an error-correction turn, and a turn that
exercises tools. Results MUST be reproducible in the sense that the scenario set and thresholds are
explicit and reviewable rather than ad hoc.

#### Scenario: Scenario set is version-controlled
- **WHEN** the evaluation harness runs
- **THEN** it reads its scenarios from a checked-in definition
- **AND** the thresholds it judges against are declared alongside them

### Requirement: Evaluation does not run on the pull-request gate
Because metric-based evaluation requires real LLM calls and consumes provider quota, it SHALL NOT
be part of the pull-request test gate. It MUST be runnable on demand and MAY run on a schedule.
The pull-request gate SHALL remain runnable without any provider credentials.

#### Scenario: The PR gate needs no LLM keys
- **WHEN** the ordinary test suite runs with no provider credentials configured
- **THEN** it passes without invoking the evaluation harness

#### Scenario: Evaluation can be invoked deliberately
- **WHEN** an operator runs the evaluation harness with provider credentials configured
- **THEN** it executes the scenario set and reports per-metric scores

### Requirement: A tool-using turn is evaluated against its call budget
The scenario set SHALL include a turn designed to provoke repeated tool use, and the harness MUST
assert that the turn respects the configured per-turn LLM call budget.

#### Scenario: A tool-heavy turn stays within budget
- **WHEN** the harness runs the tool-heavy scenario
- **THEN** the number of LLM calls made for that turn does not exceed the configured budget
