# Spec 3 — Assertion Policy Service

> **Status:** ✅ **locked (2026-07-24)** · **Freeze-sensitivity:** Low (pure logic over Specs 1–2) ·
> **Depends on:** [Spec 1](01-learner-model.md) (state), [Spec 2](02-attempt-stream-evidence.md)
> (Evidence Vector) · **Implements:** Constitution **Article II — Truth** (D6–D8, D45) + the ratified
> provisional-MCQ rule.

## 1. Purpose

Specs 1–2 answer *what we know*. **Spec 3 answers what we are allowed to say.** It is the gate between
the learner model's raw estimates and any learner-facing claim — the executable form of the **Assertion
Policy** (D6): *claim strength ≤ evidence strength.* It classifies a skill's state and returns the
highest **rung** the evidence permits — never higher.

It is **read-only** (it judges, never writes) — the boundary between the Truth layer (Specs 1–2) and the
Decision/Expression layers. It owns no data.

## 2. The four rungs (D6) and their gates (D7)

| Rung | What may be said | Gate |
|---|---|---|
| **Silent / internal** | *(nothing to the learner)* — estimate still exists internally | any evidence, incl. zero |
| **Soft / exploratory** | "let's try some X", "this looks shaky" | ≥ 3 attempts across ≥ 2 distinct items |
| **Firm** | "X is a weak spot" / "X is solid" | certainty ≥ `T_firm` (~0.6) **and** non-stale (R ≥ `T_recent` ~0.5) **and** ≥ 2 distinct items; *"strong"* also first-try-rate ≥ 0.6 |
| **Mastery / high-stakes** | "you've mastered X" | Firm **sustained across ≥ 2 spaced sessions** **and** evidence includes a non-MCQ / challenge signal (provisional-MCQ rule) |

**Thresholds `T_*` are `rule_version`-stamped (D11)** — tunable without touching the architecture.
`Silent` is a **first-class, valid output** (D8), never a fabricated fill-in.

## 3. State classification (design §5.3)

Read from Spec 1 derivations + Spec 2 Evidence Vector:

| State | Condition |
|---|---|
| **unknown** | `attempts == 0` or `certainty < 0.2` — never assessed |
| **weak** | `effective_mastery < 0.6`, **OR** (`effective_mastery ≥ 0.6` **and** `first_try_rate < 0.5`) — the "memorized-not-understood" clause |
| **developing** | `0.6 ≤ effective_mastery < 0.8` |
| **strong** | `effective_mastery ≥ 0.8` **and** `first_try_rate ≥ 0.6` |

The memorized clause is the Phase-A, zero-new-column form of "memorized vs understood" (Spec 2 sharpens
it as hint/latency instrumentation lands). Naming: the estimator field is **`certainty`** (statistical),
never `confidence`/self-efficacy (that human axis is Phase B — do not conflate).

**Learner-facing framing (→ Spec 4/6, ratified):** the learner never sees a raw "mastery decreased." The
memorized state surfaces as a **diagnosis** — *"performance is improving, but evidence suggests recall
rather than durable understanding"* — so the engine may downgrade internally while the learner gets an
explanation, not a surprising number drop (D30).

## 4. The Assertion object (no naked claims — D31 seed)

`classify_skill` / `get_assertion` never returns a bare number. It returns:
```
Assertion {
  skill_id, state, rung,
  effective_mastery, certainty,          # value + how sure we are (P4)
  evidence_summary: { volume, diversity, consistency, recency, independence },   # the justification
  provisional: bool,                     # true while MCQ-only (below Mastery)
  rule_version, engine_version
}
```
This is the raw material Spec 6 (Justification Object) wraps and Spec 9 (Lucy) voices at the rung's
register. A claim without its `evidence_summary` is a contract violation (D31).

## 5. Public interfaces

```
classify_skill(user_id, skill_id)                 -> Assertion
may_assert(user_id, skill_id, claim="weak|strong|mastered") -> (bool, rung)   # the gate check
classify_framework(user_id, framework_id)         -> [Assertion]              # for the progress surface
```
All **read-only.** No method mutates `learner_skill_state` (INV below). Callers: Diagnosis (Spec 4)
consumes `state`; Justification (Spec 6) wraps `Assertion`; Lucy (Spec 9) voices it per rung.

## 6. Invariants

| # | Invariant | From |
|---|---|---|
| INV-16 | A claim's **rung never exceeds** what its evidence gate permits — `claim strength ≤ evidence strength`. | D6 |
| INV-17 | **MCQ-only evidence never reaches the Mastery rung** — the top rung requires a non-MCQ/challenge signal. | Spec 2 provisional rule (D19) |
| INV-18 | **"Not enough data yet" (Silent/insufficient) is a valid return** — never a fabricated estimate to fill a gap. | D8 |
| INV-19 | The service is **read-only** — it never writes learner state (Truth↔Decision boundary). | D4, D26 |
| INV-20 | Every returned `Assertion` **carries the evidence that justifies it** — no naked claim. | D31 |
| INV-21 | **Stale evidence cannot be Firm** — high `p_known` with low `R` degrades the rung (recency gate). | D6, decay |
| INV-22 | **Assertions strengthen only through new qualifying evidence**, never through a threshold or rendering change. A `rule_version` change never silently upgrades a stored assertion's rung — it triggers an explicit recompute-by-replay (D10/D11). *(Assertions may still weaken from decay / wrong answers — that is evidence.)* | D10, D11 |

## 7. Dependencies & ADR links

- **Spec 1** (state derivations: effective_mastery, certainty), **Spec 2** (Evidence Vector, signal type).
- Feeds **Spec 4** (Diagnosis reads `state`), **Spec 6** (wraps `Assertion`), **Spec 9** (Lucy voices per rung).
- **ADR-D — Assertion Policy contract**: the rung/gate table + `rule_version` threshold config as a
  first-class, versioned artifact (so a threshold change is an auditable event, D11).

## 8. Freeze sensitivity — **Low**

Pure logic over Specs 1–2; no direct content-hierarchy coupling of its own. It inherits the provisional
skill scope only transitively (through the state it reads). Safe to finalize now.

## 9. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | < 3 attempts or < 2 distinct items → `Silent`/insufficient, never a number | INV-18, D7 |
| AC-2 | High-volume **MCQ-only** evidence never returns the Mastery rung | INV-17 |
| AC-3 | `effective_mastery ≥ 0.6` with `first_try_rate < 0.5` classifies **weak** (memorized clause) | §3 |
| AC-4 | High `p_known` + low `R` (stale) cannot be Firm | INV-21 |
| AC-5 | The service performs **zero writes** to `learner_skill_state` (read-only architecture test) | INV-19 |
| AC-6 | Every `Assertion` includes a non-empty `evidence_summary` | INV-20 |
| AC-7 | Raising a `rule_version` threshold re-classifies deterministically (same inputs, new version → new rung) | D11 |
| AC-8 | A `rule_version` change does **not** silently upgrade a stored assertion's rung — strengthening requires new evidence or an explicit replay | INV-22 |

---

**Reconciliation summary:** makes the Constitution's Assertion Policy executable — four rungs + gates
(D6/D7), state classification with the memorized clause (§5.3), the ratified MCQ-Mastery cap (INV-17),
"not enough data" as a valid output (INV-18), read-only judging (INV-19), and no-naked-claims (INV-20).
Pure refinement; no new philosophy.
