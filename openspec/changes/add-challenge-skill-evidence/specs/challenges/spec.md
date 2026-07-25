## ADDED Requirements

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

## MODIFIED Requirements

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
