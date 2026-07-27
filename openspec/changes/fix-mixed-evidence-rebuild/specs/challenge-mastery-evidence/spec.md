## MODIFIED Requirements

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
