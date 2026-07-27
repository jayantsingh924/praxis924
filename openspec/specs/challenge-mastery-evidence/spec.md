# challenge-mastery-evidence Specification

## Purpose
TBD - created by archiving change add-challenge-skill-evidence. Update Purpose after archive.
## Requirements
### Requirement: Challenge skill attribution derives from the assessed edge

The system SHALL resolve a challenge's canonical skill from the skills its lesson's exercises
assess, and MUST NOT resolve it from the lesson's "what to study" skill associations or from
LLM-authored topic labels. When a lesson's exercises assess more than one skill, the system
SHALL select the most frequently assessed one, breaking ties deterministically.

#### Scenario: Single assessed skill

- **GIVEN** a lesson whose exercises are all tagged with one canonical skill
- **WHEN** the system resolves the skill for that lesson's challenges
- **THEN** it selects that skill

#### Scenario: Multiple assessed skills

- **GIVEN** a lesson whose exercises are tagged with several canonical skills
- **WHEN** the system resolves the skill for that lesson's challenges
- **THEN** it selects the most frequently assessed skill
- **AND** the selection is deterministic when two skills are assessed equally often

#### Scenario: No assessed skill

- **GIVEN** a lesson with no skill-tagged exercises
- **WHEN** the system resolves the skill for that lesson's challenges
- **THEN** it resolves to no skill, and no evidence is ever emitted for those challenges

### Requirement: A passing submit is challenge-grade mastery evidence

The system SHALL apply a passing Submit on a skill-linked challenge as learner-model evidence
through the single sanctioned evidence writer, using the challenge evidence parameters rather
than the multiple-choice parameters.

#### Scenario: Passing submit updates skill state

- **GIVEN** a learner submits a passing solution to a skill-linked challenge
- **WHEN** the evidence is applied
- **THEN** the learner's mastery state for that skill is updated
- **AND** the challenge evidence parameters are used, reflecting that a pass is not a guess

#### Scenario: Runs never produce evidence

- **GIVEN** a learner executes their code via the sandbox Run action
- **WHEN** the execution completes, whatever its exit code
- **THEN** no attempt is recorded and no evidence is applied

#### Scenario: Failing submits produce no evidence in this phase

- **GIVEN** a learner submits a solution the grader does not pass
- **WHEN** the attempt is recorded
- **THEN** the attempt is stored
- **AND** no mastery evidence is applied, positive or negative

### Requirement: Evidence application never costs the learner their submission

Evidence application SHALL be isolated from the recording of the attempt. A failure while
updating learner-model state MUST NOT fail the grading request or lose the attempt.

#### Scenario: Evidence write fails

- **GIVEN** a learner submits a passing solution
- **AND** applying mastery evidence raises an error
- **WHEN** the grading request completes
- **THEN** the attempt remains recorded and the learner receives their verdict
- **AND** the failure is logged, leaving the rebuildable state to reconcile later

### Requirement: Challenge evidence unlocks the Mastery rung

The system SHALL treat challenge evidence as the non-multiple-choice signal the Assertion
Policy requires. A learner with no challenge evidence for a skill SHALL remain capped below
the Mastery rung and their assertion SHALL remain provisional.

#### Scenario: MCQ-only evidence stays capped

- **GIVEN** a learner whose evidence for a skill comes only from quiz exercises
- **WHEN** the system classifies that skill
- **THEN** the assertion does not reach the Mastery rung
- **AND** the assertion is reported as provisional

#### Scenario: Challenge evidence lifts the cap

- **GIVEN** a learner who has passed a challenge linked to that skill
- **AND** whose evidence otherwise satisfies the Assertion Policy thresholds
- **WHEN** the system classifies that skill
- **THEN** the Mastery rung is reachable
- **AND** the assertion is no longer reported as provisional

### Requirement: Mentor may recommend a challenge for a weak skill

The system SHALL be able to attach a practice challenge to a focus item for a weak skill. It
MUST only surface a challenge whose lesson is published and whose full problem has already
been generated, and MUST degrade to the existing lesson link when no such challenge exists.

#### Scenario: A weak skill with an eligible challenge

- **GIVEN** a learner is weak on a skill
- **AND** a published lesson has a generated challenge linked to that skill
- **WHEN** the learner's focus is built
- **THEN** the focus item references that challenge alongside its lesson

#### Scenario: Draft and ungenerated challenges are never surfaced

- **GIVEN** the only challenges linked to a weak skill are on an unpublished lesson, or have
  no generated problem yet
- **WHEN** the learner's focus is built
- **THEN** no challenge is referenced
- **AND** the focus item still carries its lesson link rather than a dead reference

### Requirement: Challenge evidence is rebuildable

State reconstruction (replay) SHALL consume the learner's passing challenge Submits as
evidence identically to the live emission path: the same observations, the same parameters,
the same first-attempt semantics, in stream order. A rebuilt row SHALL equal the
incrementally-written row for the same attempt history, including the non-MCQ evidence
counter.

#### Scenario: Mixed evidence rebuilds faithfully

- **GIVEN** a learner with quiz attempts and a passing challenge Submit on the same skill
- **WHEN** their state is rebuilt from the stored attempt stream
- **THEN** the rebuilt row equals the incrementally-written row field for field
- **AND** the non-MCQ evidence counter is reconstructed, keeping the Mastery rung reachable

#### Scenario: Runs and failing Submits stay excluded from replay

- **GIVEN** a learner whose challenge history includes practice Runs and failing Submits
- **WHEN** their state is rebuilt
- **THEN** only passing Submits contribute observations
- **AND** a pass preceded by a failing Submit on the same challenge does not count as a
  first attempt on that challenge — matching the live path exactly

#### Scenario: Unattributable challenge history is tolerated

- **GIVEN** a passing Submit whose challenge no longer exists or is no longer linked to the skill
- **WHEN** the learner's state is rebuilt
- **THEN** the rebuild completes without error and simply omits what can no longer be attributed

