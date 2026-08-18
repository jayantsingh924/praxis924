## ADDED Requirements

### Requirement: Current lesson names the learning path, not just the technology
`current_lesson_for_users` SHALL resolve the domain and framework ("path") name alongside the
existing technology and lesson title, using the SAME query (the domain/framework tables are
already joined to reach technology) — no new join, no new query. Both existing consumers (the
active-learners list, the per-learner report) SHALL receive the richer shape automatically.

#### Scenario: A learner's current lesson includes its path
- **GIVEN** a learner with an in-progress, time-tracked lesson under a known framework and domain
- **WHEN** `current_lesson_for_users` resolves that learner's current lesson
- **THEN** the result includes the domain name and framework name alongside the technology name
  and lesson title

### Requirement: Platform-wide recent completions, not just per-learner or grouped-by-lesson
The system SHALL expose a function and an admin endpoint listing individual lesson-completion
events across ALL learners (learner name, lesson title, completion timestamp), ordered
newest-first and paginated — distinct from the existing per-learner completions list and from the
existing grouped "most completed lessons by count" aggregate, neither of which shows individual
cross-learner events.

#### Scenario: Admin sees who completed what, platform-wide
- **GIVEN** completions by multiple different learners across different lessons
- **WHEN** an admin fetches the recent-completions endpoint
- **THEN** the response lists individual completion events (not grouped by lesson) spanning
  multiple learners, newest first

### Requirement: Platform-wide recent exercise attempts, reusing the existing per-attempt rendering
The system SHALL expose a function and an admin endpoint listing individual exercise-attempt
events across ALL learners (learner name, question, correctness, timestamp) — distinct from the
existing per-learner attempts endpoint. The frontend SHALL render these using the existing
`AttemptCard` component (extended with an optional learner-name slot), not a new rendering.

#### Scenario: Admin sees recent attempts across learners using the existing attempt card
- **GIVEN** exercise attempts by multiple different learners
- **WHEN** an admin fetches the recent-attempts endpoint and the frontend renders it
- **THEN** each row displays via the existing `AttemptCard` component, with the learner's name
  shown (a capability that component did not have before this change)

### Requirement: KPIs link to the new platform-wide lists
The "Completions" and "Exercise accuracy" StatTiles on `/admin/analytics` SHALL link to the new
recent-completions and recent-attempts pages respectively.

#### Scenario: Clicking Completions reaches the new list
- **WHEN** an admin clicks the "Completions" StatTile
- **THEN** they land on the new recent-completions page, not a dead, unclickable number
