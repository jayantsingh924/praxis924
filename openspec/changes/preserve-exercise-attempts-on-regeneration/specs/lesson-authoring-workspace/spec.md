## MODIFIED Requirements

### Requirement: Regenerate is a guarded destructive action

The system SHALL require explicit confirmation before regenerating a lesson whose content
would be replaced, because regeneration rewrites all existing sections and exercises and
bumps the version. The confirmation SHALL communicate that all current content will be
replaced. A single click SHALL NOT trigger regeneration.

The guard SHALL apply on every path that reaches lesson generation — the lesson detail
action, the lesson-row action in the framework outline, and the bulk-selection action —
not only on the lesson detail page. Confirmation SHALL be required when the target lesson
is `published` or already `generated`; first-time generation of a `pending` lesson SHALL
remain unguarded so initial authoring stays frictionless.

For a bulk action the confirmation SHALL state how many lessons are targeted and how many
of those are published.

#### Scenario: Regenerate asks for confirmation

- **WHEN** an admin activates the Regenerate action on a generated lesson
- **THEN** the system shows a confirmation that warns all existing content will be
  replaced
- **AND** regeneration proceeds only after the admin confirms

#### Scenario: Cancelling leaves the lesson untouched

- **WHEN** an admin activates Regenerate and then cancels the confirmation
- **THEN** no generation is started and the lesson's sections and exercises are
  unchanged

#### Scenario: Lesson-row regenerate is guarded

- **GIVEN** a generated or published lesson in the framework lesson outline
- **WHEN** an admin activates that row's regenerate action
- **THEN** the same confirmation is shown before any request is sent

#### Scenario: Bulk regenerate states the blast radius

- **GIVEN** an admin selects 15 lessons, 12 of which are published
- **WHEN** they activate the bulk Generate action
- **THEN** the confirmation names both counts before any request is sent
- **AND** no request is sent if the admin cancels

#### Scenario: First-time generation stays frictionless

- **GIVEN** a lesson with `generation_status = pending` and no existing sections or exercises
- **WHEN** an admin activates generation from any path
- **THEN** generation starts without a confirmation prompt
