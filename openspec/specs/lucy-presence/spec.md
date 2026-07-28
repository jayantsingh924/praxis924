# lucy-presence Specification

## Purpose
TBD - created by archiving change add-lucy-presence-s1. Update Purpose after archive.
## Requirements
### Requirement: Lucy owns the entry journey

From registration onward, the learner SHALL meet Lucy before meeting the interface: a
welcome that introduces the mentor honestly (including that she has no evidence yet), a
scripted onboarding conversation in her voice over the existing onboarding data, and a
Lucy-framed starting point on the first dashboard visit. All entry-journey copy SHALL be
deterministic.

#### Scenario: A new learner is welcomed honestly

- **GIVEN** a learner completes registration
- **WHEN** onboarding begins
- **THEN** Lucy introduces herself and states plainly that she doesn't know the learner yet
- **AND** the welcome is skippable

#### Scenario: Onboarding feels conversational, stays deterministic

- **GIVEN** a learner progresses through onboarding
- **WHEN** they make each selection
- **THEN** Lucy acknowledges it with copy keyed to the chosen value
- **AND** no LLM call occurs and the stored onboarding data is identical in shape to today's

#### Scenario: The starting frame navigates, never claims

- **GIVEN** a learner with no evidence finishes onboarding
- **WHEN** they reach the dashboard
- **THEN** Lucy frames the chosen track's first path and lesson as the starting point
- **AND** the copy contains no mastery or personalization claims about the learner
- **AND** a learner who already has evidence sees their plan, unchanged

### Requirement: Entry-journey copy has one testable home

Every Lucy sentence in the entry journey SHALL live in a single copy module with unit
coverage, keyed on engine facts or selection values — never inline in components, never
prose from an API.

#### Scenario: A copy change is a one-file change

- **GIVEN** any Lucy sentence in the entry journey needs rewording
- **WHEN** it is changed
- **THEN** exactly one module changes and its tests pin the honesty rules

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

#### Scenario: Intro is a past → current → next arc

- **GIVEN** a learner opens a lesson that has a previous and a next sibling
- **WHEN** the intro renders
- **THEN** it connects what came before, what this lesson teaches, and the next milestone
- **AND** when the previous lesson was not completed, the past beat softens honestly and
  never claims a completion that did not happen

#### Scenario: New ground stays honest

- **GIVEN** a learner opens a lesson on skills they have never attempted
- **WHEN** the intro renders
- **THEN** it frames the lesson as new ground and claims nothing about the learner

### Requirement: Completion earns direction

When a learner has completed a lesson, the system SHALL present an acknowledgment and up
to three explained choices — the lesson's own eligible challenge, the next lesson, and a
weak-skill review when a taught skill's evidence calls for one — each explained in one
line and none forced, without introducing any new cross-lesson selection logic. Choices
the data does not support SHALL be omitted, never padded.

#### Scenario: Outro nudges toward code evidence

- **GIVEN** a completed lesson with an eligible challenge
- **WHEN** the outro renders
- **THEN** the challenge is offered as a choice, framed as confirming the learning in code

#### Scenario: Outro without a challenge still directs

- **GIVEN** a completed lesson with no eligible challenge
- **WHEN** the outro renders
- **THEN** the next lesson (or the lesson list) is offered, never a dead end

#### Scenario: A weak-skill review is earned by evidence

- **GIVEN** a completed lesson where a taught skill's reason codes include a weak or
  decay-review signal
- **WHEN** the outro renders
- **THEN** a review choice for that skill is offered, linked to its practice page
- **AND** the choice is absent when no taught skill carries such a signal

### Requirement: The verdict explains its evidence meaning

A challenge verdict SHALL be presented in the mentor's frame following a fixed
What happened → Why it matters → What next skeleton: the judge's existing output unchanged
(WHAT), a deterministic line stating what the result means for the learner's evidence
(WHY), and one composed action (NEXT) — maintained for pass and fail alike, and nothing
SHALL re-evaluate the submission.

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

