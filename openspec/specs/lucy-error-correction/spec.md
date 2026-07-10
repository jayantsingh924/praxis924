# Lucy Error-Correction Specification

## Purpose
Lucy (the AI Teacher chat) can ground a reply in a learner's specific wrong `ExerciseAttempt` — explaining exactly what was wrong and how to fix it, rather than a generic response — when that attempt's id is explicitly referenced in a message. Ownership is strictly enforced: an attempt id belonging to another learner is silently ignored rather than exposing cross-learner data. This grounding is explicit-reference-only and is never inferred from free text describing a mistake.

## Requirements

### Requirement: Explain a specific wrong exercise attempt
The system SHALL let a learner ask Lucy about a specific `ExerciseAttempt` by including its id in the message, and SHALL ground Lucy's reply in that exercise's question, correct answer, and solution plus the learner's submitted answer, so the reply explains exactly what was wrong and how to fix it rather than a generic response.

#### Scenario: Learner asks about a wrong attempt
- **GIVEN** a learner has a recorded `ExerciseAttempt` where `is_correct` is false, owned by that learner
- **WHEN** they send a message to Lucy referencing that attempt's id
- **THEN** Lucy's system context includes the exercise's question, options (if any), correct answer, and solution alongside the learner's submitted answer, and the reply identifies the specific mistake and the correction

#### Scenario: Referenced attempt not owned by the caller
- **GIVEN** an `ExerciseAttempt` id that belongs to a different learner
- **WHEN** the caller references it in a message to Lucy
- **THEN** the system does not use that attempt for grounding and responds as it would to a message with no attempt reference (no cross-learner data exposure)

#### Scenario: Referenced attempt was actually correct
- **GIVEN** an `ExerciseAttempt` id where `is_correct` is true
- **WHEN** the learner references it in a message to Lucy
- **THEN** Lucy still grounds the reply in that exercise's content but does not frame the response as correcting a mistake

### Requirement: Error-correction grounding is explicit, not inferred from free text
The system SHALL only apply exercise-attempt grounding when a message explicitly includes an `exercise_attempt_id`, and SHALL NOT attempt to infer that a free-text message is describing a wrong answer.

#### Scenario: Free-text description of a mistake without an attempt id
- **GIVEN** a learner describes being confused about an exercise in plain text but does not include an `exercise_attempt_id`
- **WHEN** they send that message to Lucy
- **THEN** Lucy responds using ordinary curriculum grounding (if any) without attempting to look up or guess which exercise attempt they mean
