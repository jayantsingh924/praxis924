# topic-practice Specification

## Purpose
TBD - created by archiving change add-topic-practice. Update Purpose after archive.
## Requirements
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

### Requirement: Recommendations explain themselves

Every skill entry SHALL carry deterministic reason codes derived from the learner's
evidence state, and the interface SHALL be able to answer "why am I seeing this?" from
those codes alone. The API never ships prose reasons.

#### Scenario: Reason codes accompany every entry

- **GIVEN** a learner viewing the practice surface
- **WHEN** any skill entry is rendered
- **THEN** it carries machine-readable reason codes (e.g., no evidence, building evidence,
  evidence-backed weakness, no challenge evidence, decay review)
- **AND** the displayed explanation is derived from those codes, not API prose

### Requirement: Responses are reproducible snapshots

Every discovery response SHALL carry the policy version and generation timestamp, such
that a past response is explainable by replaying the learner's state at that time.

#### Scenario: Debugging yesterday's recommendation

- **GIVEN** a learner reports seeing a different ordering yesterday
- **WHEN** the team inspects any captured response
- **THEN** its policy version and timestamp identify exactly which rules produced it

### Requirement: The empty state is discovery

A learner with no evidence SHALL never see a blank practice surface: the full topic
catalogue renders in exploratory framing with an invitation to start building evidence.

#### Scenario: Brand-new learner opens practice

- **GIVEN** a learner with zero attempts anywhere
- **WHEN** they open the practice index
- **THEN** every available topic is visible in exploratory framing
- **AND** the surface invites exploration ("start building evidence") and claims nothing

