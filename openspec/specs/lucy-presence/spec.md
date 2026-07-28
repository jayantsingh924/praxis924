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

