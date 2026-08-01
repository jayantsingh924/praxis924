## ADDED Requirements

### Requirement: The daily plan is actionable

The system SHALL present the learner's existing daily plan as concrete practice actions —
a lesson to study or a challenge to solve — resolved by the ratified selection policy from
each item's diagnosis, and SHALL degrade a challenge action to its lesson when no eligible
challenge exists, never presenting a dead or ungenerated action.

#### Scenario: A memorized-looking skill gets a challenge action

- **GIVEN** a plan item whose diagnosis is varied practice (looks memorized)
- **WHEN** today's guided practice is built
- **THEN** the item's action is a challenge, deep-linked into the practice workspace

#### Scenario: A never-attempted skill gets a lesson action

- **GIVEN** a plan item for a skill the learner has not started
- **WHEN** today's guided practice is built
- **THEN** the item's action is its lesson, never a challenge

#### Scenario: No eligible challenge degrades gracefully

- **GIVEN** a challenge-worthy item whose skill has no published, generated challenge
- **WHEN** today's guided practice is built
- **THEN** the item presents its lesson action instead

### Requirement: Completion is derived, same-day, never stored

An item's done state SHALL be derived at read time from the learner's graded activity
within the plan's own day — a passing Submit for a challenge action; lesson completion or
a graded attempt for a lesson action. The cached plan SHALL never be mutated and completed
items SHALL NOT be replaced within the day.

#### Scenario: Solving the recommended challenge ticks the item

- **GIVEN** a guided item recommending a challenge
- **WHEN** the learner passes that challenge and returns
- **THEN** the item shows done, the completed count reflects it, and the plan itself is unchanged

#### Scenario: The day's plan is finite

- **GIVEN** a learner completes every guided item
- **WHEN** they revisit guided practice the same day
- **THEN** no replacement items appear — further practice is learner-initiated through the
  topic catalogue

### Requirement: Guided items explain themselves and stay honest

Every guided item SHALL carry its recommendation identity, reason, and the response's
policy version and timestamp. A learner with no plan SHALL see the honest warming-up
state alongside the explore catalogue — never a blank or fabricated set.

#### Scenario: A guided item answers why

- **GIVEN** any guided practice item
- **WHEN** the learner inspects it
- **THEN** its reason and recommendation identity are available, and the response is
  versioned and timestamped

#### Scenario: Warming up stays honest

- **GIVEN** a learner whose evidence produces no plan
- **WHEN** they open guided practice
- **THEN** the warming-up state renders with the explore catalogue — no invented items
