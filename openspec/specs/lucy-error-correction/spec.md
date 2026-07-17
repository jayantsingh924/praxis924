# Lucy Error-Correction Specification

## Purpose
Lucy (the AI Teacher chat) can ground a reply in a learner's specific wrong `ExerciseAttempt` — explaining exactly what was wrong and how to fix it, rather than a generic response — when that attempt's id is explicitly referenced in a message. Ownership is strictly enforced: an attempt id belonging to another learner is silently ignored rather than exposing cross-learner data. This grounding is explicit-reference-only and is never inferred from free text describing a mistake.

## Requirements

### Requirement: Explain a specific wrong exercise attempt
The system SHALL let a learner ask Lucy about a specific `ExerciseAttempt` by including its id in the message, and SHALL ground Lucy's reply in that exercise's question, correct answer, and solution plus the learner's submitted answer, so the reply explains exactly what was wrong and how to fix it rather than a generic response. WHEN the referenced attempt is wrong, the reply SHALL follow the full **7-step correction protocol** in order, rather than today's three steps (name / explain / correct):

1. **Acknowledge** the attempt without shaming the learner.
2. **Name** the specific error.
3. **Explain** why it is wrong.
4. **Correct** it, grounded in the exercise's correct answer and solution.
5. **Anchor** the correction to the underlying rule or concept so it generalises.
6. **Connect** it to the learner's own past errors (see "Reply connects the error to the learner's past errors").
7. **Offer** a targeted practice exercise (see "Reply offers a practice exercise").

Steps 6 and 7 SHALL be omitted only when the supporting data is genuinely unavailable (no comparable past errors; no suitable exercise), and their omission SHALL NOT block the reply. Ownership SHALL remain strictly enforced: an attempt id belonging to another learner is silently ignored rather than exposing cross-learner data.

#### Scenario: Learner asks about a wrong attempt
- **GIVEN** a learner has a recorded `ExerciseAttempt` where `is_correct` is false, owned by that learner
- **WHEN** they send a message to Lucy referencing that attempt's id
- **THEN** Lucy's system context includes the exercise's question, options (if any), correct answer, and solution alongside the learner's submitted answer, and the reply acknowledges the attempt, names the specific mistake, explains why it is wrong, gives the correction, and anchors it to the underlying rule

#### Scenario: Referenced attempt not owned by the caller
- **GIVEN** an `ExerciseAttempt` id that belongs to a different learner
- **WHEN** the caller references it in a message to Lucy
- **THEN** the system does not use that attempt for grounding and responds as it would to a message with no attempt reference (no cross-learner data exposure)

#### Scenario: Referenced attempt was actually correct
- **GIVEN** an `ExerciseAttempt` id where `is_correct` is true
- **WHEN** the learner references it in a message to Lucy
- **THEN** Lucy still grounds the reply in that exercise's content but does not frame the response as correcting a mistake, and the correction protocol's error-specific steps are not applied

#### Scenario: Protocol degrades gracefully when supporting data is absent
- **GIVEN** a wrong attempt for a learner with no comparable prior errors and no suitable practice exercise available
- **WHEN** the reply is generated
- **THEN** steps 1–5 are still delivered, steps 6 and 7 are omitted rather than fabricated, and the reply is returned normally

### Requirement: Reply connects the error to the learner's past errors
The system SHALL query the learner's **error history** — their prior wrong `ExerciseAttempt` rows, not just the single referenced attempt — when grounding a correction, and SHALL surface any recurring pattern in the reply so the learner sees the mistake in the context of their own history. This is architecturally absent today: the lookup is a single-row fetch by attempt id, and the learner's error history is never read. The error-history query SHALL be scoped to the authenticated learner's own attempts with the same ownership enforcement as the single-attempt lookup, SHALL be bounded (a capped, recent set) so the prompt budget is not blown, and SHALL never surface another learner's attempts.

#### Scenario: Recurring mistake is connected to past errors
- **GIVEN** a learner who has previously recorded wrong attempts on the same concept, and who now references a new wrong attempt
- **WHEN** Lucy grounds the correction
- **THEN** the learner's own prior wrong attempts are queried, and the reply connects the current mistake to that recurring pattern

#### Scenario: Error-history query is scoped to the caller
- **GIVEN** other learners with wrong attempts on the same exercise
- **WHEN** the error-history query runs for the caller
- **THEN** it returns only attempts owned by the authenticated caller, and no other learner's attempt data reaches the prompt

#### Scenario: First-time mistake has no history to connect
- **GIVEN** a learner whose referenced wrong attempt is their first error on that concept
- **WHEN** Lucy grounds the correction
- **THEN** the error-history query returns nothing comparable, no past-error connection is invented, and the rest of the protocol is delivered

#### Scenario: Error history is bounded
- **GIVEN** a learner with a very large number of recorded wrong attempts
- **WHEN** the error-history query runs
- **THEN** it returns a capped, recent subset rather than the learner's entire attempt history, keeping the prompt within budget

### Requirement: Reply offers a practice exercise
The system SHALL end a wrong-attempt correction by offering the learner a targeted practice exercise addressing the concept they got wrong, so the correction closes with an action rather than an explanation alone. The offered exercise SHALL be selected from existing curriculum exercises rather than authored by the model, so the learner is never pointed at a fabricated exercise. WHEN no suitable exercise exists, the system SHALL omit the offer rather than invent one.

#### Scenario: Correction closes with a practice offer
- **GIVEN** a learner referencing a wrong attempt on a concept for which curriculum exercises exist
- **WHEN** the correction reply is generated
- **THEN** the reply concludes by offering a specific existing practice exercise on that concept

#### Scenario: No suitable exercise exists
- **GIVEN** a wrong attempt on a concept with no other available exercise
- **WHEN** the correction reply is generated
- **THEN** no practice exercise is offered and none is fabricated, and the remainder of the correction is returned unchanged

### Requirement: Error-correction grounding is explicit, not inferred from free text
The system SHALL only apply exercise-attempt grounding when a message explicitly includes an `exercise_attempt_id`, and SHALL NOT attempt to infer that a free-text message is describing a wrong answer.

#### Scenario: Free-text description of a mistake without an attempt id
- **GIVEN** a learner describes being confused about an exercise in plain text but does not include an `exercise_attempt_id`
- **WHEN** they send that message to Lucy
- **THEN** Lucy responds using ordinary curriculum grounding (if any) without attempting to look up or guess which exercise attempt they mean
