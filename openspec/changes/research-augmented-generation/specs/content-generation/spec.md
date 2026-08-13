# Content Generation Specification (delta)

## MODIFIED Requirements

### Requirement: Grounded source capped at MAX_SOURCE_CHARS
The system SHALL build the grounding `source` for each lesson from retrieved chunks when the framework has data (top-K via retrieval, K=6), falling back to the lesson's `raw_content` when no chunks are available, and SHALL truncate each assembled source to `MAX_SOURCE_CHARS` (3000) characters before sending it in section/exercise prompts. `MAX_SOURCE_CHARS` SHALL NOT be raised by this change: the source is re-sent in every section prompt and every exercise prompt, so the cap is what keeps a lesson within provider tokens-per-minute limits.

When a research pack is available for the framework, the system SHALL retrieve evidence **per consumer** rather than assembling one flat source reused across the whole lesson. Each of the four sections and each planned exercise slot SHALL retrieve its own chunks, using a retrieval query built from that consumer's own intent — the section's label and instructions, or the slot's learning objective — and biased toward the evidence types that consumer needs (for example concept-bearing types for Main Explanation, `code` and `example` for Practical Example). Each retrieved source SHALL independently be capped at `MAX_SOURCE_CHARS`.

The workflow SHALL record the union of all chunks retrieved during the run as `LessonCitation` rows (replaced wholesale per run) and store the retrieved chunk count on the `GenerationRun`. Each citation SHALL preserve `score` as the raw cosine similarity and SHALL record the composite rank in a separate column, and SHALL record the retrieval `method` — including the `research` method for research-pack hits — so the citation surface cannot mislabel a research hit as a plain vector hit.

#### Scenario: Large dataset is truncated before prompting
- **GIVEN** a framework with a dataset whose retrieved chunks exceed 3000 characters
- **WHEN** the grounding step assembles the source
- **THEN** the source passed to the LLM is truncated to 3000 characters and the retrieved chunks are stored as the lesson's citations

#### Scenario: No dataset falls back to raw content
- **GIVEN** a framework with no linked dataset and no research pack
- **WHEN** the grounding step runs
- **THEN** the source is taken from the lesson's `raw_content`, capped at 3000 characters

#### Scenario: Each section retrieves its own evidence
- **GIVEN** a lesson in a path with a `ready` research pack
- **WHEN** the four sections are generated
- **THEN** each section's prompt carries evidence retrieved for that section's own intent, each independently capped at 3000 characters, and no prompt receives the whole pack

#### Scenario: Practical Example is biased toward code evidence
- **GIVEN** a research pack containing both prose and `code` / `example` evidence units
- **WHEN** the Practical Example section is generated
- **THEN** its retrieved evidence is biased toward `code` and `example` units

#### Scenario: Each exercise slot retrieves for its own objective
- **GIVEN** a planned set of exercise slots whose objectives differ
- **WHEN** each slot's exercise is generated
- **THEN** each slot's prompt carries evidence retrieved for that slot's objective, capped at 3000 characters

#### Scenario: Per-consumer retrieval does not raise the per-prompt budget
- **GIVEN** a lesson generated from a research pack
- **WHEN** any single prompt is assembled
- **THEN** the source portion of that prompt is at most `MAX_SOURCE_CHARS` (3000) characters, unchanged from before this change

#### Scenario: Citations record every chunk used across the run
- **GIVEN** per-consumer retrieval surfaced different chunks for different sections and slots
- **WHEN** the run finishes
- **THEN** `LessonCitation` rows cover the union of chunks used, each carrying its raw similarity `score`, its composite rank in a separate column, and its retrieval `method`

#### Scenario: Generation engine behavior is otherwise unchanged
- **GIVEN** a lesson generated with per-consumer retrieval
- **WHEN** the run completes
- **THEN** the four-section plan, the per-section review loop and score threshold, the planned slot keys, `target_count = 10`, and the `(lesson_id, slot_key)` UPSERT persistence are all unchanged, and no learner exercise attempt is detached

### Requirement: Research grounding does not grant AI write authority over published work
Research grounding SHALL change only the evidence a prompt carries, never who may overwrite a lesson. The draft-first rule SHALL continue to hold for research-grounded generation exactly as it does today: a **published** lesson SHALL receive generated sections and exercises as a `LessonRevision` draft for an author to review, leaving live content untouched, and an **unpublished** lesson SHALL be snapshotted before write-through. Improved evidence quality SHALL NOT be treated as grounds for applying generated content directly to a published lesson.

#### Scenario: Research-grounded generation on a published lesson produces a draft
- **GIVEN** a **published** lesson in a path with a `ready` research pack
- **WHEN** generation runs with per-consumer retrieval
- **THEN** the generated sections and exercises are stored as a `LessonRevision` draft, the live `LessonSection` rows are byte-identical to before the run, and no learner sees the proposed content until an author publishes it

#### Scenario: Research-grounded generation on an unpublished lesson snapshots first
- **GIVEN** an **unpublished** lesson in a path with a `ready` research pack
- **WHEN** generation runs and overwrites its sections
- **THEN** a `LessonRevision` snapshot of the prior content is created before the overwrite, so the run is undoable

#### Scenario: Per-consumer retrieval refactor preserves the publish branch
- **WHEN** the grounding and section/slot loops are rewired for per-consumer retrieval
- **THEN** the `lesson_is_published` branch, the draft-save path, and the snapshot call sites remain in effect, and a published lesson is never mutated in place

## ADDED Requirements

### Requirement: Research grounding never blocks or breaks generation
The system SHALL treat research grounding as an enhancement to generation, not a precondition for it. A missing, stale, failed, or disabled research pack SHALL cause generation to fall back to the existing grounding path rather than failing the lesson. A research-pack failure SHALL NOT set the lesson's `generation_status` to `failed`.

#### Scenario: Failed research does not fail the lesson
- **GIVEN** a research run that failed for a path
- **WHEN** a lesson in that path is generated
- **THEN** generation proceeds with dataset-or-`raw_content` grounding and the lesson reaches `generated`

#### Scenario: Stale pack still grounds when nothing better exists
- **GIVEN** a path whose only research pack is marked stale
- **WHEN** a lesson is generated
- **THEN** generation still uses that pack, and the run records that the evidence was stale so the lesson is diagnosable

#### Scenario: Disabled pack degrades to prior behavior
- **GIVEN** a path whose research pack has been disabled
- **WHEN** a lesson is generated
- **THEN** none of that pack's chunks are retrieved and grounding falls back to the dataset or `raw_content`
