## ADDED Requirements

### Requirement: Automatic style selection per AI turn
The system SHALL select exactly one response style for each Lucy AI reply from four styles — `tech_grad` (rule first, then example), `default` (example first, then rule), `topper_socratic` (never answers directly; always responds with a counter-question), `motivator` (encouraging tone) — based on the learner's declared background, their opt-in preference, and lightweight detection of stress/frustration in the incoming message, without requiring the learner to manually choose a style.

#### Scenario: Tech-background learner gets rule-first style
- **GIVEN** a learner whose profile background is marked technical
- **WHEN** they send a question to Lucy with no stress signals present
- **THEN** Lucy selects the `tech_grad` style and the reply presents the rule/definition before a worked example

#### Scenario: Non-technical learner gets example-first style
- **GIVEN** a learner whose profile background is marked non-technical (or unset)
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

#### Scenario: Ambiguous signals default to the default style
- **GIVEN** a learner whose background cannot be determined and who has not opted into `topper_socratic`, with no stress signals detected
- **WHEN** they send a message to Lucy
- **THEN** Lucy selects the `default` style

### Requirement: Selected style is recorded per message
The system SHALL persist which style was used for each Lucy AI reply so that style selection is observable and auditable without re-deriving it from the original signals.

#### Scenario: Style recorded alongside the reply
- **GIVEN** Lucy generates and persists an AI reply
- **WHEN** the reply is saved
- **THEN** the saved message record includes which of the four styles was used to generate it
