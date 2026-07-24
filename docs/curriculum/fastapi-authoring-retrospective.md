# Retrospective — authoring FastAPI Paths 1–5

> Written for Praxis924, not for a blog. The point is not that FastAPI shipped — it is what the process
> taught us, so the next curriculum (React, ASP.NET Core, LangGraph, …) starts from evidence, not zero.
> Honest by design: the failures are more useful than the wins. Pairs with
> [`authoring-methodology.md`](authoring-methodology.md) (the method) and
> [`validation-engine-spec.md`](validation-engine-spec.md) (the engine).

## What we set out to prove vs what we actually proved

We started asking *"can we generate a FastAPI curriculum?"* We ended up proving something more valuable:
*"can Praxis924 produce a curriculum through a repeatable engineering process?"* FastAPI stopped being
the objective and became the **proof**.

## Assumptions that HELD

- **Blueprint-first cuts rework.** Path 4 L1 passed structural review on the first generation because the
  invariants were explicit. When the spec is good, the generation is good.
- **CCOs work — and we have controlled evidence, not a hunch.** Path 4 pinned the field `priority` (zero
  drift across six lessons) but not the table `tasks` (drifted to `task` in four). One path, two
  variables, clean result.
- **Deterministic > LLM judgement.** Every gate that mattered was correct-by-construction. The one place
  we let an LLM audit exercise answers, it produced confident, contradictory falsehoods (B10) — which is
  why it ships advisory-only.
- **Hand-patch beats regenerate when the structure is sound.** Update-only patches preserved identity and
  learner history every time; regeneration was reserved for structural failure.

## Assumptions that BROKE (the useful half)

- **"Better prompts" was the wrong lever.** We kept reaching for prompt tuning; the actual lever was the
  blueprint. Prompt quality is a rounding error next to specification quality.
- **A narrative north star is NOT enough.** Path 3 v1 read "replace the storage" in prose and cheerfully
  rewrote the API (query params instead of Pydantic bodies, schema drift, DI leaks). It had to be
  regenerated. The north star only reached the generator once it became numbered invariants.
- **Our own validators shipped false positives.** The validation engine, on day one, misread a module
  variable as a PATCH field and over-declared a CCO. A validator is not trustworthy until calibrated
  against known-good content. Verifiers need verifying.
- **The scripts were a smell we ignored too long.** We wrote `verify_p3`, `verify_p4`, `cont4`, `tblrefs`,
  `continuity` — the same checks, four times — before consolidating. The third rewrite was the signal;
  we abstracted on the fourth.

## Validators discovered (and the ones still only candidates)

Built into the engine because they recurred: **python-syntax**, **markdown-fence wrap**, **exercise
validity/dedup**, **table-name / CCO drift**, **cco-presence**, **model server_default**,
**PATCH-optional-default**. Still candidates, deliberately unbuilt (`observed → repeated-in-framework →
seen-in-another-framework → validator`): **Reference Architecture Drift** (storage/ORM/JWT-lib/DI
silently switching from the established stack — seen twice in Path 5), **deprecated-import drift**.

## Invariants: universal vs framework-specific

| Universal (carry to every curriculum) | Framework-specific (per-framework rule packs) |
|---|---|
| Public contract stability ("evolve, don't rewrite") | PATCH model defaults to None (FastAPI/Pydantic) |
| Additive change with a safe default | `server_default` on the model (SQLAlchemy) |
| Deterministic rules + human hold authority; LLM advises | Table-name plurality convention |
| The freeze rule (structural pass ⇒ hand-patchable) | Password never in a response; `pwd_context`/`oauth2` (auth) |
| Each unit extends, never contradicts, the last | The idiomatic DI carve-out (`Depends(get_db)`) |

The split itself is the asset: a new framework inherits the left column and only needs a new right
column.

## When generator-improvement paid vs when validator-building paid

- **Generator-improvement paid once, permanently** — the deterministic exercise gates (B6) and the
  advisory answer audit (B7) fixed a class, not an instance, and every future path inherits them.
- **Prompt tuning never paid** — we avoided it precisely because it drifts and doesn't compound.
- **Validator-building paid at the third-to-fourth recurrence** — earlier would have been speculative,
  later wasted manual effort.
- **Blueprint-strengthening paid MORE than either** — because it *prevents* instead of *detects*. Pinning
  `priority` cost one sentence and saved a class of bug entirely.

## The one-line lesson

**Prevention (blueprint + invariants + CCOs) > detection (validators) > correction (hand-patch).**
Every hour spent upstream of generation was worth several downstream. The maturity curve —
generate → review manually → discover invariants → introduce CCOs → build the validation engine → have
it validate a real path — was the process teaching us to move work earlier.

## Baseline for the next curriculum

1. Write the blueprint in the five-part structure; treat it as a specification under review.
2. Reuse the universal invariants; author a fresh framework-specific rule pack (its right-column CCOs).
3. Register the path's structured blueprint in the validation engine before generating.
4. Run: generate → engine → structural → domain → hand-patch → engine → freeze.
5. Log new repeatable issues as candidates; promote to a validator only on cross-framework recurrence.
6. When the framework is done, write this retrospective for it — the deltas from FastAPI are the signal.

## Addendum — first cross-framework result (ASP.NET Core Path 1)

The FastAPI work *invented* the methodology; ASP.NET *tested* it. Result, in careful words:
**methodology v1 survived independent application to a second, substantially different backend ecosystem
(C#/ASP.NET) without requiring methodological changes.** Changing frameworks changed only the domain
review (Principle #16). The engine degraded gracefully on C# (0 gate / 0 warn, no false positives); the
one nit (`List<string>` vs `List<TodoItem>`) was implementation drift, not a blueprint failure, and is
exactly the semantic gap a future Framework Adapter would catch. New finding: **CCOs are conceptual, not
lexical** — the canonical entity is `Task` in FastAPI, `TodoItem` in ASP.NET (C# reserves `Task`). The
decisive test is still ahead: a **frontend** framework, whose educational topology shares nothing with a
backend API. Write this retrospective's frontend addendum after that run.

## Addendum — first concept-course result (JavaScript Basics)

The third experiment moved from application-centric to **concept-centric** (a language course: no
evolving application, no API — the artifact is a `playground.js` workspace, the CCOs are language
concepts). Attack-mode review against a **frozen rubric** (Blueprint Integrity / Continuity / Educational
Quality). Result: **all three layers pass; no methodology redesign.** The concept-course reframe held —
"evolve, don't rewrite" applied with the *medium* changed (application → workspace), and L6 demonstrated
the evolving `playground.js` with a genuine cross-reference (`calculateArea` used `pi`); the reorder and
necessity tests both confirmed a real learning gradient (L5 functions depend on L3 expressions).

One quality-improvement was *logged, not patched*: per-lesson code examples were fresh rather than the
literally-accumulating file (continuity shown at the synthesis, not incrementally). This is an **Authoring
Pattern Candidate**, not a failure — the blueprint promised only "the workspace evolves", which L6
delivered. Contrast ASP.NET's `List<string>`, which WAS a blueprint↔content contradiction and so was
patched: "does not match the blueprint" is a bug; "could be even better than the blueprint required" is a
candidate. Hold the distinction.

Meta-observation (not a principle): during this review my own automated "largest-block" scan gave a false
signal (that L6 was not a synthesis); reading the lesson corrected it — the **third** time a verifier
needed verifying. That the review revised its own conclusion mid-flight is quiet evidence the process
resists confirmation bias.

**Three experiments, one common result — the methodology never needed a redesign:** FastAPI validated it
in a backend ecosystem; ASP.NET across a second, substantially different backend; JavaScript in a
concept-centric course. The next move is not more abstraction — it is *use*: apply the methodology to new
technologies, and promote changes only on repeated evidence.

_2026-07-24, after freezing FastAPI Paths 1–5, ASP.NET Core Path 1 (Preview), and JavaScript Basics — the
first concept-course._
