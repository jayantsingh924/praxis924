# Mentor OS — Specifications (Phase A)

> ## ✅ Specification v1.0 COMPLETE (2026-07-24) — all 9 specs locked, INV-1–64
> Design phase is done: **Discovery ✅ · Constitution v1.0 ✅ · Specification v1.0 ✅.** What remains
> before code is engineering, not thinking — see **Execution readiness** at the bottom. Still parked
> behind the content-architecture freeze.

> **Discovery answered _what_ to build; specs answer _exactly how_.** Every spec here traces to one or
> more ratified decisions in the [Constitution v1.0](../mentor-os-discovery/01-decisions-ledger.md)
> (D1–D49, P1–P9). Workflow from here: **Constitution → Specification → ADR → Phase-A Build Spec → code.**
> No spec introduces product philosophy — if a question is philosophical, it belongs in the Constitution,
> not here.

## Governing rule of this phase

> **Specification may refine implementation, but may never contradict the Constitution.**
> `Constitution (immutable product law) → Specification (engineering design) → ADR → Code`. A lower
> layer may never violate an upper one. Where the pre-Discovery design doc lacks something the
> Constitution requires (e.g. D11 versioning), the spec **adds** it — that is a refinement, not a
> contradiction.

## Two boundaries we hold (read before writing any spec)

1. **🧊 Specs are parked design-of-record — they do NOT authorize code.** Mentor OS implementation is
   frozen until Content Hierarchy V2's prod migration is complete, curriculum generation is stable, and
   the beta gate is passed ([mentor-engine-vision](../../product/mentor-engine-vision.md),
   [project-plan §6](../../project-plan.md)). Writing detailed design during the freeze is *allowed and
   has precedent* (the existing [design doc](../learner-intelligence-mentor-engine-design.md) is exactly
   that). Building from it is not — that needs the precondition met **and** the ADRs below. Designing now
   costs nothing and loses nothing; it just can't turn into a migration yet.
2. **One source of truth — reconcile, do not fork.** The existing
   [learner-intelligence-mentor-engine-design.md](../learner-intelligence-mentor-engine-design.md)
   already holds a development-ready Phase-0/1/2 schema (`skill_nodes`, `skill_edges`,
   `content_item_skills`, `exercises.skill_id`, `learner_skill_state`, BKT×decay, the deterministic
   planner). These specs **extend and supersede** those sections *under the constitution* — they must not
   invent a second, conflicting schema. Where a spec changes that doc, the doc gets a pointer here; we
   never keep two schemas.

## Spec sequence (confirmed priority)

Order = dependency order (each references the ones above). "Freeze-sensitivity" = how much the spec's
*schema* depends on the still-settling content hierarchy (High = finalize only against the completed
hierarchy; Low = safe to finalize now).

| # | Spec | Traces to | Freeze-sensitivity | Status |
|---|---|---|---|---|
| 1 | **Learner Model** ([01-learner-model.md](01-learner-model.md)) | D4, D11, D26, D28 | ✅ Resolved — `framework_id` **verified** (2026-07-24) | ✅ **locked** |
| 2 | **Attempt Stream & Evidence Model** ([02-attempt-stream-evidence.md](02-attempt-stream-evidence.md)) | D6, D9, D10, D22 | **Med-High** (references exercises/lessons) | ✅ **locked** |
| 3 | **Assertion Policy Service** ([03-assertion-policy.md](03-assertion-policy.md)) | D6, D7, D8, D45 | Low | ✅ **locked** |
| 4 | **Diagnosis Engine** ([04-diagnosis-engine.md](04-diagnosis-engine.md)) | D12, D13, P3 | Med (reads `skill_edges`) | ✅ **locked** |
| 5 | **Action Planner** ([05-action-planner.md](05-action-planner.md)) | D14–D17, D20, D24, D25 | Med (maps to content) | ✅ **locked** |
| 6 | **Justification Object** ([06-justification-object.md](06-justification-object.md)) | D17, D31–D37 | Low | ✅ **locked** |
| 7 | **Intervention Engine** ([07-intervention-engine.md](07-intervention-engine.md)) | D39–D44, P7, P8 | Low-Med | ✅ **locked** (Phase A: proactive OFF) |
| 8 | **Measurement Engine** ([08-measurement-engine.md](08-measurement-engine.md)) | D18–D22, D35, D47, D49 | Med (recs + attempts) | ✅ **locked** |
| 9 | **Lucy Interface Contract** ([09-lucy-interface-contract.md](09-lucy-interface-contract.md)) | D3, D4, D26, D30, D34, D41 | Low (extends existing Lucy) | ✅ **locked** |

**Sequencing note:** #1 and #2 (High) can be *drafted* now but carry a "verify against the completed
content hierarchy before migration" caveat; #3, #6, #7, #9 (Low) are algorithmic and safe to finalize
independently. So drafting is not blocked — only the eventual migration is.

## Spec template (each spec = one file `NN-name.md`)

1. **Purpose** — one line.
2. **Constitutional trace** — the D-numbers/principles it implements (a spec that traces to none is out of scope).
3. **Data model** — tables/fields, delete rules, `server_default`, versioning (D11) where applicable.
4. **Behavior** — pure functions / service logic, with the failure modes (Article VIII) named.
5. **Interfaces** — internal APIs (e.g. `Respond()` vs `Intervene()`, D40) + any learner/admin surface.
6. **Freeze/hierarchy dependencies** — what must be true before this becomes code.
7. **Tests** — the contract tests that would fail the build if a constitutional invariant regresses.
8. **Open items → ADR** — decisions that need a formal ADR/OpenSpec before implementation.

## Execution readiness (the handoff)

Design is complete. When the freeze lifts (Content Hierarchy V2 migration done → verify the provisional
`framework_id` skill scope), execution proceeds `Constitution → Spec → ADR → Phase-A Build Spec → code`:

**ADR set to write** (each already scoped inside its spec):
- **ADR-A** Skill graph schema · **ADR-B** `learner_skill_state` + versioning (Spec 1)
- **ADR-C** ALTER `exercise_attempts` + append-only (Spec 2)
- **ADR-D** Assertion Policy + JustificationObject schema (Specs 3, 6)
- **ADR-E** Diagnosis registry (Spec 4) · **ADR-F** `learner_daily_plan` (Spec 5)
- **ADR-G** `interventions` (Spec 7) · **ADR-H** `measurement_records` (Spec 8)
- **ADR-I** Lucy Capability Manifest + new tools (Spec 9)

**Phase-A Build Spec** then sequences: schema (ADR-A/B/C first) → services (Specs 1→8 order) →
APIs → UI (progress skill view, dashboard "today's plan" card, Lucy greeting) → tests (the AC-* contract
tests, which fail the build on any invariant regression).

**Phase-A ships:** the daily plan (responsive), skill graph + mastery, assertion policy, diagnosis,
justification/explainability, measurement (leading-indicator), Lucy greeting. **Phase-A does NOT ship:**
proactive interventions (OFF, INV-51), the Observe log, Goal/Reflection/Memory engines (Phase B+).

**Governing question for any new proposal:** *does this change the Constitution or a Spec, or is it an
implementation detail?* If implementation → straight to code/ADR, not another design debate.
