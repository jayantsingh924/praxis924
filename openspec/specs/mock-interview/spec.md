# Mock Interview Specification

## Purpose
Provide learners with an AI-driven mock technical interview scoped to a chosen subject and difficulty level. The interview runs as a series of progressive questions and ends with an AI-produced scorecard out of 100 plus written feedback. The feature is intentionally stateless on the server: there are no interview DB tables, and the client holds and replays the full transcript on every request through a single `POST /api/v1/interview/turn` endpoint.

## Requirements

### Requirement: Start and continue an interview scoped to a subject and level
The system SHALL drive a mock interview through a single authenticated endpoint `POST /interview/turn`, whose request body carries `subject` (required, non-empty string), `level` (one of `basic`, `intermediate`, `advanced`; defaults to `basic`), and `history` (an ordered list of `{role, content}` turn messages, defaulting to empty). Questions and evaluation SHALL be framed around the supplied `subject` and `level`. The learner-facing UI SHALL derive the subject from the framework's lesson titles when available.

#### Scenario: Beginning a new interview with empty history
- **GIVEN** an authenticated learner who has selected a subject and difficulty level
- **WHEN** the client calls `POST /interview/turn` with that `subject`, `level`, and an empty `history`
- **THEN** the system SHALL treat it as the first turn and return the first interviewer question scoped to that subject and level

#### Scenario: Continuing an interview mid-session
- **GIVEN** an in-progress interview with a partial transcript containing fewer than the total number of answers
- **WHEN** the client calls `POST /interview/turn` replaying that transcript in `history`
- **THEN** the system SHALL return the next progressive question that builds on the candidate's previous answers

### Requirement: Stateless turn model driven by the replayed transcript
The system SHALL persist no interview state between requests and SHALL determine the current position in the interview solely from the `history` the client replays on each call. It SHALL count answered questions as the number of `history` messages with role `user` and compute the next question number as answered + 1. The `history` convention SHALL be that role `assistant` denotes an interviewer question and role `user` denotes a candidate answer.

#### Scenario: Server derives progress from the transcript only
- **GIVEN** two independent requests carrying the same replayed `history`
- **WHEN** each request is processed
- **THEN** the system SHALL derive the same answered count and next question number without relying on any stored session

#### Scenario: Answered count drives the flow
- **GIVEN** a `history` containing one candidate answer (one `user` message)
- **WHEN** `POST /interview/turn` is called with a total of 3 questions configured
- **THEN** the system SHALL treat one question as answered and produce question number 2

### Requirement: Interviewer asks the next question when the interview is not complete
When the number of answered questions is below the configured total (3), the system SHALL generate exactly one focused next question via the LLM service and return an `InterviewTurnResponse` with `done=false`, the current `qnum`, the `total`, and the question text in `message`. The LLM prompt SHALL instruct a single question at a time with no preamble, commentary, or scoring, building progressively on prior answers. When no LLM provider is available, the system SHALL return a deterministic placeholder question instead of failing.

#### Scenario: Returning the next question
- **GIVEN** an interview where fewer than 3 questions have been answered
- **WHEN** `POST /interview/turn` is called
- **THEN** the response SHALL have `done=false`, `message` set to the next question, and `qnum`/`total` reflecting progress

#### Scenario: No LLM provider configured
- **GIVEN** the LLM service reports it is unavailable
- **WHEN** the client requests the next question
- **THEN** the system SHALL still return a valid `message` containing a deterministic placeholder question referencing the subject and level

### Requirement: Score the interview out of 100 after the configured number of answers
When the count of answered questions reaches or exceeds the configured total (3), the system SHALL evaluate the full transcript via the LLM service and return an `InterviewTurnResponse` with `done=true`, `qnum` and `total` both equal to the total, an integer `score`, and textual `feedback`. The score SHALL be clamped to the range 0–100. Evaluation SHALL assess conceptual depth, correctness, and communication, and SHALL request strict JSON of the form `{"score": <int 0-100>, "feedback": <string>}`.

#### Scenario: Interview reaches the answer threshold
- **GIVEN** a replayed `history` containing 3 candidate answers
- **WHEN** `POST /interview/turn` is called
- **THEN** the response SHALL have `done=true`, `qnum=3`, `total=3`, an integer `score` in 0–100, and a `feedback` string

#### Scenario: Malformed or missing model output
- **GIVEN** the evaluation model returns no parseable JSON or an unparseable score
- **WHEN** the system builds the scorecard
- **THEN** it SHALL default the score to 0 (clamped to 0–100) and return non-empty feedback rather than erroring

### Requirement: Return a scorecard consumable by the client
The system SHALL return the interview result in the `InterviewTurnResponse` shape (`done`, `qnum`, `total`, optional `message`, optional `score`, optional `feedback`) so the learner UI can present a live question view while active and an overall `score`/100 with written evaluation when done. On the final turn `message` SHALL be absent and `score`/`feedback` SHALL be present; on non-final turns `score`/`feedback` SHALL be absent and `message` SHALL be present.

#### Scenario: Client renders the completed scorecard
- **GIVEN** a `done=true` response with `score` and `feedback`
- **WHEN** the learner UI receives it
- **THEN** it SHALL switch to the completion view and display the `score` out of 100 alongside the `feedback` text

#### Scenario: Client renders an active question turn
- **GIVEN** a `done=false` response with a `message` and `qnum`/`total`
- **WHEN** the learner UI receives it
- **THEN** it SHALL append the interviewer question to the transcript and show progress as `qnum`/`total`
