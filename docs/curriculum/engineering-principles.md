# Praxis924 Curriculum Engineering Principles

> **The methodology's true name is the Learning Continuity Methodology.** It is not a framework
> methodology, nor an application methodology — in every course *something the learner builds evolves
> rather than being rewritten*; only the evolving artifact changes (see #5). This reframing was forced by
> moving from framework/application courses (FastAPI, ASP.NET) toward a concept-centric language course
> (JavaScript), and is to be confirmed by that run.
>
> Philosophy, not implementation. These are the durable rules the FastAPI Paths 1–5 work discovered —
> the *why* behind the methodology, the engine, and the workflow. Expect this to outlast any single
> curriculum. Each principle carries where it was earned, because a principle without evidence is just
> an opinion. Implementation lives in [`authoring-methodology.md`](authoring-methodology.md),
> [`validation-engine-spec.md`](validation-engine-spec.md), and
> [`fastapi-authoring-retrospective.md`](fastapi-authoring-retrospective.md).

## The ordering principle (#1)

**Blueprint strength > Validator strength > Prompt engineering.**
Prompts degrade, validators evolve, blueprints become architecture. Effort spent on the blueprint
compounds; effort spent on prompts evaporates. *(The single most important discovery of the project.)*

## Prevention

1. **Prevention > Detection > Correction.** An hour upstream of generation is worth several downstream.
   Pinning the field `priority` cost one sentence and erased a whole bug class. *(Path 4.)*
2. **Blueprint before generation.** The specification, not the prompt, decides quality. A weak blueprint
   cannot be rescued by a strong generator. *(Path 3 v1 was regenerated, not because the model failed,
   but because the spec was narrative.)*
3. **The specification is the authority.** The blueprint is a reviewed engineering artifact; the
   generator implements it. Treat it like source under review, not planning notes.
4. **Name the Critical Continuity Objects.** An unpinned name drifts; a pinned one does not — controlled
   evidence, not a hunch. Pinning a name is more concrete, and more effective, than a structural
   invariant. *(Path 4: pinned `priority` held; unpinned `tasks` drifted to `task`.)*
   - **CCOs are conceptual, not lexical.** A CCO's identity is its ROLE, not its spelling. *(Surfaced
     authoring ASP.NET: the entity role is `Task` in FastAPI, `TodoItem` in ASP.NET because C# reserves
     `Task`.)*
   - **A CCO is a Canonical Learning Object, not just a domain entity.** In an *application* course it is
     the entity (`Task`, `TodoItem`); in a *language* course it is a language concept (`variable`,
     `function`, `object`, `Promise`); in React (`Component`, `Props`, `State`); in Next.js (`Route`,
     `Page`, `Layout`). Pin the canonical learning objects for the course type. *(Generalized by the
     JavaScript language course — to be confirmed by its run.)*
5. **Learning Artifact Continuity ("evolve, never rewrite").** Each unit extends the last; the learner's
   artifact grows rather than being replaced. This is the ONE universal invariant — but *what* evolves
   depends on the course type; the principle is constant, the medium is not:

   | Course type | What evolves |
   |---|---|
   | FastAPI / ASP.NET (framework) | an **application** (the Task / Todo API) |
   | JavaScript (language) | a **workspace** (`playground.js`) |
   | React | a **component tree** |
   | Next.js | a **project** |
   | React Native | a **mobile app** |

   The related invariant **Public Interface Stability** generalizes "API contract stability" (which was
   never truly universal): a framework's API contract, a language's public examples, React's component
   API, Next.js's project structure. Lift the abstraction; do not force an application-only invariant
   onto a language course. *(Generalized by the application → language transition.)*

## Verification

6. **Verify, don't judge.** A validator states a fact against the specification; it holds no opinions.
   An opinion is advisory, never a gate.
7. **LLMs advise; deterministic systems verify; humans approve.** Authority over content never rests with
   the model. An LLM verdict ships advisory behind a default-off switch; a prompt improvement raises
   average quality but never earns mutation rights — only measured reliability does. *(B10.)*
8. **Verifiers need verifying.** Calibrate a validator against known-good content before trusting it. Our
   own engine shipped false positives on day one; a validator that only ever says PASS is worse than
   none.
9. **Two review phases, not one.** Structural review (did the blueprint survive?) gates
   regenerate-vs-patch; domain review (is it framework-technically excellent?) drives the hand-patch.
   Conflating them hides which failure you are looking at.

## Correction

10. **The freeze rule.** If the structure is sound, the remainder must be hand-patchable. A freeze that
    would need a ~40–50% rewrite is a blueprint failure, not a generator failure — regenerate with a
    corrected spec; do not hand-patch a structural failure.
11. **Update-only corrections.** Never delete-and-reinsert content that carries identity or learner
    history. Patch in place, dry-run first, assert every edit matched, then commit.

## Growth of the engine

12. **One recurrence is observation; cross-framework recurrence promotes a validator.** Build a check on
    evidence, not on possibility. Log the candidate; wait for it to reappear in a *different* framework.
    *(Reference-architecture drift is a strong candidate, deliberately unbuilt.)*
13. **Stabilize before expanding.** Freeze a tool and prove it on a new domain before adding features.
    A validator earns its next check by surviving the last framework, not by anticipating the next.

## The meta-principle

14. **The process is the asset.** The curriculum is an output; the repeatable engineering discipline is
    the moat. If the discipline survives frameworks that share no ecosystem, the moat is real.
15. **Capture the deltas, not just the wins.** A successful process is not one that produces good output —
    it is one whose lessons are written down, so the next project starts ahead. Honest retrospectives,
    including the failures, are how the discipline compounds.
16. **The framework-agnostic litmus test.** A methodology is framework-agnostic if changing frameworks
    changes only the **domain review** — not the authoring process. FastAPI → ASP.NET changed C#,
    controllers, `ActionResult`, attributes; it did NOT change the blueprint, the review flow, the freeze
    rule, the validation philosophy, or the authority model. If moving frameworks forces a change to the
    *process*, the process was framework-specific and you have not yet found the universal core.
    *(Confirm this per framework only after a full end-to-end run — freeze + retrospective — not from one
    lesson.)*

---

_v1 — after FastAPI Paths 1–5 (2026-07-24). Add a principle only when a new framework earns it; remove
one only when evidence contradicts it._
