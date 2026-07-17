# Lucy Personality/Style Selection Specification

## Purpose
Lucy (the AI Teacher chat) automatically selects one of four response styles per AI turn — without a manual style toggle in the UI — so replies fit the learner's experience level, an opted-in Socratic preference, or a detected stress/frustration signal. Style selection is a pure function evaluated in `lucy_service.py`, not a separate LLM call, and is documented separately from the base `chat` capability's session/message plumbing.

## Requirements

### Requirement: Automatic style selection per AI turn
The system SHALL select exactly one response style for each Lucy AI reply from four styles — `tech_grad` (rule first, then example), `default` (example first, then rule), `topper_socratic` (never answers directly; always responds with a counter-question), `motivator` (encouraging tone) — without requiring the learner to manually choose a style. Selection SHALL remain a pure function evaluated in-process (never a separate LLM call), and SHALL consume, in addition to the learner's `experience_level`, their opt-in preference, and lightweight detection of stress/frustration in the incoming message, the learner's **learning phase** — derived from `user.learning_track` together with progress signals (e.g. lesson completion and recent exercise accuracy) — so tone tracks where the learner actually is rather than only what they declared at onboarding.

Because reviving the session `style_hint` and adding learning-phase inference introduce two competing tone inputs, the system SHALL apply exactly this precedence order, highest first, and SHALL NOT leave the outcome ambiguous when several inputs apply:

1. **Stress/frustration signal** detected in the incoming message → `motivator` (overrides everything below).
2. **Explicit `style_hint`** set on the session (see "`style_hint` has a real API path").
3. **`topper_socratic` opt-in preference** on the learner.
4. **Learning phase** derived from `user.learning_track` plus progress signals.
5. **`experience_level`** tier.
6. **`default`** when nothing above resolves.

#### Scenario: Experienced learner gets rule-first style
- **GIVEN** a learner whose `experience_level` is `3-5_years` or `senior`, with no stress signals, no `style_hint`, no topper opt-in, and no learning-phase signal
- **WHEN** they send a question to Lucy
- **THEN** Lucy selects the `tech_grad` style and the reply presents the rule/definition before a worked example

#### Scenario: Early-career learner gets example-first style
- **GIVEN** a learner whose `experience_level` is `fresher` or `1-3_years`, with no stress signals, no `style_hint`, no topper opt-in, and no learning-phase signal
- **WHEN** they send a question to Lucy
- **THEN** Lucy selects the `default` style and the reply presents a concrete example before the general rule

#### Scenario: Opted-in topper learner gets a counter-question
- **GIVEN** a learner who has opted into the `topper_socratic` preference, with no stress signals and no `style_hint` on the session
- **WHEN** they ask Lucy a question
- **THEN** Lucy selects the `topper_socratic` style and the reply does not directly answer the question but responds with a guiding counter-question

#### Scenario: Stress override takes priority over background style
- **GIVEN** any learner (regardless of background, topper preference, `style_hint`, or learning phase) whose message is detected as stressed or frustrated (e.g. repeated wrong attempts, frustration markers in the message text)
- **WHEN** they send that message to Lucy
- **THEN** Lucy selects the `motivator` style for that reply, overriding every lower-precedence input

#### Scenario: Learning phase outranks the declared experience level
- **GIVEN** a learner whose `experience_level` maps to `tech_grad` but whose `user.learning_track` and progress signals place them in an early learning phase, with no stress signal, no `style_hint`, and no topper opt-in
- **WHEN** they send a message to Lucy
- **THEN** Lucy selects the style indicated by the learning phase rather than the one implied by `experience_level`

#### Scenario: style_hint outranks learning phase and topper opt-in
- **GIVEN** a session with an explicit `style_hint`, belonging to a learner who has opted into `topper_socratic` and whose learning phase would indicate a different style, with no stress signal
- **WHEN** they send a message to Lucy
- **THEN** Lucy selects the style named by `style_hint`

#### Scenario: Unrecognized experience_level defaults to the default style
- **GIVEN** a learner whose `experience_level` value doesn't map to a known tier (defensive case — the field is required at registration, so this should not occur in practice), who has not opted into `topper_socratic`, with no `style_hint`, no learning-phase signal, and no stress signals detected
- **WHEN** they send a message to Lucy
- **THEN** Lucy selects the `default` style

### Requirement: `style_hint` has a real API path
The system SHALL provide a supported API path that sets a session's `style_hint`, accepting it on chat-session creation and persisting it on the `chat_sessions` row. Today `style_hint` sits at second-highest precedence in style selection while no route or repository write can ever set it — an unreachable column whose precedence is untestable in practice. The accepted value SHALL be validated against the four known styles, and an unknown value SHALL be rejected rather than silently persisted and later ignored.

#### Scenario: style_hint set at session creation is honoured
- **GIVEN** an authenticated learner
- **WHEN** they create a chat session supplying a `style_hint` of one of the four known styles
- **THEN** the value is persisted on the session and subsequent replies in that session use it, subject only to the stress override

#### Scenario: Unknown style_hint is rejected
- **GIVEN** an authenticated learner
- **WHEN** they create a chat session supplying a `style_hint` that is not one of the four known styles
- **THEN** the request is rejected with a validation error and no session is created with that value

#### Scenario: Omitted style_hint leaves selection to the lower-precedence inputs
- **GIVEN** an authenticated learner
- **WHEN** they create a chat session without a `style_hint`
- **THEN** the session's `style_hint` is unset and style selection falls through to the topper opt-in, learning phase, and `experience_level` inputs as specified

### Requirement: Selected style is recorded per message
The system SHALL persist which style was used for each Lucy AI reply so that style selection is observable and auditable without re-deriving it from the original signals.

#### Scenario: Style recorded alongside the reply
- **GIVEN** Lucy generates and persists an AI reply
- **WHEN** the reply is saved
- **THEN** the saved message record includes which of the four styles was used to generate it
