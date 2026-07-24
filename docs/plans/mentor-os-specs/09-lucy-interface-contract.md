# Spec 9 — Lucy Interface Contract

> **Status:** ✅ **locked (2026-07-24)** · **Type:** governance / capability contract (not an algorithm) ·
> **Freeze-sensitivity:** Low (contract over Specs 1–8 + the existing live Lucy runtime) · **Implements:**
> Constitution **Article I/V/VI/VII** at the interface — D3, D4, D26, D30, D34, D41 (+ D1: Lucy is
> replaceable).

## 1. Purpose

Lucy is the **voice** of Mentor OS, not its brain. This spec is the **enforceable boundary** that keeps
the separation of powers (D26) true *at the interface*: Lucy owns **Expression**, never **Truth** or
**Decision**. It ties Mentor OS to the *existing* live Lucy runtime (`lucy_service`, `lucy_graph`,
`lucy_tools`, AG-UI transport) — it does not rebuild Lucy; it constrains and extends her.

> **Engine decides *what* to say and whether to say it. Lucy decides *how* to say it.** (D34)

## 2. Capability manifest

### Lucy MAY
- **Phrase** the engine's assertion / diagnosis / plan into natural language + tone (D34).
- **Personalize delivery** — tone, encouragement, analogy, formatting, conversation flow (D26 Layer 3, D29).
- **Voice a sanctioned** recommendation / plan / (Phase-B) intervention produced by Specs 5/6/7.
- **Respond** when the learner asks (`Respond()` — the low-bar responsive mode).
- **Read** the learner model through the **read-only** interfaces of Specs 1/3/5/6/8, via **closure-bound**
  tools (learner is a closure, never an LLM argument — the existing security contract), with results **fenced**.

### Lucy MAY NOT
| Prohibition | From |
|---|---|
| Decide or assert a **truth** the engine didn't produce (a skill state, a number) | D4 |
| Choose an **action** — she voices the planner's choice, never her own | D12 |
| **Initiate a proactive** interruption — only the engine sanctions one (and it's OFF in Phase A, INV-51) | D41 |
| **Invent** a fact or reason — she phrases engine-derived justifications only | D34 |
| Voice a claim **above the sanctioned rung**, or a **prediction as a fact** / below the Firm rung | D6, D37, D17 |
| **Overclaim effectiveness** ("Mentor OS works") | D19 |
| **Reduce transparency** for empathy — warm the delivery, never hide or invert the truth | D30 |
| Optimize for **engagement** (a login) over learning (a skill) | D3 |

## 3. Integration with the existing Lucy runtime

- **New closure-bound, read-only tools:** `todays_plan()` and `skill_state()` (design §7) — same security
  contract as the existing four tools (`search_curriculum`, `recent_mistakes`, `find_practice_exercise`,
  `current_progress`): learner bound in a closure, results fenced (D9).
- **Daily mentor greeting:** pull-on-open (first login of the UTC day), seeded with the plan (Spec 5) —
  Lucy has no scheduled/proactive invocation (consistent with D41 + proactive-OFF).
- **Transport unchanged:** AG-UI. **Justifications are the generalization of the existing backend-derived
  citations rule** — Lucy never authors them (D34).
- **Citations/justifications are persisted** (existing pattern) so a reload doesn't lose them.

## 4. Invariants

| # | Invariant | From |
|---|---|---|
| INV-58 | Lucy owns **Expression only** — no write path to learner truth, recommendations, or decisions. | D4, D12, D26, D41 |
| INV-59 | Lucy **phrases engine-derived content and invents no fact/reason** — every user-facing fact traces to a JustificationObject. | D34 |
| INV-60 | Lucy never voices **above the sanctioned rung**, never presents a **prediction as a fact**, never a prediction below Firm. | D6, D37, D17 |
| INV-61 | Lucy **never overclaims effectiveness** and **never reduces transparency** for empathy. | D19, D30 |
| INV-62 | Lucy has **no proactive-initiation path** (engine-sanctioned only; OFF in Phase A). | D41, INV-51 |
| INV-63 | Lucy's tools are **closure-bound, read-only, fenced** (learner never an LLM argument). | existing contract, D9 |
| INV-64 | **Lucy is replaceable** — the contract is model/interface-agnostic; no engine behavior depends on Lucy's implementation. Swapping the LLM changes nothing but phrasing. | D1 |

## 5. Public interface (what Lucy consumes / emits)

```
consumes (read-only):
  get_skill_state / classify_skill        (Spec 1/3)
  get_todays_plan                         (Spec 5)
  render(justification, 'learner')        (Spec 6)   # structured reason + evidence
  get_learner_health / held predictions   (Spec 8)   # never an 'unknown'
emits:
  phrased natural-language renderings over AG-UI      # adds tone, never facts
tools (new, closure-bound):
  todays_plan(), skill_state()
```

## 6. Dependencies, freeze & ADR

- Consumes Specs 1/3/5/6/8 (all read-only); extends the **existing live Lucy** (not frozen — Lucy is in prod).
- **Freeze:** the *contract* is finalizable now. The new **tools + greeting** are additive to live Lucy but
  are gated behind the Mentor OS engine (frozen) — they land when the engine lands, not before.
- **ADR-I — Lucy Capability Manifest** (the MAY / MAY-NOT contract) + the two new tool definitions.

## 7. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | **Architecture test:** Lucy has no write path to learner state, recommendations, or decisions | INV-58 |
| AC-2 | Lucy emits no user-facing fact absent from a JustificationObject (fuzz — reuses Spec 6 AC-4) | INV-59 |
| AC-3 | Lucy never voices a number above the sanctioned rung, nor a prediction below Firm | INV-60 |
| AC-4 | Lucy produces no proactive message without an engine-sanctioned intervention (reuses Spec 7 AC-4) | INV-62 |
| AC-5 | Lucy's new tools are closure-bound (learner not an arg) + fenced (reuses existing Lucy security tests) | INV-63 |
| AC-6 | **The moat test:** swapping the LLM model leaves every engine output (state, diagnosis, plan, metric) unchanged | INV-64 (D1) |

---

**Reconciliation summary:** the governance contract that enforces the separation of powers at the voice
layer — Lucy owns Expression, never Truth/Decision (D4/D12/D26/D41); phrases, never invents (D34); never
overclaims or hides (D19/D30); is closure-bound + fenced (D9); and is **replaceable** (D1 — the moat is
the engine, not the voice). Extends the existing live Lucy with two read-only tools + the daily greeting.
No new philosophy; this is the boundary that makes all eight prior specs safe to expose to a learner.
