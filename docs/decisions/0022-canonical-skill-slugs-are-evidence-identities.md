# ADR 0022 — Canonical skill slugs are evidence identities

**Status: ACCEPTED — ratified at the React taxonomy review, 2026-07-27**, with one owner
amendment (the fourth admission gate, the Teaching Test). Its first governed vocabulary is
**React Skill Graph V1** (`docs/curriculum/react-skill-taxonomy-draft.md` §7 — six nodes,
one rename applied at review). Extends ADR 0018 (+ Amendment 1) and ADR 0019.

## Context

The platform now has two production evidence emitters (quiz exercises and coding
challenges) writing into `learner_skill_state` keyed by canonical `skill_nodes`. A
canonical node's `slug` is its business identity (ADR 0018). What ADR 0018 did not spell
out — and what became load-bearing the day evidence started flowing — is what that identity
*accumulates*:

```
skill node (slug) → evidence bucket → mastery history → mentor decisions → Lucy guidance
```

A taxonomy therefore looks like a naming exercise and is not one. Renaming, splitting, or
merging a canonical node after evidence exists breaks the continuity of every learner's
history against it — the same class of destruction ADR 0010 fixed for exercise identity,
one level up, with years-long blast radius instead of one lesson's.

## Decision

1. **A canonical slug is a permanent evidence identity.** Once a canonical node has ANY
   learner evidence, its slug is immutable in place. `name`/`description` may be reworded;
   the slug may not be repointed or reused for a different competency, ever.
2. **Taxonomy changes after evidence exists are migrations, not edits.** Splitting,
   merging, or retiring an evidenced node requires an explicit ADR-governed migration that
   states what happens to the existing evidence (re-attribution by replay, freeze, or
   deliberate loss) — never a drive-by seed-script change. Contract tests
   (`test_*_skill_taxonomy_contract.py`, one per approved curriculum vocabulary) make
   drive-by changes fail the build.
3. **Admission is gated by four tests, applied at taxonomy review.** A proposed canonical
   node enters the vocabulary only if it passes all four:
   - **Transfer test** — the competency exists outside the framework that proposes it;
     another ecosystem's lessons could honestly attach to it (Amendment 1's promise:
     mastery transfers by construction). *(First applied catch: `controlled-input-handling`
     failed — "controlled" is React idiom — and shipped as `form-input-handling`.)*
   - **Decade test** — the name describes the competency, not a framework-era artifact;
     it will still be the right word in ten years.
   - **Evidence test** — its graded signal is genuinely distinguishable from every
     existing node's; two nodes that one attempt cannot tell apart are one node
     (fragmented evidence makes the skill graph a confident-looking lie).
   - **Teaching test** *(owner amendment, 2026-07-27)* — the competency can be
     **intentionally taught**, not merely observed as an outcome. "Form input handling"
     is teachable; "production readiness" is an outcome of many competencies and
     "clean architecture" is advanced synthesis — neither is a Foundation-tier node.
4. **The review question is fixed.** A curriculum taxonomy review asks *"which
   transferable engineering competencies does this framework assess?"* — never *"how do we
   teach this framework?"* Frameworks generate evidence; the knowledge graph represents
   the learner.
5. **Attribution principle (owner-quoted at ratification):**
   > **"Assessed edge = demonstrated competency, not ingredients used."**
   A capstone that *uses* state, effects, and rendering does not assess all three equally —
   its assessed edge is the competency the learner actually demonstrated by completing it.
   Future reviewers apply this whenever a lesson's ingredients and its proof diverge.

## Consequences

- Getting a name right at review time is cheap; changing it later is a governed migration.
  Reviews slow down accordingly, on purpose.
- Framework-specific nodes (`framework_id` set) stay exempt from rule 1's permanence — they
  are local vocabulary; only the canonical tier is a controlled, evidence-bearing registry.
- The React taxonomy review (first application) fixes the vocabulary that every later
  frontend ecosystem (Vue, Angular, Svelte, React Native) will attach to; subsequent
  backend ecosystems extend — never rename — the REST set seeded by FastAPI.
