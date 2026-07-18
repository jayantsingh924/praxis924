## ADDED Requirements

### Requirement: Exercises carry a stable slot key independent of their content

Each `Exercise` SHALL carry a `slot_key` that identifies its position in the lesson's exercise plan, unique per `(lesson_id, slot_key)`. The key SHALL be derived positionally from the planned slot — its exercise type and ordinal within that type — and SHALL NOT be derived from the question text, the answer, the learning objective, or `order_index`.

The key exists so that regenerating a lesson's content does not change which exercise a learner's history refers to.

#### Scenario: Slot key survives a content rewrite

- **GIVEN** a lesson whose slot `mcq:03` holds the question "What does `len()` return?"
- **WHEN** the lesson is regenerated and slot `mcq:03` now holds a differently-worded question
- **THEN** the `Exercise` row for `mcq:03` retains its primary key and its `slot_key`
- **AND** no `Exercise` row for that lesson is deleted and re-inserted

#### Scenario: Slot key is not derived from mutable content

- **GIVEN** an exercise at slot `mcq:03`
- **WHEN** its question text, answer, or planned learning objective changes
- **THEN** its `slot_key` is unchanged

#### Scenario: Reordering exercises does not change identity

- **GIVEN** an admin reorders a lesson's exercises via `PATCH /admin/content/{content_id}/exercises/reorder`
- **WHEN** the new `order_index` values are persisted
- **THEN** every affected exercise keeps its existing `slot_key`

#### Scenario: Slot keys are unique within a lesson

- **GIVEN** a generation run that produces a plan
- **WHEN** exercises are persisted
- **THEN** no two exercises for the same lesson share a `slot_key`

### Requirement: The exercise plan is deterministic within a durable run

The system SHALL compute the exercise plan inside a checkpointed workflow step, so that a workflow resumed after interruption reuses the plan recorded at its first execution rather than recomputing it.

Because plan input comes from an LLM metadata call, recomputation can legitimately yield a different set of learning objectives. Once slot keys are identity, a re-planned run would remap learner history onto the wrong slots.

#### Scenario: Resumed workflow reuses its original plan

- **GIVEN** a generation workflow that completed exercise planning and then crashed
- **WHEN** DBOS resumes the workflow
- **THEN** the recorded plan is replayed from the checkpoint
- **AND** no new metadata-extraction or planning LLM call is made for that run

#### Scenario: Plan shape changes are caught, not silently absorbed

- **GIVEN** the planner's target exercise count or capability set is changed in code
- **WHEN** the test suite runs
- **THEN** a test fails, flagging that slot keys are load-bearing and require a migration strategy

### Requirement: Exercises record the learning objective they were planned against

Each `Exercise` SHALL persist the `objective` string from the `ExerciseSlot` it was generated for. `plan_exercises` already maps slots round-robin across the lesson's learning objectives for coverage; that value SHALL be stored rather than discarded.

This requirement introduces a column, not an entity. Learning objectives remain plain strings on the exercise.

#### Scenario: Objective is persisted with the exercise

- **GIVEN** the planner assigns slot `mcq:03` the objective "Understand list indexing"
- **WHEN** the generated exercise for that slot is persisted
- **THEN** the `Exercise` row stores `objective = "Understand list indexing"`

#### Scenario: Missing objective does not block persistence

- **GIVEN** a plan slot with an empty objective
- **WHEN** the exercise is persisted
- **THEN** the exercise is stored with a null or empty objective and generation continues
