# Content Generation Specification (delta)

## ADDED Requirements

Deliberately **ADDED**, not MODIFIED. Phase 1
([`research-augmented-generation`](../../../research-augmented-generation/specs/content-generation/spec.md))
already carries a MODIFIED delta on *"Grounded source capped at MAX_SOURCE_CHARS"* and is not yet
archived. Two changes modifying the same requirement would collide at archive time, and the later
one would silently lose the earlier one's detail. These are new, independent requirements instead.

### Requirement: Generation contracts are unchanged by evidence-quality work
Changes to how evidence is presented or used SHALL NOT alter the generation engine's structural
contracts. Specifically the four-section plan, the per-section review loop with `SCORE_THRESHOLD` (7)
and `MAX_IMPROVE_ROUNDS` (2), the planned exercise `slot_key` values, `target_count` (10), the
capability list, and the `(lesson_id, slot_key)` UPSERT persistence SHALL all remain as they are.
Learner exercise attempts SHALL remain attached across regeneration.

#### Scenario: The section plan and review loop survive
- **WHEN** a lesson is generated with typed evidence and version context
- **THEN** four sections are produced, each scored, and each improved at most twice before the
  score threshold is accepted

#### Scenario: Exercise identity survives
- **WHEN** exercises are generated with the evidence-anchoring gate active
- **THEN** slot keys are unchanged, ten slots are planned, persistence is an UPSERT on
  `(lesson_id, slot_key)`, and no exercise row is deleted

#### Scenario: A rejected item does not remove an existing exercise
- **GIVEN** a slot that already holds an exercise a learner has attempted
- **WHEN** every regeneration attempt for that slot fails the anchoring check
- **THEN** the existing exercise is left in place and the learner's attempts stay attached

### Requirement: Draft-first is unchanged by evidence-quality work
The draft-first rule SHALL continue to hold exactly as it does today: a **published** lesson receives
generated content as a `LessonRevision` draft for an author to review, and an **unpublished** lesson
is snapshotted before write-through. Improving evidence fidelity SHALL NOT be treated as grounds for
writing to a published lesson directly.

#### Scenario: A published lesson still produces a draft
- **GIVEN** a published lesson grounded by research evidence with version context and typed units
- **WHEN** generation runs
- **THEN** the output is stored as a draft and the live `LessonSection` rows are byte-identical to
  before the run

#### Scenario: An unpublished lesson is still snapshotted first
- **GIVEN** an unpublished lesson
- **WHEN** generation overwrites its sections
- **THEN** a snapshot of the prior content exists, so the run is undoable

### Requirement: The per-prompt source budget is unchanged
Each consumer's evidence SHALL remain capped at `MAX_SOURCE_CHARS` (3000) characters. Presenting
evidence as labelled units SHALL NOT be used as a reason to raise the cap: the source is re-sent in
every section and exercise prompt, so the cap is what keeps a lesson inside provider
tokens-per-minute limits.

#### Scenario: Type labels count against the budget
- **WHEN** typed units are assembled for a prompt
- **THEN** the assembled text including its labels is at most 3000 characters

#### Scenario: No consumer exceeds the cap
- **WHEN** a lesson is generated with research evidence
- **THEN** no section prompt and no exercise prompt receives more than 3000 characters of source

### Requirement: Fail-open behaviour is unchanged
Generation SHALL follow the existing dataset-or-`raw_content` path, and SHALL still succeed, whenever
research evidence is unavailable, disabled, stale-only, not yet `ready`, or a retrieval error occurs.
No failure in the evidence-quality layer SHALL set `generation_status = failed`.

#### Scenario: No pack falls back with unchanged prompts
- **GIVEN** a framework with no research pack
- **WHEN** a lesson is generated
- **THEN** grounding uses the existing path, the prompts carry no research-specific instruction, and
  the lesson reaches `generated`

#### Scenario: A disabled pack reverts everything
- **GIVEN** a framework whose research pack is disabled
- **WHEN** a lesson is generated
- **THEN** no evidence is retrieved, no version context is added, the anchoring check does not run,
  and generation succeeds
