## ADDED Requirements

### Requirement: Skill-scoped practice discovery

The system SHALL let a learner discover practice by canonical skill: every canonical
skill with at least one eligible challenge is listed, annotated with that learner's
evidence state and eligible/solved counts. A challenge is eligible only when its lesson
is published and its full problem is already generated.

#### Scenario: Browsing practice topics

- **GIVEN** a signed-in learner
- **WHEN** they open the practice index
- **THEN** they see every canonical skill that has at least one eligible challenge
- **AND** each entry carries their rung, provisionality, and eligible/solved counts

#### Scenario: Draft and ungenerated challenges never surface

- **GIVEN** a skill whose only challenges are on an unpublished lesson or lack a generated problem
- **WHEN** the practice index is built
- **THEN** that skill is not listed, and no such challenge appears in any detail view

### Requirement: Ratified ordering within a topic

A topic's challenge list SHALL be ordered unsolved-first, then by ascending difficulty,
with a deterministic tie-break, and SHALL be identical across repeated requests for the
same underlying data. Solved challenges remain visible, de-emphasized, never hidden.

#### Scenario: Deterministic practice order

- **GIVEN** a learner who has solved some of a skill's challenges
- **WHEN** they open that topic twice
- **THEN** unsolved challenges precede solved ones, easier before harder
- **AND** both requests return the identical order

### Requirement: Evidence-honest framing data

The practice surface SHALL present claims consistent with the Recommendation Policy: the
API exposes the learner's rung and provisionality as data, and the interface derives its
copy from them — below the soft rung the framing is exploratory and never diagnostic;
provisional evidence is framed as an early signal inviting confirmation, never as
established mastery.

#### Scenario: Sub-threshold learner sees exploratory framing

- **GIVEN** a learner with fewer than the minimum attempts on a skill
- **WHEN** they view that skill on the practice surface
- **THEN** the framing invites exploration and does not label the learner weak

#### Scenario: Read-only surface

- **GIVEN** any interaction with the practice discovery endpoints
- **WHEN** requests complete
- **THEN** no learner state, progress, or evidence has been written — practice attempts
  flow only through the existing challenge workspace and its shipped evidence wire
