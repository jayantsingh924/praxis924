## 0. Baseline — record before changing anything

- [x] 0.1 Re-capture the baseline for `Request Bodies with Pydantic` (lesson
  `aae287a3-2321-4d39-8f18-6e4c669668b4`, draft `3534e4b8-fedd-4fad-a105-27856de14a73`, pack
  `4b8ee3be-9d8d-4838-8c44-2dfd2b3ea97e` @ `0.115`) and save the **full text** of all four draft
  sections plus the sample MCQ to a file. Acceptance quotes this; a table of character counts is not
  a baseline for a judgement about content.
- [x] 0.2 Record the seven probes at their current values: version strings in output (`none`),
  `uv add` vs `pip install` (`1` vs `3`, with `3` evidence chunks containing `uv add`), practical
  example chars (`2717`) + canonical `class Item(BaseModel)` present (`true`), citations (`12`, all
  `method=research`), scope leaks (`0`), max consumer source chars (`≤3000`), section sizes
  (`3164/2717/1524/1056 = 8461`).
- [x] 0.3 Capture the **pre-change assembled prompt** for a no-evidence section call, byte-for-byte.
  Every "seed-grounded generation is unchanged" assertion later compares against this artefact.

## 1. Version visibility (D1) — highest confidence, done first and alone

- [x] 1.1 Add an optional `pinned_version` keyword to `llm_service.generate_section`,
  `improve_section` and `generate_exercises`. Render it in the prompt **only when set**.
- [x] 1.2 Word it as "be consistent with this version", never "mention the version". A lesson stating
  a version its evidence never mentioned is worse than one stating none.
- [x] 1.3 Thread `research["pinned_version"]` from `_ground_source_step` through the section loop, the
  improve call, and the slot loop in `generation_workflow.py`.
- [x] 1.4 Assert a call with no version produces a prompt byte-identical to the 0.3 artefact.
- [x] 1.5 Assert the improve pass receives the same version as the draft — otherwise a rewrite can
  reintroduce another version's behaviour after the draft got it right.

> **Group 0 + D1 done. 16 assertions, 0 failures.**
> Baseline artefacts written to `/app/uploads/p2_baseline/` (a Docker volume, so they persist):
> `draft_sections.md` (full text of all four sections, 8461 chars), `probes.json` (the seven
> probes at their pre-change values), and `prompt_no_evidence.txt` — the **real assembled
> prompt** for a no-evidence section call, captured by intercepting `_run_llm` rather than
> reconstructed.
>
> The load-bearing result is 1.4: with no version, the assembled prompt is **byte-identical**
> to that pre-change artefact — verified for an absent argument, an explicit `None`, and a
> whitespace-only string. 24 of 25 Learning Paths have no pack, so had that identity broken,
> this change would have silently altered generation for almost the whole platform.
>
> Wording is asserted, not just present: the block says "MUST be consistent with {version}"
> and explicitly forbids asserting a version the source does not state. "Mention the version"
> appears nowhere — a lesson stating a version its evidence never mentioned manufactures a
> checkable claim out of nothing, which is worse than stating none.

## 2. Typed evidence units (D2) — the structural lever

- [x] 2.1 Change `_retrieve_evidence_step` to return units carrying `evidence_type` alongside text,
  instead of `"\n\n---\n\n".join(...)`. Keep the return value small — ids, types, text — it is still a
  checkpointed DBOS step return.
- [x] 2.2 Assemble the prompt source as labelled blocks per unit, preserving boundaries.
- [x] 2.3 Enforce `MAX_SOURCE_CHARS` (3000) on the assembled text **including labels**. Labelling must
  not become a reason to raise the cap.
- [x] 2.4 Untyped chunks (admin uploads have no `evidence_type`) render without a label and still work.
- [x] 2.5 Assert: a `code` unit and a `warning` unit are separately identifiable in the assembled
  source, and total length ≤ 3000.

> **D2 + D3 done together. 31 assertions, 0 failures.**
> `_assemble_evidence` labels each unit (`[CODE]`, `[WARNING]`, `[FACT]`, …) and drops **whole
> units** once the 3000-char cap is reached — it never truncates mid-block, so the model never
> sees half a code sample. Labels count toward the cap. An untyped chunk (admin uploads have no
> `evidence_type`) renders with no label, so the upload path is unaffected.
>
> The base-source join at `_ground_source_step` was deliberately **left alone**: it also carries
> untyped upload chunks, and changing its separator would alter dataset-grounded grounding for a
> path this change is not about.
>
> 3.3 is the assertion that matters: after D1 **and** D2 **and** D3, the no-evidence prompt is
> still byte-identical to the Group 0 artefact. Both directions are asserted for all three
> consumers (section, improve, exercises) — a conditional tested only in the harmless direction
> is how it silently stops applying.

## 3. Conditional research block (D3) — protects the 24 dataset-less paths

- [x] 3.1 Add the evidence/version/fidelity instruction block to the prompts **only when evidence
  units are passed**. No units ⇒ no block.
- [x] 3.2 Assert BOTH directions: block **present** for an evidence-bearing call, **absent** for a
  no-evidence call. Testing only the harmless direction is how a conditional silently stops applying.
- [x] 3.3 Assert the no-evidence prompt is byte-identical to the 0.3 artefact — after tasks 1, 2 and 3
  are all in place, not just after task 3.
- [x] 3.4 Assert a lesson whose pack is disabled / stale-only / not-`ready` generates with no research
  block, no version context, and no anchoring gate. *(Asserted in 6.4, driving the exact dict
  `_ground_source_step` returns when research is unavailable: no `EVIDENCE —`, no `VERSION —`,
  and `validate_question_anchoring` returns `[]`.)*

## 4. Evidence-anchored MCQ gate (D4) — deterministic, additive

- [x] 4.1 Add an additive check to `services/exercise_validators.py`: with evidence supplied, the
  question or answer must contain a token that appears in the evidence and is not a generic English
  word — code spans, dotted/underscored identifiers, `@decorators`, CLI-looking tokens.
- [x] 4.2 Return it as a normal finding via `_finding(...)`, so `validate_exercise_item`'s shape is
  unchanged and a new finding never suppresses an existing one.
- [x] 4.3 Wire it into `_gen_one_valid_slot`, which already retries a rejected slot up to 3 times and
  appends the rejected question to the anti-repeat list. The gate applies **only** when the slot was
  grounded by research evidence.
- [x] 4.4 Assert the existing validator contracts are untouched: reworded duplicates, blank answers,
  MCQ answers matching no option, equivalent options and unparseable code options all still rejected.
- [x] 4.5 Assert a starved slot (every attempt rejected) leaves any existing exercise in place and
  persists nothing — `_upsert_slot_exercise`'s "skipped" path, so learner attempts survive.
- [x] 4.6 Log the per-run rejection count and reason. An over-strict gate that rejects everything must
  look different from a lesson that simply had little to ask about.
- [x] 4.7 Measure the false-reject rate on this lesson's ten slots against real evidence (design open
  question). Record it — a gate rejecting most valid questions is worse than no gate.

> **D4 done. 22 assertions, 0 failures. False-reject probe: 0 of 5.**
>
> ⚠️ **The design's own assumption was wrong, and measuring it first is what caught it.** D4
> proposed token-anchoring against the evidence. Probed against the actual baseline question —
> *"Which class is used to define typed request bodies in FastAPI with Pydantic?" → `BaseModel`* —
> token-anchoring **ADMITS it**, because `BaseModel` appears in both the question and the
> evidence. A gate built to the design as written would have shipped, passed its tests, and left
> the observed failure untouched.
>
> So the gate is **two** deterministic checks, and the second is the one that works:
> `_RECALL_TEMPLATES` matches the recall *shape* ("Which class/method/decorator is used to…"),
> and token-anchoring catches questions with no evidence footing at all. The test asserts the
> corrected finding explicitly: the baseline question is rejected by `exercise_recall_shape`,
> **not** by `exercise_evidence_anchor`.
>
> The gate is **inert without evidence** — `validate_question_anchoring` returns `[]` for empty
> evidence, so seed-grounded slots (24 of 25 paths) and the fill-gaps loop are untouched; the
> fill-gaps loop passes no evidence at all. A starved slot still hits `_upsert_slot_exercise`'s
> `"skipped"` path — no delete, so learner attempt history stays attached.
>
> ### D4 v2 — the first version FAILED on the first real run. Two defects, both measured.
>
> **Defect 1 — the template check was evaded immediately.** The acceptance run's MCQ came back
> as *"Which class **must be inherited** to define a request body model in FastAPI using
> Pydantic?"* → `BaseModel`. Same recall question, rephrased around `_RECALL_TEMPLATES`, which
> matched `is/are used` and not `must be inherited`. A shape blacklist is a treadmill.
>
> The fix is an **information-content rule, not another template**: an anchor must be a token
> the lesson title/topic does **not** already supply. `FastAPI`, `Pydantic` and `BaseModel` are
> all in this lesson's own title/topic, so a question built only from them is answerable from
> the title and carries no evidence. Verified against **three** different recall phrasings —
> all rejected — and 6 legitimate questions, all accepted. This rule holds regardless of
> phrasing, which the template check could not.
>
> While fixing it, a second bug surfaced: comparing two *extracted token sets* false-rejected
> "Which class does `` `Item` `` inherit from?", because the question backticks `Item` while
> the evidence shows it bare inside a code block. Anchoring is now tested by **occurrence in
> the evidence**, which is both simpler and what anchoring actually means.
>
> **Defect 2 — the gate STARVED the slot, which would have shipped lessons with missing
> exercises.** On a real run all three attempts were genuine recall questions, the gate
> correctly rejected all three, and the slot returned nothing. Two changes:
> - **The gate is now a preference across retries, never a veto.** The best base-valid
>   candidate is held and returned if no attempt anchors, and that fallback is logged. An
>   empty slot is strictly worse for a learner than a mediocre-but-valid question. `target_count
>   = 10` therefore still yields 10 items.
> - **The model is now told which anchors exist.** It cannot anchor on a concrete detail it was
>   never shown a list of — the pre-existing "prefer 'Which decorator/command does Y?'"
>   instruction produced the preferred *shape* around a generic subject. `evidence_anchor_
>   candidates()` extracts the candidates with the **same** extraction the gate checks against
>   and names them in the prompt. This is not a stronger plea: the candidate set is computed.
>
> Result on a real run after both fixes: **accepted on attempt 1, 0 gate rejections, fallback
> not used** — where the same slot had starved 3/3 before.

## 5. Concrete-detail preservation (D5) — prompt-side, lowest confidence

- [x] 5.1 In the research block, instruct that commands, decorators, signatures and parameter names
  inside `code` units be reproduced verbatim rather than substituted with equivalents.
- [x] 5.2 Do **not** add a deterministic "output must contain every command from the evidence" check —
  evidence legitimately contains commands a given section should not use, and a section may correctly
  omit setup entirely. (Nothing was added; asserted by inspection — no command-coverage check exists.)
- [x] 5.3 State plainly in the acceptance report whether the `uv`/`pip` probe changed. If it did not,
  the honest conclusion is that prompt-side fidelity has a ceiling — do not escalate to stronger
  wording and re-report.

> **D5 outcome: NO EFFECT, and the probe itself turned out to be noise-dominated.**
> Measured directly rather than inferred from the acceptance run: the one section whose evidence
> actually contains `uv add` (Main Explanation) was generated **three times with the evidence
> block ON and three times OFF, same evidence text both arms**. `uv add` count was **0 in all
> six runs**; `pip install` was **0 in all six**. So the fidelity instruction changed nothing,
> and the baseline's "`uv add` 1 / `pip install` 3" was a single-run artefact — the acceptance
> run's "0 / 3" is not a regression caused by D5, it is the same noise resampled.
>
> Diagnosis of *why*, which matters more than the number: the Practical Example's evidence is
> **`[CODE]` only, with no install command in it at all** (1026 chars; `uv add` False,
> `pip install` False). Both the baseline and the Phase 2 draft nonetheless open with
> `pip install fastapi uvicorn` — the model is emitting setup boilerplate from its own
> parametric knowledge in a section that was given no setup evidence. No prompt wording can
> preserve a command the section never received, so the probe was never measuring prompt-side
> fidelity. Per 5.2 and the owner's instruction, the wording was **not** escalated.

## 6. Contract verification — assert, do not assume

- [x] 6.1 Draft-first: all `lesson_is_published` / `save_draft` / `snapshot_lesson` call sites intact;
  a published-lesson run produces a draft and leaves live `LessonSection` rows byte-identical.
  *(Call-site parity asserted here; the live published-run half is 7.1.)*
- [x] 6.2 Exercise identity: `slot_key` derivation, `target_count = 10`, the capability list, and the
  `(lesson_id, slot_key)` UPSERT unchanged; `test_exercise_identity_contract.py` still green.
  *(Contract asserted behaviourally; the pytest file itself stays CI-pending.)*
- [x] 6.3 Section plan and review loop: 4 sections, `SCORE_THRESHOLD = 7`, `MAX_IMPROVE_ROUNDS = 2`.
- [x] 6.4 Fail-open: no pack / disabled / stale-only / not-ready / retrieval error ⇒ existing path,
  lesson still reaches `generated`, `generation_status` never `failed` from this layer.
- [x] 6.5 Re-run the Phase 1 behavioural suites as regression (they cover retrieval, ranking, the
  workflow, and the admin surface) and record the counts.

> **Group 6 done. 32 contract assertions + 6 cap assertions, 0 failures.
> Phase 1 regression: g2 61 · g3 24 · g4 39 · g5 30 (1 stale) · g6 56 = 210, of which 209 pass.**
>
> The method that made this worth doing: the pre-Phase-2 file was **reconstructed** (HEAD + the
> Phase 1 patch from the durable backup) and diffed, so the contracts are verified by *call-site
> parity* rather than by "the string is still present". A refactor that moved a draft-first call
> into a different branch would keep every string and still break the rule.
>
> **Phase 2's entire delta to `generation_workflow.py` is 15 lines removed / 118 added**, and all
> 15 removals are signature reflows, the blob join, and the accept-gate condition. Not one
> `lesson_is_published` / `save_draft` / `snapshot_lesson` / `slot_key` / `target_count` /
> `SCORE_THRESHOLD` line was touched. `_persist_sections_step` and `_upsert_slot_exercise` are
> **byte-identical** to Phase 1 — the two functions the draft-first and identity rules live in.
>
> ⚠️ **One Phase 1 assertion now fails, and it is stale rather than a regression — stated
> plainly rather than quietly fixed.** `g5check` #4 greps `_retrieve_evidence_step` for the
> literal slice `[:MAX_SOURCE_CHARS]`; Phase 2 replaced the slice with `_assemble_evidence`,
> which enforces the cap while assembling. A grep for a *mechanism* cannot distinguish "cap
> moved" from "cap removed", so the behaviour was proved by brute force instead: **4000
> randomised unit sets, worst observed assembled length exactly 3000, zero breaches**, an
> over-cap single unit dropped whole rather than truncated, and labels counted toward the cap.
> The assertion should be rewritten against behaviour; the durable backup is left untouched.

## 7. Acceptance — evidence, not green tests

- [x] 7.1 Regenerate the SAME lesson research-enabled. It is published, so the output is a draft —
  verify that, and verify the live sections did not move.
- [x] 7.2 Report the seven probes **before vs after**: version fidelity · evidence-specific details
  (`uv`/`pip`) · practical-example fidelity · MCQ quality · scope leakage · citations · max prompt size.
- [x] 7.3 **Quote the actual before/after text** for the Practical Example section and the sample MCQ.
  Every criterion except prompt size is a judgement about content, and a passing assertion about a
  character count is not evidence a lesson improved.
- [x] 7.4 Report each probe as improved / unchanged / **regressed**, including the ones that did not
  move. Do NOT claim improvement because tests pass, and do not quietly drop a probe that failed.
- [x] 7.5 If depth is still flat, say so — depth is explicitly not a goal of this change (design D6),
  and reporting it as neutral is honest where reporting it as success is not.

> ## Acceptance result — ONE probe improved, five unchanged, none regressed
>
> Lesson `Request Bodies with Pydantic`, same pack `4b8ee3be` @ `0.115`, same provider
> (`openai gpt-4o-mini`), run `7a26e30f`. **Draft-first held: live sections byte-identical,
> open drafts 1 → 1, 4 live `LessonSection` rows untouched.**
>
> | probe | before | after | verdict |
> |---|---|---|---|
> | MCQ quality | pure recall | evidence-anchored | **IMPROVED** |
> | version strings in output | none | none | UNCHANGED — *and correct*, see below |
> | `uv add` / `pip install` | 1 / 3 | 0 / 3 | UNCHANGED (noise; see D5 note) |
> | practical example chars | 2717 | 2540 | UNCHANGED (−177, same structure) |
> | canonical `class Item(BaseModel)` | present | present | UNCHANGED |
> | citations | 12, all `research` | 12, all `research` | UNCHANGED |
> | scope leaks | 0 | 0 | UNCHANGED |
> | max consumer source chars | ≤3000 | 2560 | UNCHANGED (within cap) |
> | total section chars | 8461 | 8029 | UNCHANGED (depth flat — D6 says not a goal) |
>
> **The one real gain, quoted (7.3).** Baseline MCQ:
> > *Which class is used to define typed request bodies in FastAPI with Pydantic?* → `BaseModel`
>
> Phase 2 MCQ, accepted on the **first** attempt with 0 gate rejections:
> > *Which command is used to install FastAPI along with its standard dependencies including
> > Pydantic?* → `uv add 'fastapi[standard]'`
> > (distractors `fastapi-cli[standard]`, `uvicorn[standard]`, `python-multipart` — all real
> > tokens from the evidence, so the wrong answers are plausible instead of filler)
>
> This is the first question in this lesson's history that a learner cannot answer from the
> lesson title. Note the irony worth recording: the detail it turns on is `uv add
> "fastapi[standard]"` — the very thing the D5 prose probe could not preserve. The
> **deterministic** path captured what the prompt-side path could not.
>
> **Version: unchanged, and that is the correct behaviour, not a failure.** Diagnosed rather
> than assumed — `0.115` appears in **0 of the pack's 51 chunks**. The version is pack
> *metadata*; the evidence text never states it. D1's block forbids asserting a version the
> source does not state, so it correctly produced no version claim. The Group 0 probe
> "version strings in output" was mis-specified: it can only ever pass if the model invents a
> number, which is precisely what D1 exists to prevent. **D1 works; the probe was wrong.**
>
> **Practical Example (7.3) — quoted, and honestly unchanged.** Both drafts open with
> `pip install fastapi uvicorn` and both contain the same canonical model + `@app.put` +
> `async def update_item` block. Phase 2's version is tighter (one setup step instead of a
> venv walkthrough) but carries no more evidence-specific detail. Prompt-side fidelity for
> prose is where this change had **no** measurable effect.
>
> **Depth is flat (7.5): 8461 → 8029 chars.** Reported as neutral, per D6.

## 8. Docs and hand-off

- [x] 8.1 Update `docs/project-plan.md` §6.6 (or a sibling entry) with Phase 2's outcome and the
  measured probes; bump "Last reconciled". *(Added §6.6b, sibling to Phase 1's §6.6.)*
- [x] 8.2 Add to `CLAUDE.md`, beside the existing research rules: version is passed to prompts;
  evidence reaches prompts as **typed units**; research instructions are **conditional on evidence
  being present** because the prompts are shared with seed-grounded generation; MCQ anchoring is a
  deterministic validator, not a prompt request.
- [x] 8.3 Record which probes did NOT improve, so the next person does not re-derive the same finding.
  **Did NOT improve: version strings (correctly — the version is absent from the evidence text),
  `uv`/`pip` (noise-dominated; 0 in all six controlled runs), practical-example fidelity, depth,
  citations, scope leaks (already 0). Improved: MCQ anchoring only.**
- [x] 8.4 Note the verification posture: pytest files are **CI-pending** (`.dockerignore` excludes
  `app/tests/` from the image, so `pytest` is absent); behavioural assertions were executed against the
  real modules.

> **Verification totals — behavioural assertions executed against the real modules, NOT pytest.**
> Phase 2: D1 16 · D2+D3 31 · D4 28 · D4v2 13 · cap proof 6 · contracts 32 = **126 assertions, 0
> failures**. Phase 1 regression: 210 assertions, **209 pass + 1 stale** (`g5check` #4 greps for a
> cap mechanism Phase 2 replaced; the cap itself is proved by 4000 randomised trials).
> `pytest` remains **CI-pending** and must not be reported as passing.
