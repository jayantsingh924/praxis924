# Lucy Personality/Style Selection Specification

## Purpose
Lucy (the AI Teacher chat) automatically selects one of four response styles per AI turn — without a manual style toggle in the UI — so replies fit the learner's experience level, an opted-in Socratic preference, or a detected stress/frustration signal. Style selection is a pure function evaluated in `lucy_service.py`, not a separate LLM call, and is documented separately from the base `chat` capability's session/message plumbing.

## Requirements

### Requirement: Automatic style selection per AI turn
The system SHALL select exactly one response style for each Lucy AI reply from four styles — `tech_grad` (rule first, then example), `default` (example first, then rule), `topper_socratic` (never answers directly; always responds with a counter-question), `motivator` (encouraging tone) — based on the learner's `experience_level`, their opt-in preference, and lightweight detection of stress/frustration in the incoming message, without requiring the learner to manually choose a style.

#### Scenario: Experienced learner gets rule-first style
- **GIVEN** a learner whose `experience_level` is `3-5_years` or `senior`
- **WHEN** they send a question to Lucy with no stress signals present
- **THEN** Lucy selects the `tech_grad` style and the reply presents the rule/definition before a worked example

#### Scenario: Early-career learner gets example-first style
- **GIVEN** a learner whose `experience_level` is `fresher` or `1-3_years`
- **WHEN** they send a question to Lucy with no stress signals present
- **THEN** Lucy selects the `default` style and the reply presents a concrete example before the general rule

#### Scenario: Opted-in topper learner gets a counter-question
- **GIVEN** a learner who has opted into the `topper_socratic` preference
- **WHEN** they ask Lucy a question with no stress signals present
- **THEN** Lucy selects the `topper_socratic` style and the reply does not directly answer the question but responds with a guiding counter-question

#### Scenario: Stress override takes priority over background style
- **GIVEN** any learner (regardless of background or topper preference) whose message is detected as stressed or frustrated (e.g. repeated wrong attempts, frustration markers in the message text)
- **WHEN** they send that message to Lucy
- **THEN** Lucy selects the `motivator` style for that reply, overriding whatever style their background/preference would otherwise select

#### Scenario: Unrecognized experience_level defaults to the default style
- **GIVEN** a learner whose `experience_level` value doesn't map to a known tier (defensive case — the field is required at registration, so this should not occur in practice) and who has not opted into `topper_socratic`, with no stress signals detected
- **WHEN** they send a message to Lucy
- **THEN** Lucy selects the `default` style

### Requirement: Selected style is recorded per message
The system SHALL persist which style was used for each Lucy AI reply so that style selection is observable and auditable without re-deriving it from the original signals.

#### Scenario: Style recorded alongside the reply
- **GIVEN** Lucy generates and persists an AI reply
- **WHEN** the reply is saved
- **THEN** the saved message record includes which of the four styles was used to generate it
