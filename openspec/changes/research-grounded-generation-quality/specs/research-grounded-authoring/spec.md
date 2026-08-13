# Research-Grounded Authoring Specification (delta)

## ADDED Requirements

### Requirement: The pinned version is visible to generation
The system SHALL pass the research pack's `pinned_version` into section generation, section
improvement, and exercise generation whenever research evidence grounds that consumer. When the
evidence states behaviour that is version-specific, generated content SHALL be consistent with the
pinned version and SHALL NOT silently present a different version's behaviour as current.

This exists because the version currently never reaches a prompt at all: `generate_section` and
`generate_exercises` take no version argument, so version fidelity fails for want of an argument
rather than for want of instruction.

#### Scenario: Version reaches the section prompt
- **GIVEN** a lesson grounded by a research pack pinned to a version
- **WHEN** a section is generated
- **THEN** that version is present in the generation context passed to the LLM

#### Scenario: The improve pass sees the same version as the draft
- **GIVEN** a section that scored below the review threshold and is being improved
- **WHEN** the improvement call is made
- **THEN** it receives the same pinned version as the original draft, so a rewrite cannot
  reintroduce a different version's behaviour

#### Scenario: Exercise generation receives the version
- **WHEN** an exercise slot is generated from research evidence
- **THEN** the pinned version is present in that call's context

#### Scenario: No version is passed when there is no pack
- **GIVEN** a lesson with no research evidence
- **WHEN** a section is generated
- **THEN** no version context is added and the prompt is unchanged from its pre-change form

### Requirement: Retrieved evidence keeps its type and unit boundaries
The system SHALL present retrieved evidence to the LLM as discrete units, each labelled with its
`evidence_type` (one of `fact`, `example`, `code`, `warning`, `api`, `best_practice`, `reference`),
rather than as a single concatenated string. Unit boundaries SHALL be preserved so the model can tell
one piece of evidence from another.

Concatenation is the current behaviour and is the structural cause of unfaithful use: the model
receives an anonymous blob and cannot distinguish a code sample from a warning from an aside.

#### Scenario: Evidence units are labelled by type
- **GIVEN** retrieved evidence containing a `code` unit and a `warning` unit
- **WHEN** the generation context is assembled
- **THEN** each unit is presented with its type, and the two are separately identifiable

#### Scenario: The per-prompt budget is unchanged
- **WHEN** typed units are assembled for any consumer
- **THEN** the total evidence passed to that prompt is at most `MAX_SOURCE_CHARS` (3000) characters,
  exactly as before — labelling SHALL NOT be used to justify a larger budget

#### Scenario: Untyped evidence still works
- **GIVEN** chunks with no `evidence_type` (an admin-uploaded dataset)
- **WHEN** the generation context is assembled
- **THEN** they are presented without a type label and generation proceeds normally

### Requirement: Research-specific instructions apply only when evidence is present
Any instruction that refers to cited evidence, its versions, or its concrete details SHALL be added
to a prompt ONLY when research evidence actually grounds that consumer. With no research evidence the
prompt SHALL be byte-for-byte identical to its pre-change form.

This is not defensiveness. `generate_section` and `generate_exercises` are shared by research-grounded
and seed-grounded generation, and every Learning Path in the system is currently dataset-less — so an
unconditional instruction would change output for paths that have no evidence to follow, where the
instruction is at best noise and at worst a prompt to invent citations.

#### Scenario: Seed-grounded generation is unchanged
- **GIVEN** a lesson whose framework has no research pack
- **WHEN** its sections and exercises are generated
- **THEN** the prompts contain no evidence-related, version-related or citation-related instruction,
  and are identical to the pre-change prompts

#### Scenario: Research-grounded generation gains the instructions
- **GIVEN** a lesson grounded by a ready research pack
- **WHEN** its sections are generated
- **THEN** the evidence-fidelity and version instructions are present

#### Scenario: A pack that stops being usable reverts the prompt
- **GIVEN** a lesson previously grounded by a pack that is now disabled, stale-only, or not ready
- **WHEN** generation runs and falls back to the existing grounding path
- **THEN** the research-specific instructions are absent again

### Requirement: Concrete implementation details in evidence are preserved
Generated content SHALL reproduce concrete implementation details that appear in code or example
evidence — an exact install command, decorator, function signature, parameter name, or CLI
invocation — rather than substituting a generic equivalent.

The canonical probe is an observed defect: three evidence chunks contained `uv add "fastapi[standard]"`
and the generated section wrote `pip install fastapi uvicorn` three times. Both work, but only one is
what the cited source says, and a learner who follows the lesson diverges from the documentation it
claims to be grounded in.

#### Scenario: The install command from evidence survives into the lesson
- **GIVEN** evidence whose setup instructions use a specific package-manager command
- **WHEN** the Practical Example section is generated
- **THEN** it uses that command, not a different package manager's equivalent

#### Scenario: Decorators and signatures are not paraphrased
- **GIVEN** code evidence showing a specific decorator and handler signature
- **WHEN** the Practical Example is generated
- **THEN** the decorator and signature match the evidence

#### Scenario: Absent detail is not invented
- **GIVEN** evidence that does not specify an install command
- **WHEN** the section is generated
- **THEN** no specific command is presented as coming from the source

### Requirement: MCQ questions are anchored to specific evidence, enforced deterministically
When an exercise slot is grounded by research evidence, the generated question SHALL be anchored to a
specific detail present in that evidence — a command, decorator, API name, parameter, behaviour, code
line, or documented decision. A generic definition or recall question ("What is X?", "Which class
is used to…") SHALL be rejected and the slot regenerated.

Enforcement SHALL be a deterministic check, not a prompt instruction alone. The prompt already
demands this and is already ignored: it says *"not generic textbook definitions … avoid questions
like 'What is X?'"*, and the observed baseline question was *"Which class is used to define typed
request bodies?"*. A zero-token check is also consistent with how unanswerable and duplicate items
are already rejected.

#### Scenario: A recall question is rejected and regenerated
- **GIVEN** research evidence for a slot
- **WHEN** the model returns a generic definition question
- **THEN** the item is rejected with a recorded reason and the slot is regenerated

#### Scenario: An evidence-anchored question is accepted
- **GIVEN** evidence containing a specific decorator or command
- **WHEN** the model returns a question referencing that detail
- **THEN** the item passes the anchoring check

#### Scenario: The check is skipped with no research evidence
- **GIVEN** a slot grounded only by the lesson's seed content
- **WHEN** an item is generated
- **THEN** the anchoring check does not apply, because there is no evidence to anchor to, and the
  existing accept gates are the only ones that run

#### Scenario: Repeated rejection leaves the slot empty rather than storing junk
- **GIVEN** a slot whose every attempt fails the anchoring check
- **WHEN** the retry budget is exhausted
- **THEN** the slot keeps any existing exercise and no unanchored item is persisted, matching the
  existing behaviour for slots that cannot produce a valid item

### Requirement: Existing exercise validators keep their contracts
New checks SHALL be additive to `services/exercise_validators.py`. The existing behaviour of
`validate_exercise_item`, `is_clean_exercise_item`, `questions_are_duplicates` and
`find_duplicate_questions` SHALL be preserved — duplicate and near-duplicate detection, unanswerable
items, equivalent options, and unparseable code options SHALL continue to be rejected exactly as they
are today.

#### Scenario: Duplicate detection still rejects a reworded repeat
- **WHEN** a slot produces a question that is a rewording of one already kept
- **THEN** it is rejected, as before

#### Scenario: Unanswerable items are still rejected
- **WHEN** an item has a blank answer, or an MCQ answer matching none of its options
- **THEN** it is rejected, as before

#### Scenario: A new finding does not suppress an existing one
- **GIVEN** an item that is both unanchored and a duplicate
- **WHEN** it is validated
- **THEN** both findings are reported, and the item is rejected
