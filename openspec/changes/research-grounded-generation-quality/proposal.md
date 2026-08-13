# Research-Grounded Generation Quality (Phase 2)

## Why

Phase 1 ([`research-augmented-generation`](../research-augmented-generation/)) proved that the
**input** to generation can be transformed: a dataset-less Learning Path went from a 537-character
`raw_content` seed to 10,013 characters of licensed, version-pinned documentation evidence across
its four sections, with 12 citations and zero scope leakage.

The **output** barely moved. That is the whole reason this change exists, and it is measured rather
than assumed. Baseline, from a real research-grounded draft of `Request Bodies with Pydantic`
(lesson `aae287a3-2321-4d39-8f18-6e4c669668b4`, draft `3534e4b8-fedd-4fad-a105-27856de14a73`, pack
`4b8ee3be-9d8d-4838-8c44-2dfd2b3ea97e` pinned to `0.115`, 51 chunks):

| Signal | Baseline |
|---|---|
| Version strings in the output | **none** — while the pack is pinned to `0.115` |
| `uv add` vs `pip install` mentions | **1 vs 3** — while **3 evidence chunks contain `uv add`** |
| Practical Example | 2717 chars, canonical `class Item(BaseModel)` present ✅ |
| Citations | 12, all `method = research` ✅ |
| Sample MCQ | *"Which class is used to define typed request bodies?"* → `BaseModel` (pure recall) |
| Section sizes | main 3164 / practical 2717 / key_principles 1524 / summary 1056 = **8461** |

So the problem is no longer "the model has no knowledge". It is **"the model has the knowledge and
does not reliably use it."**

Two root causes were found by reading the code, and both are structural rather than stylistic:

1. **The version never reaches a prompt.** `llm_service.generate_section(...)` and
   `generate_exercises(...)` have no version parameter at all. Version fidelity did not fail because
   the model ignored the pin — **the model was never told the version.** A missing argument, not a
   wording problem.
2. **Evidence type is thrown away when the prompt is built.** Chunks carry `evidence_type`
   (`code` / `example` / `warning` / `api` / `best_practice` / `fact` / `reference`), but
   `_retrieve_evidence_step` flattens hits with `"\n\n---\n\n".join(h["chunk"].text …)`. The model
   receives an untyped blob and cannot tell a code unit from a warning from a passing remark.

**Stronger wording is expected NOT to fix this.** The prompts already say what we would be tempted
to say again — `llm_service.py:986` *"Base it strictly on this source material"*, and
`llm_service.py:1187` *"not generic textbook definitions … avoid questions like 'What is X?';
prefer 'Which decorator/command/line does Y?'"*. The section still rewrote the evidence's `uv` as
`pip`, and the MCQ produced exactly the recall shape that instruction warns against. Every change
here therefore names a **mechanism** — a passed parameter, a preserved boundary, a deterministic
gate — not an emphasis.

## What Changes

- **Version becomes visible to generation.** The pack's `pinned_version` is threaded into section
  and exercise generation context so the model can state and respect it.
- **Evidence keeps its structure.** Retrieved units are presented as labelled, bounded units
  carrying their `evidence_type`, instead of being concatenated into one anonymous string. This is
  the structural lever for faithful use.
- **Research-specific instructions are CONDITIONAL.** They apply only when research evidence is
  actually present. With no evidence, the prompt is byte-for-byte what it is today.
- **Practical Example preserves concrete implementation detail** present in code/example evidence —
  exact install commands, decorators, signatures — rather than paraphrasing them into generic
  equivalents. The `uv add` → `pip install` substitution is the canonical probe for this.
- **MCQ generation becomes evidence-anchored, enforced deterministically.** A question must tie to a
  specific detail found in the retrieved evidence (a command, decorator, behaviour, code line, or
  decision). A generic definition/recall question is rejected and the slot regenerated, using the
  same zero-token validator pattern that already rejects unanswerable and duplicate items — not a
  plea in the prompt.
- **Existing validators are extended, never replaced.** `validate_exercise_item`,
  `is_clean_exercise_item`, `questions_are_duplicates` and `find_duplicate_questions` keep their
  current contracts; new checks are additive findings.

### Deliberately NOT in this change

- Anything in Phase 1's scope. Phase 1 is 55/57 with only its CI tasks outstanding; this change does
  not touch retrieval, the research workflow, the source registry, or the admin surface.
- Raising `MAX_SOURCE_CHARS`. The per-prompt budget stays 3000.
- Changing what evidence is *collected* (Phase 1's concern) — only how it is *presented and used*.
- The deferred knowledge graph, curated blog sources, and Phase 3 connectors.

## Capabilities

### New Capabilities
- `research-grounded-authoring`: how generation consumes research evidence — version visibility,
  typed evidence presentation, conditional research instructions, and evidence-anchored exercise
  generation with its deterministic gate.

### Modified Capabilities
- `content-generation`: section and exercise generation gain version context and structured
  evidence when research evidence is present; behaviour with no evidence is unchanged.

## Impact

**Backend — modified**
- `services/llm_service.py`: `generate_section`, `improve_section` and `generate_exercises` gain
  version + structured-evidence context. ⚠️ These prompts are **shared** by research-grounded and
  seed-grounded generation, and **all 25 Learning Paths in the DB are currently dataset-less** — so
  every addition must be conditional on evidence being present, or it changes output for 24 paths
  that have none.
- `services/generation_workflow.py`: `_retrieve_evidence_step` returns typed units rather than a
  flattened string; section and slot loops pass version + units through.
- `services/exercise_validators.py`: an additive evidence-anchoring check.

**Contracts that must not move** — verified, not assumed
- 4 sections (`SECTION_PLAN`), the per-section review loop, `SCORE_THRESHOLD = 7`,
  `MAX_IMPROVE_ROUNDS = 2`
- `slot_key` as business identity, `target_count = 10`, the capability list
  (`test_exercise_identity_contract.py`)
- `(lesson_id, slot_key)` UPSERT — never delete-then-insert; learner attempt history stays attached
- **Draft-first** (owner rule, 2026-08-06): a published lesson receives a `LessonRevision` draft; an
  unpublished one is snapshotted before write-through
- `MAX_SOURCE_CHARS = 3000`, enforced per consumer
- Fail open: research unavailable / disabled / stale / not-ready ⇒ the exact existing path

**No schema change.** Everything needed is already stored by Phase 1.

**Acceptance** — the same lesson, regenerated research-enabled, compared against the baseline table
above, reporting **actual before/after text**. Passing tests are not evidence of improvement.
