# Praxis924 Curriculum Authoring Methodology — v1.0

> **This is framework-agnostic on purpose.** It was proven on the FastAPI curriculum (Paths 1–4) but
> describes how *any* Praxis924 curriculum is authored — React, ASP.NET Core, LangGraph, Docker, and
> beyond. The 24 FastAPI lessons are an output; **this process is the asset.** Curriculum-specific state
> lives in [`generator-improvements-backlog.md`](generator-improvements-backlog.md); the durable method
> lives here.

## Core stance

**We do not "train" the generator — we engineer constraints.** Better architecture → better blueprint →
better invariants → better generation. The prompt is secondary; **the blueprint is where quality is
decided.** The generator drafts ~95% of correct content; a human owns the framework-specific 5%.

## How the pieces were learned (each path added one)

| Path | Lesson it added |
|---|---|
| 1 | how to **generate** content |
| 2 | how to **review** content — two phases: structural + domain |
| 3 | architectural expectations must be **explicit invariants**, not narrative |
| 4 | **names themselves are architecture** — Critical Continuity Objects (an unpinned name drifts; a pinned one does not — controlled evidence) |

## 1. The blueprint template (evidence-driven order)

Every path blueprint is authored in this order. Add a section only when a new framework's evidence
forces it — sections 2 and the invariant split below were forced by moving beyond FastAPI.

```
1. North Star                 — one sentence: what the learner achieves.
2. Framework Philosophy       — (new-framework paths) the framework's design "feel", so the blueprint
                                respects its idioms instead of cloning another framework's architecture.
3. Invariants                 — split into two:
     • Universal Invariants   — inherited automatically (see the list in §7); do not restate, reference.
     • Framework Invariants   — defined locally for THIS framework's idioms.
4. Critical Continuity Objects — the exact names the generator must not invent or rename.
5. Lesson Sequence            — the ordered lessons, each with an outcome.
6. Explicit Exclusions        — what belongs to later paths.
```

The human designs the blueprint; the generator builds from it. (See
[[curriculum-claude-builds-human-designs]].)

### Framework Philosophy — respect the framework, don't clone architecture

**The methodology is universal; the architecture is NOT.** A dangerous temptation is to force every
framework into the first framework's shape (e.g. FastAPI's `router → service → repository`). Do not.
State the framework's own philosophy up front so the generator aligns to its idioms:

- **FastAPI** — thin async API, explicit dependencies, Pydantic-first.
- **ASP.NET Core** — convention-based MVC, attribute routing, constructor DI-first, EF Core, strongly
  typed C# ecosystem.

The blueprint honours the framework; only the *process* is shared.

### Universal vs Framework Invariants (permanent split)

**Universal Invariants** — inherited by every path of every course type; reference, do not restate:
1. **Learning Artifact Continuity** — the learner's artifact EVOLVES, never gets rewritten. *What*
   evolves depends on the course: an application (framework courses), a `playground` workspace (a
   language course), a component tree (React), a project (Next.js). See the table in
   [`engineering-principles.md`](engineering-principles.md) #5.
2. **Public Interface Stability** — the course's public surface stays stable across lessons: a
   framework's API contract, a language's public examples, React's component API, Next.js's project
   structure. (Generalizes the old, app-only "API contract stability" — do NOT force it onto a
   language course as a literal API.)
3. Each unit extends, never contradicts, the previous one.
4. Deterministic rules + humans hold authority; LLMs advise.
5. The freeze rule: a structural pass ⇒ the rest is hand-patchable.

**Course type matters.** These generalized from framework/application courses toward a concept-centric
language course; some once-"universal" invariants were actually application-only and had their
abstraction lifted. The methodology is a **Learning Continuity Methodology**, not a framework or
application methodology.

**Framework Invariants** — defined locally for the framework's idioms. FastAPI: `Depends(...)`,
Pydantic request/response models, async routes. ASP.NET: constructor injection, `IActionResult`,
`ModelState` validation, attribute routing. A new framework inherits the universal list and authors
only its own.

### Critical Continuity Objects (CCOs) — why they are their own section

Pinning names is **more concrete than a structural invariant** and kills a whole bug class directly.
Evidence (FastAPI Path 4, controlled): the seed pinned the field name `priority` → **zero drift** across
all six lessons; it did NOT pin the table name `tasks` → the generator **drifted** it to `task` in four
of six lessons (defaulting to the class name), producing migrations against a non-existent table. Pin:
domain objects, table names, route paths, security/token names, and the request/response model names —
anything the learner must see stay identical across lessons.

## 2. The per-path workflow (no detours)

```
Lesson 1 → review → generate remaining → STRUCTURAL review → DOMAIN review → hand-patch → freeze → next
```

Momentum rule: a new edge case that does not break the curriculum goes to the **backlog**, not into an
engine/prompt/validator change. Do not re-tune the generator per lesson.

## 3. Two review phases (distinct, and the order matters)

**Structural review** — did the blueprint survive generation? (invariants + CCOs + architecture).
Its answer gates the next step:
- **PASS** → domain review + hand-patch.
- **FAIL** (blueprint didn't reach the generation — e.g. the app was rewritten, not evolved) →
  **REGENERATE with a corrected blueprint.** Do not hand-patch a structural failure.

**Domain review** — is the generated content framework-technically excellent? Runs the path's hotspot
checklist (the ~4–5 framework-specific mistakes an LLM reliably makes). Drives targeted **hand-patches**.

## 4. The freeze rule (proven by Paths 2–4)

> If the blueprint and invariants hold AND the architecture is correct, the remaining issues MUST be
> hand-patchable. If a freeze would require ~40–50% rewrite, that is a **blueprint failure, not a
> generator failure** — reject the freeze and regenerate with a corrected blueprint.

A path is **frozen** when: blueprint respected · architecture respected · public contract preserved ·
domain correctness verified · hand-patches only (no large rewrites) · deterministic gates clean.
**Freeze ≠ publish** — publishing is a separate, milestone-gated decision ([[curriculum-publish-cadence]]).

## 5. Authority model — who may change content

```
Generation → Deterministic validation → LLM review (ADVISORY) → Human review
                    │                          │
              can reject/retry            can only flag,
              and mutate content          explain, prioritize
```

A deterministic check is correct *by construction*; an LLM reviewer is correct only on average. **Final
authority over content changes stays with the deterministic rules and human review.** LLM verdicts ship
**advisory** behind a default-off flag — a prompt improvement raises average quality but never earns
mutation rights; only measured reliability does. (See [[llm-reviewers-flag-never-mutate]].)

## 6. Tooling (the repeatable mechanics)

- **Seed script** per path — transcribes the blueprint into lesson drafts (`raw_content` capstone carries
  the North Star + invariants + CCOs + exclusions verbatim). `--reseed` overwrites + resets for a
  regenerate.
- **Deterministic exercise validators** (`exercise_validators.py`) — zero-token gate on duplicate/
  equivalent options, unparseable answers, duplicate questions. Runs inside generation and in review.
- **Advisory answer audit** (`llm_service.review_exercises`) — one call per lesson, `EXERCISE_AUDIT_
  AUTOREGENERATE` default False.
- **Update-only hand-patch scripts** — dry-run (assert every edit matches) → commit → re-verify. Never
  delete/insert content rows; preserve `slot_key`/section identity and learner history.
- **Per-path metrics** (`path_quality_report.py`) — makes "is the engine improving?" a measured question.
- **Cross-path continuity audit** — run at a small lesson count (cheap), before it scales: verify the
  capstone evolves, names hold, terminology is consistent, nothing contradicts an earlier path.

## 7. Standard exclusions discipline

Exclusions are as load-bearing as invariants — they stop the generator wandering into a later path's
scope. When an exclusion fights the framework's idiom (e.g. FastAPI needs `Depends(get_db)` but "DI" was
excluded), **relax it narrowly and explicitly** in the blueprint rather than accept non-idiomatic code.

---

_v1.0 — established across FastAPI Paths 1–4 (2026-07-24). Revise only when new evidence forces it._
