# Coding Challenges Specification

## Purpose

Each published lesson offers a set of coding challenges that learners solve in an
in-browser editor. Challenges are first-class, persisted content: the question list
is generated once per lesson and each full problem is generated on first open and
then served from the database, so LLM cost is O(lessons) rather than
O(learners × visits) and questions stay consistent. Learner code runs in a remote
sandbox (never on the app host) and is graded by an AI against the full problem.
## Requirements
### Requirement: Persisted challenge questions

The system SHALL generate a lesson's challenge question list (5-6 questions) exactly
once and persist it, then serve subsequent requests from the database rather than
regenerating.

#### Scenario: First listing generates and persists

- **GIVEN** a published lesson with no challenge questions yet
- **WHEN** a learner requests `GET /content/items/{id}/challenges`
- **THEN** the system generates 5-6 questions once, persists them to `lesson_challenges`
- **AND** returns the list with per-user solved and attempt-count stats

#### Scenario: Subsequent listings are served from the database

- **GIVEN** a lesson whose challenge questions were already generated
- **WHEN** any learner requests the challenge list again
- **THEN** the system returns the persisted questions without calling the LLM

### Requirement: Lazy full-problem generation with concurrency safety

The system SHALL generate the full problem (statement, examples, constraints) on the
first open of a question, persist it, and serialize concurrent first-opens so a
problem is generated only once.

#### Scenario: First open generates the full problem

- **GIVEN** a challenge question whose full problem has not been generated
- **WHEN** a learner requests `GET /content/items/{id}/challenges/{cid}`
- **THEN** the system generates the full problem, persists it, and returns it

#### Scenario: Concurrent first-opens are serialized

- **GIVEN** two learners open the same ungenerated question at the same time
- **WHEN** both requests arrive concurrently
- **THEN** a Postgres advisory lock serializes them so the problem is generated once
- **AND** the second request receives the persisted problem

### Requirement: No placeholder persistence on provider failure

The system MUST NOT persist fallback or placeholder content when the LLM provider is
unavailable, and SHALL surface a retryable error instead.

#### Scenario: Provider down during generation

- **GIVEN** the LLM provider is quota-exhausted or unreachable
- **WHEN** a learner triggers challenge or problem generation
- **THEN** the system responds with a `503 SERVICE_UNAVAILABLE` error
- **AND** no challenge or problem row is persisted, so the operation is retryable

### Requirement: Remote sandboxed code execution

The system SHALL execute learner-submitted code in a remote sandbox and return real
stdout, stderr, and exit code, and MUST NOT execute learner code on the application
host.

#### Scenario: Run returns real output

- **GIVEN** a learner has written Python in the editor
- **WHEN** they click Run (`POST /content/run-code`)
- **THEN** the code executes in the configured sandbox (Wandbox by default, or
  self-hosted Piston via `CODE_RUNNER_PROVIDER`)
- **AND** the response contains the true stdout, stderr, and exit code

### Requirement: Structured AI grading

The system SHALL grade a submission against the full problem and return a verdict plus
0-100 sub-scores for correctness, complexity, and style, recording each submission as
an attempt. A passing submission SHALL additionally emit learner-model evidence when the
challenge is linked to a canonical skill.

#### Scenario: Submitting a solution records a graded attempt

- **GIVEN** a learner has an open challenge problem
- **WHEN** they submit via `POST /content/items/{id}/challenges/{cid}/grade`
- **THEN** the grader returns a verdict with correctness/complexity/style sub-scores
- **AND** the submission is stored in `challenge_attempts`

#### Scenario: Passing submission marks progress server-side

- **GIVEN** a learner submits a solution that the grader passes
- **WHEN** the attempt is recorded
- **THEN** the question is marked solved for that learner
- **AND** the lesson's challenge is marked passed server-side

#### Scenario: Passing submission on a skill-linked challenge emits evidence

- **GIVEN** a learner submits a passing solution to a challenge linked to a canonical skill
- **WHEN** the attempt is recorded
- **THEN** the system emits mastery evidence for that skill through the single sanctioned writer
- **AND** the sub-scores returned by the grader are NOT used as graded signal

### Requirement: Attempt history

The system SHALL expose a learner's prior attempts for a challenge question.

#### Scenario: Viewing attempt history

- **GIVEN** a learner has made one or more attempts on a question
- **WHEN** they request `GET /content/items/{id}/challenges/{cid}/attempts`
- **THEN** the system returns that learner's attempt history for the question

### Requirement: Canonical skill linkage on a persisted challenge

A persisted challenge SHALL carry an optional link to a canonical skill node, and the system
MUST tolerate that link being absent. An unlinked challenge remains fully usable for practice
and grading; it simply produces no learner-model evidence.

#### Scenario: A challenge is linked to a canonical skill on creation

- **GIVEN** a lesson whose exercises are tagged with a canonical skill
- **WHEN** the lesson's challenge question list is generated and persisted
- **THEN** each persisted challenge records that lesson's assessed canonical skill
- **AND** the link references the canonical skill vocabulary, never the free-text `topics` labels

#### Scenario: A challenge for untagged content has no skill link

- **GIVEN** a lesson with no skill-tagged exercises
- **WHEN** the lesson's challenge question list is generated and persisted
- **THEN** each persisted challenge records no skill link
- **AND** listing, opening, grading, and attempt history all behave exactly as before

#### Scenario: Regeneration preserves the skill attribution

- **GIVEN** a lesson whose persisted challenges are linked to a canonical skill
- **WHEN** an admin regenerates the lesson's entire challenge list
- **THEN** the newly created challenges are linked to the same canonical skill
- **AND** the attribution survives without depending on any per-challenge identity

