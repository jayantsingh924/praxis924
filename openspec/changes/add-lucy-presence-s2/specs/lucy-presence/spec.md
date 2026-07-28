## ADDED Requirements

### Requirement: Lucy frames the lesson from evidence

When a learner opens a published lesson, the system SHALL be able to present the lesson's
taught skills with that learner's evidence state, using the same evidence-honest framing
rules as practice discovery. A lesson not yet wired to skills SHALL say so honestly rather
than hiding the mentor. A context failure SHALL degrade to the lesson exactly as it
renders today — never an error surface.

#### Scenario: Intro connects the lesson to the learner's evidence

- **GIVEN** a learner opens a lesson whose skills they have evidence on
- **WHEN** the lesson renders
- **THEN** Lucy's intro names the taught skills and the learner's standing on them,
  framed within their evidence (exploratory below the floor, decay-honest, provisional as
  an early signal)

#### Scenario: New ground stays honest

- **GIVEN** a learner opens a lesson on skills they have never attempted
- **WHEN** the intro renders
- **THEN** it frames the lesson as new ground and claims nothing about the learner

### Requirement: Completion earns direction

When a learner has completed a lesson, the system SHALL present an acknowledgment and one
composed next action — the lesson's own eligible challenge first, else the next lesson —
without introducing any new cross-lesson selection logic.

#### Scenario: Outro nudges toward code evidence

- **GIVEN** a completed lesson with an eligible challenge
- **WHEN** the outro renders
- **THEN** the next action is that challenge, framed as confirming the learning in code

#### Scenario: Outro without a challenge still directs

- **GIVEN** a completed lesson with no eligible challenge
- **WHEN** the outro renders
- **THEN** the next action is the next lesson (or the lesson list), never a dead end

### Requirement: The verdict explains its evidence meaning

A challenge verdict SHALL be presented in the mentor's frame: the judge's existing output
unchanged, plus a deterministic line stating what the result means for the learner's
evidence — and nothing SHALL re-evaluate the submission.

#### Scenario: A pass is framed as evidence

- **GIVEN** a learner passes a skill-linked challenge
- **WHEN** the verdict renders
- **THEN** the frame states it counts as code evidence toward that skill
- **AND** no additional model call evaluated the submission

#### Scenario: A failure is framed without guilt

- **GIVEN** a learner's submission does not pass
- **WHEN** the verdict renders
- **THEN** the frame directs attention to the judge's notes and contains no guilt language

#### Scenario: An untagged challenge claims no evidence

- **GIVEN** a learner passes a challenge on an untagged lesson
- **WHEN** the verdict renders
- **THEN** no evidence claim is made
