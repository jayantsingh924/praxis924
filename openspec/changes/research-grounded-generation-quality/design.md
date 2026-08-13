## Context

Phase 1 delivered evidence; it did not change what the model does with it. The gap is measured, on a
real research-grounded draft of `Request Bodies with Pydantic` (pack pinned `0.115`, 51 chunks,
12 citations):

- **version strings in the output: none**
- **`uv add` 1 mention vs `pip install` 3**, while **3 evidence chunks contain `uv add`**
- practical example: canonical `class Item(BaseModel)` present — a genuine, traceable gain
- sample MCQ: *"Which class is used to define typed request bodies?"* → `BaseModel`
- sections: 3164 / 2717 / 1524 / 1056 = 8461 chars (net −146 vs the seed-grounded version)

So one criterion clearly improved (example fidelity), one is flat (depth), and two failed outright
(version, MCQ quality).

Constraints that shape every decision below:

- **The prompts are shared.** `generate_section`, `improve_section` and `generate_exercises` serve
  research-grounded *and* seed-grounded generation, and **all 25 Learning Paths in the database are
  currently dataset-less**. Anything added unconditionally changes output for 24 paths that have no
  evidence to follow.
- **The instructions we would add already exist and are already ignored.** `llm_service.py:986`
  says *"Base it strictly on this source material"*. `llm_service.py:1187` says *"not generic
  textbook definitions … avoid questions like 'What is X?'; prefer 'Which decorator/command/line does
  Y?'"*. The section rewrote `uv` as `pip` anyway; the MCQ produced the exact banned shape anyway.
- **`MAX_SOURCE_CHARS = 3000` is a contract**, not a knob. The source is re-sent in every section and
  exercise prompt — roughly 40–50 LLM calls per lesson.
- **Draft-first, `slot_key`, `target_count = 10` and the UPSERT are load-bearing.** They protect
  authored work and learner attempt history.
- **`pytest` cannot run in the runtime image** (`.dockerignore` excludes `app/tests/`), so behavioural
  assertions are executed against the real modules and pytest files are CI-pending.

## Goals / Non-Goals

**Goals:**
- Make the pinned version visible to generation so version fidelity becomes possible at all.
- Preserve evidence structure (unit boundaries + `evidence_type`) into the prompt.
- Preserve concrete implementation details from code/example evidence — the `uv`/`pip` case.
- Make MCQ evidence-anchoring a **deterministic gate**, not a prompt request.
- Keep seed-grounded generation byte-for-byte unchanged, and prove it.
- Report before/after **text**, not test counts.

**Non-Goals:**
- Anything in Phase 1's scope: retrieval, ranking, the research workflow, the source registry, the
  admin surface. Phase 1 is 55/57 and independent.
- Raising `MAX_SOURCE_CHARS`.
- Changing what evidence is collected — only how it is presented and used.
- Making lessons longer. Depth was flat in the baseline; this change targets *fidelity*, and a longer
  lesson is not the same thing as a better one.
- Any schema change. Everything needed is already stored.

## Decisions

### D1 — Version is a parameter, not a paragraph

Add `pinned_version` to `generate_section`, `improve_section` and `generate_exercises`, and render it
in the prompt only when set.

*Why first and why separately:* this is the one failure with an unambiguous mechanical cause. The
model was never told the version, so no amount of instruction could have helped. It is also the
cheapest change in the set and the easiest to verify — the probe is "does a version string appear
where the evidence is version-specific". Keeping it as its own task means its result is not confounded
with the harder, lower-confidence work.

*Why the improve pass too:* the improve call currently receives the same evidence as the draft (a
Phase 1 decision). If it did not also receive the version, a rewrite could quietly reintroduce
another version's behaviour after the draft got it right.

### D2 — Evidence travels as labelled units, not a joined string

`_retrieve_evidence_step` currently returns `"\n\n---\n\n".join(h["chunk"].text …)`. It will instead
return the units with their `evidence_type`, and the prompt will render them as labelled blocks.

*Why this is the structural lever:* the type is already computed and stored — Phase 1's normaliser
classifies every unit — and then discarded at the last step before the model sees it. The model is
asked to "use the code from the source" while being handed a blob in which nothing is marked as code.
Labelling costs a few characters per unit and turns an implicit instruction into an explicit
structure.

*Cost:* labels consume budget. They count against the 3000-char cap (spec'd), so a label-heavy
assembly means marginally less evidence text. That is the right trade: 6 units × ~12 chars of label is
under 1% of the budget.

*Alternatives:* separate prompt fields per type — rejected, it multiplies the prompt surface and the
four consumers already differ; or asking the model to infer type — rejected, we already know it.

### D3 — Research instructions are conditional, keyed on evidence presence

The prompt gains a research block only when the caller passes evidence units. No units ⇒ no block ⇒
the prompt string is what it is today.

*Why:* 25/25 paths are dataset-less. An unconditional "follow the cited evidence and state its
version" instruction would reach every one of them, where there is no evidence and no version — an
invitation to invent both. This is also what makes the change safely mergeable: the blast radius is
exactly the set of paths that have a pack, which is currently one.

*How it will be verified:* by asserting the assembled prompt for a no-evidence call is byte-identical
to the pre-change prompt, not by reasoning that it should be.

### D4 — Evidence anchoring is a deterministic gate in `exercise_validators.py`

A new additive check: when evidence is supplied, the question or answer must contain a token that
appears in that evidence and is not a generic English word — an identifier, decorator, command,
parameter, or code span. Failure is a finding; `_gen_one_valid_slot` already retries a rejected slot
up to three times, so a rejected item is regenerated with the question added to the anti-repeat list.

*Why deterministic:* the prompt already asks for this and is ignored. The codebase's own precedent is
decisive here — `exercise_validators.py` rejects duplicate options, unparseable code and reworded
duplicates at **zero token cost**, and the exercise audit was deliberately left advisory because an
LLM reviewer "has been observed asserting confident falsehoods". A gate we can compute is worth more
than a gate we ask for.

*Why token-overlap and not an LLM judge:* free, reproducible, and testable. It is a *necessary*
condition, not a sufficient one — a question mentioning `BaseModel` could still be shallow. That is
accepted: this gate removes the clearly-generic floor, and it must not be oversold as measuring
question quality.

*Failure mode to respect:* an over-strict gate starves slots. `_gen_one_valid_slot` gives up after
three attempts and `_upsert_slot_exercise` then leaves any existing exercise untouched — so the worst
case is "no new exercise for this slot", never a lost one. Rejection counts must be logged so a gate
that rejects everything is visible rather than looking like a thin lesson.

### D5 — Concrete-detail preservation is prompted, and probed rather than gated

For the `uv` → `pip` class of substitution the mechanism is: the unit is labelled `code`, and the
research block instructs that commands and signatures inside `code` units be reproduced verbatim
rather than substituted.

*Why not a gate:* a deterministic "output must contain every command from the evidence" check would
be wrong. Evidence legitimately contains commands a given section should not use, and a section may
correctly omit setup entirely. So this one is prompt-side, and its result is **measured by the
`uv`/`pip` probe** rather than enforced. If the probe still fails after D2 + D5, that is a real
finding and the honest conclusion is that prompt-side fidelity has a ceiling — not something to paper
over with stronger wording.

*This is the lowest-confidence item in the change and is labelled as such.*

### D6 — Depth is explicitly not a target

The baseline was 146 characters *shorter* with research than without. No task in this change tries to
make lessons longer.

*Why:* length is not quality, and a "write more" instruction against 3000 characters of dense
documentation is exactly how a lesson becomes a research dump — which the baseline explicitly did not
become, and which would be a regression in readability. If depth is wanted later it is a separate
question about section instructions and lesson scope, not about evidence.

### D7 — One lesson, measured against a recorded baseline

Acceptance regenerates `Request Bodies with Pydantic` and compares against the recorded numbers,
quoting actual text.

*Why one lesson:* the baseline exists for exactly this lesson, with a known pack and known evidence.
A second lesson would need its own baseline before it proved anything. *Why quote text:* every
criterion here except prompt size is a judgement about content, and a passing assertion about a
character count is not evidence that a lesson got better.

## Risks / Trade-offs

- **Conditional blocks silently stop being applied** (a refactor drops the flag) → assert the
  research block IS present for an evidence-bearing call and ABSENT for a no-evidence one; both
  directions, or only the harmless direction gets tested.
- **The anchoring gate over-rejects and starves slots** → count and log rejections per run; cap the
  effect by relying on the existing 3-attempt retry and the "keep the existing exercise" behaviour of
  `_upsert_slot_exercise`. Report the rejection rate in acceptance, not just the pass.
- **Token-overlap anchoring is gameable** → a question can name `BaseModel` and still be shallow.
  Accepted and stated: this raises the floor, it does not measure quality. Do not report it as
  "MCQ quality improved" unless the before/after text shows it.
- **Labels consume prompt budget** → bounded by the same 3000-char cap, spec'd and asserted.
- **Prompt changes leak into seed-grounded paths** → the highest-consequence risk, since 24 paths have
  no evidence. Mitigated by D3 and a byte-identity assertion on the no-evidence prompt.
- **Version context invites invented versions** → the instruction must be "be consistent with this
  version", never "mention the version". A lesson stating a version the evidence never mentioned is
  worse than one stating none. Probe for fabricated version strings, not just for their presence.
- **Draft-first regression** → this change edits the loops above the persistence steps again. Same
  mitigation as Phase 1 Group 5: assert all `lesson_is_published` / `save_draft` / `snapshot_lesson`
  call sites, and assert live sections are byte-identical after a published-lesson run.

## Migration Plan

No schema change, no data migration. Sequenced so each step is independently revertable and the
riskiest work lands last:

1. **D1 — version parameter.** Additive keyword arguments, rendered only when set. Verify a
   no-version call produces the pre-change prompt byte-for-byte.
2. **D2 — typed units.** Change `_retrieve_evidence_step`'s return shape and the assembly. Verify the
   cap still holds and that untyped (upload) chunks still work.
3. **D3 — conditional research block.** The prompt gains its research section. Verify both directions
   of the conditional.
4. **D4 — anchoring gate.** Additive validator + wire into the slot loop. Verify existing validator
   contracts are untouched and that a starved slot keeps its existing exercise.
5. **D5 — concrete-detail instruction.** Prompt-side only.
6. **Acceptance.** Regenerate the baseline lesson; report before/after text.

**Rollback:** steps 1–3 and 5 revert by removing the conditional block and the parameters — with no
research pack the code paths are already inert. Step 4 reverts by removing one validator call. The
Phase 1 kill switches (`RESEARCH_ENABLED=false`, per-pack `is_disabled`) also disable this entire
change's effect without a deploy, because every part of it is gated on evidence being present.

## Open Questions

- **Does version context actually change output, or does it need to be in the section *instructions*
  rather than the context header?** D1 assumes rendering it is enough. If the probe shows no version
  in the output, the next lever is the per-section instruction text — decide after measuring, not now.
- **What token classes count as "specific" for anchoring?** The starting rule is code spans,
  identifiers with a dot or underscore, `@decorators`, and CLI-looking tokens. The false-reject rate on
  real evidence is unknown until measured on this lesson's ten slots.
- **Should the anchoring gate also apply to the audit stage?** `review_exercises` is advisory by
  design (an LLM reviewer that has been wrong). Adding a deterministic anchoring finding there is
  plausible and out of scope here.
- **Is `pip` vs `uv` a fidelity failure or a house-style preference?** Treated as fidelity: the lesson
  claims to be grounded in a source that says `uv`. If the owner prefers `pip` house-wide, the honest
  fix is to say so in the section instructions, not to let the model drift from its citation.
