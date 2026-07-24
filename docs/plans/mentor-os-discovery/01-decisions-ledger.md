# Mentor OS — Decisions Ledger (Constitution)

> **The constitution for Mentor OS — 🧊 FROZEN as v1.0 (2026-07-24).** Consolidates the ratified
> decisions from Discovery Sessions 1–8 (**49 decisions, 9 principles, 8 articles**). Discovery is
> **complete**; we build *on* this — we do not re-litigate it. Full session narratives live in
> [`00-discovery-questions.md`](00-discovery-questions.md). **Next phase → Specifications**
> ([`../mentor-os-specs/`](../mentor-os-specs/README.md)) → ADR → Phase-A Build Spec → code.
>
> **Freeze boundary:** ratified **product** decisions from a design phase run *during* the
> content-architecture freeze. Anything touching schema, phase order, or frozen design-of-record
> requires an **ADR / OpenSpec change** before code (see ADR Candidates).

## Canonical description

> **Mentor OS is a Learning Decision System that continuously measures a learner, chooses the smallest
> effective intervention, and improves itself through evidence — while Lucy provides the human
> interface to that intelligence.**

A **closed-loop learning control / OODA system**: `Observe → Orient (the trusted learner model) →
Decide (diagnosis→action) → Act (Lucy voices) → Measure (next-attempt delta) → Improve`.
**Mentor OS = the intelligence; Lucy = one replaceable interface.**

## Keystone: separation of powers

| Layer | Owner | May do | May **never** change |
|---|---|---|---|
| **Truth** | Learner Model | — | Reality |
| **Decision** | Engine | personalize the path (order/pace/difficulty) | the Truth |
| **Expression** | Lucy | personalize delivery (tone/analogy/framing) | the Decision |

Each layer may **decorate** the layer above — add framing, never invert a value.

## The evidence-discipline family (one root, many outputs)

The root principle **P4** — *no output exceeds its evidence* — governs a family of evidence-gated
output types. Learn it once; recognize it everywhere:

| Policy / rule | Governs the output | Session |
|---|---|---|
| **Assertion Policy** (D6–D8) | may we **claim** something about the learner? | S2 |
| **Justification Policy** (D31–D38) | may we **recommend** something to the learner? | S6 |
| Prediction rule (D37) | a **prediction** never renders as a fact | S6 |
| Silence rule (D38) | **fabricate nothing** — silence beats false certainty | S6 |
| Empathy rule (D30) | delivery may warm the truth, never hide it | S5 |

## Read first — the foundational pillars (irreversible)

**D1** (learner not language intelligence), **D4** (model is the source of truth), **D6** (claim ≤
evidence), **D11** (versioned from day one), **D12** (engine decides, not the LLM), **D19/P4** (never
claim past the evidence), **D22** (Unknown preserved), **D26** (separation of powers), **D27**
(motivation shapes path never truth), **D31** (a decision doesn't exist until it can be justified).
Everything else is a clause implementing these.

## Product Principles

- **P1 — Simplest sufficient model.** The simplest model capable of making the next better decision.
- **P2 — Unknown > Wrong.** Prefer uncertainty over false certainty.
- **P3 — Extensible taxonomy.** The diagnosis set grows; Phase-A is a seed.
- **P4 — Never claim more than the evidence supports.** Learner **and** product. *(The family root above.)*
- **P5 — Reality is universal · Decisions adapt to evidence · Communication adapts to humans.**
- **P6 — Explanation matches the learner's question, not the system's knowledge.** The system is
  omniscient; the learner sees only what's useful in the moment.
- **P7 — The highest form of mentoring is knowing when not to intervene.**
- **P8 — Attention is a scarce resource; every interruption spends it.**
- **P9 — How Mentor OS behaves when it is wrong matters as much as how it behaves when it is right.**

## Locked decisions, by article

### Article I — Identity & moat (S1)
- **D1 · irreversible** — Compete on **learner intelligence, not language intelligence**.
- **D2 · committed** — **Feature Defensibility Test**: "If GPT-8 were free tomorrow, does this still matter?"
- **D3 · committed** — Conversation is a **delivery mechanism, not the product**.
- **D4 · irreversible** — The **learner model is the source of truth**; LLM presents, engine reasons.
- **D5 · committed** — Every interaction is an **opportunity** to enrich the model; never manufacture signal.
- **D9 · irreversible** — LLM-inferred signals are low-certainty flagged evidence; **never alone raise a claim to firm**.

### Article II — Truth & assertion (S2)
- **D6 · irreversible/committed(numbers)** — **Assertion Policy: claim strength ≤ evidence strength.** Four rungs; no global threshold; Mentor OS *graduates* claims.
- **D7 · committed(tunable)** — Gates: any claim ≥3 attempts/≥2 items; firm certainty ≥~0.6+non-stale+≥2 items; mastery = sustained ≥2 spaced sessions.
- **D8 · irreversible** — **"Not enough data yet" is a first-class output.**
- **D10 · irreversible** — Every assertion is **reproducible** (pure replayable function of stored evidence + version).
- **D11 · irreversible** — Every assertion is **versioned**. Cheap-now / backfill-impossible → Phase-0/1 schema.
  *Evidence Vector: Volume·Diversity·Certainty·Consistency·Recency·Independence. Moat = **Trusted** Learner Model.*

### Article III — Action & planner (S3)
- **D12 · irreversible** — **Deterministic diagnosis→action in the engine**; Lucy voices the why.
- **D13 · committed** — Action from **diagnosis, not the "weak" label**; weak skill = a **"Learning Opportunity."** Extensible (P3).
- **D14 · irreversible** — Best action = **maximize expected next-attempt improvement**, **constrained by {coverage, prerequisite completion, retention}** (Goodhart guard).
- **D15 · committed** — Always the **smallest effective intervention**.
- **D16 · committed** — Optimize **learning momentum**.
- **D17 · irreversible** — Every action carries a **stored, falsifiable prediction** (Phase-0/1); voiced only at the Firm rung.

### Article IV — Evidence & proof (S4)
- **D18 · committed** — Success = within-learner next-attempt delta, as a **hierarchy (L1→L4)**; never vanity.
- **D19 · irreversible** — Phase-A metric is a **leading indicator, not causal proof** (→ P4); causal = holdout (Phase C).
- **D20 · committed** — Smallest slice = one loop, **technically AND educationally complete**.
- **D21 · committed** — Every recommendation is an experiment (Phase A: observation + stored prediction).
- **D22 · irreversible** — **Unknown outcomes preserved**, never inferred.
- **D23 · committed** — Every metric drives an engine or human decision — no vanity.

### Article V — Humanity & personalization (S5)
- **D24 · principle/committed** — Remediation must leave the learner feeling **real** progress (interleave ≥1 win item; ratio = config).
- **D25 · irreversible** — The planner **optimizes globally, not locally** (Progress > Precision).
- **D26 · irreversible** — **Three-layer separation of powers**, enforced; decorate, never rewrite.
- **D27 · irreversible** — **Motivation shapes the path, never the destination/standards/truth**; delay or cushion, never delete.
- **D28 · irreversible** — **Personalization is reversible** — derived-on-read from current evidence, never a sticky label.
- **D29 · committed** — **Personalization is earned** — graduates on evidence like an assertion (consumer of the Assertion Policy).
- **D30 · irreversible** — **Empathy never reduces transparency.**

### Article VI — Explainability & justification (S6)
- **D31 · irreversible** — **A decision does not exist until it can be justified.** Justification is the *parent* of the recommendation; no justification → no recommendation (or soft-rung only).
- **D32 · committed** — **Explainability is progressive** — default one-line human reason; evidence & audit trail on demand.
- **D33 · irreversible** — **One justification object, multiple renderings** (learner / developer / analytics) — the same object, never disagreeing. Fields: `evidence · diagnosis · action · expected outcome · certainty · alternatives considered`.
- **D34 · irreversible** — **The reason is engine-derived; Lucy phrases it, never invents it** (generalization of the backend-derived-citations rule).
- **D35 · irreversible** — **Every recommendation has a stable identity** (`recommendation_id` + diagnosis/policy versions + justification + prediction + outcome) — the **join key of the effectiveness loop**. Phase-0/1 schema.
- **D36 · committed** — **Explanations preserve causality** — always `evidence → diagnosis → action`, never reversed (never lead with the verdict).
- **D37 · irreversible** — **Predictions are visibly separated from facts** (P4 at the sentence level; learner-facing form of D17).
- **D38 · irreversible** — **Silence is preferable to fabricated certainty** — incomplete justification → delay / soft suggestion / "I don't know yet."

### Article VII — Restraint (S7)
- **D39 · irreversible** — **Silence is the default output; every proactive intervention is earned.** An interruption is an output and obeys P4/P8.
- **D40 · committed** — **Two modes, two bars:** *responsive* (invited — low bar) vs *proactive* (unsolicited — high bar: value of intervening > cost of interrupting). Proactive reserved for derailment / prerequisite-gate / decay-loss / rare meaningful milestone. Celebration is a proactive intervention. *(Architecture candidate: distinct `Respond()` vs `Intervene()` entry points.)*
- **D41 · committed** — **Restraint is a planner discipline, not a Lucy behavior** — the engine decides whether an intervention exists (D12); Lucy cannot self-initiate (D4/D26). Lucy owns communication only.
- **D42 · committed** — **Restraint's Phase-A metric = proactive-intervention acceptance rate** (accepted vs dismissed, via D22). Richer funnel (ignored→dismissed→accepted→completed→successful) later. Counterfactual value of silence needs a holdout (Phase C).
- **D43 · committed** — **Every session has an intervention budget** — caps *discretionary* interventions; **safety-critical ones bypass the cap / always win D44.** Fixed default in Phase A (personalizable later, D28).
- **D44 · committed** — **Interventions compete** — when several candidates exist, rank by value, highest wins, rest wait/drop. Phase-A fixed priority (safety > derailment > decay-loss > milestone); learned values Phase C. This is how the D43 budget is spent.

### Article VIII — Error & uncertainty (S8)
- **D45 · irreversible** — **Under error or uncertainty, Mentor OS fails toward humility, never confidence** — a detected inconsistency or low confidence degrades to a lower assertion rung; never hidden (P2 as an error stance).
- **D46 · irreversible** — **The learner may always challenge the model; the challenge triggers a re-test, not a rewrite.** Neither the model's estimate nor the learner's opinion is truth — the attempt stream arbitrates (D9 applied to the learner). Preserves D4 *and* agency.
- **D47 · committed** — **Mentor OS acknowledges its own falsified predictions** rather than hiding them (D17/D18/D21) — admitting a wrong recommendation builds trust like admitting uncertainty does. (Brief and factual, not self-flagellation — P6/P8.)
- **D48 · irreversible** — **On engine/provider failure, degrade to honesty, never a fabricated fallback** — "I can't assess this right now" over a guess; no junk persisted (D38 at system level).
- **D49 · committed** — **Errors are traceable and quarantinable** via versioning + reproducibility (D10/D11): trace a corruption to its version, invalidate its assertions, rebuild from the attempt stream — without destroying valid history.

## Open questions → carried into the Specification / Phase-B phase (not constitutional)

*(All eight constitutional articles are closed. The items below are **spec/Phase-B inputs**, not constitutional gaps.)*
- **Goal Engine (upstream of personalization):** the goal *selects the destination*; Phase B.
- **Goodhart constraints (D14):** coverage/prerequisite/retention before any Phase-C optimizer.
- **Intervention funnel (Phase B):** recommended→accepted→consumed→attempted→measured.
- **Threshold/ratio tuning (D7, D24):** against real Phase-A data.
- **Holdout / A-B (Phase C):** causal proof for D19.
- **Cold-start (Q9/Q10):** Day-1 behavior; generic→personalized trigger. **Brand:** internal vs public "AI Mentor".

## ADR candidates (when the freeze lifts)

1. **Skill graph schema** — `skill_nodes`, `skill_edges`, `content_item_skills`, `exercises.skill_id` (Phase 0).
2. **Learner-state + provenance** — `learner_skill_state`; **assertion versioning (D11)**, **stored predictions (D17)**, **recommendation identity (D35)** in the Phase-0/1 schema.
3. **Assertion Policy (D6/D7)** + the **Justification Object schema (D33)** as core contracts.
4. **Effectiveness metric (D18)** + measurement schema (+ `Outcome = Unknown`, D22).
5. Any change to the frozen [mentor-engine design doc](../learner-intelligence-mentor-engine-design.md) phase order or a locked principle.
