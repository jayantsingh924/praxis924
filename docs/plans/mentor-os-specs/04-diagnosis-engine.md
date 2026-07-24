# Spec 4 — Diagnosis Engine

> **Status:** ✅ **locked (2026-07-24)** · **Freeze-sensitivity:** Med (reads `skill_edges`, provisional
> scope) · **Depends on:** [Spec 1](01-learner-model.md) (graph + prerequisites), [Spec 2](02-attempt-stream-evidence.md)
> (Evidence Vector), [Spec 3](03-assertion-policy.md) (state) · **Implements:** Constitution **Article III
> — Action** (D12, D13, P3).

## 1. Purpose

Specs 1–3 answer *what we know* and *what we may say*. **Spec 4 answers "why is this a Learning
Opportunity?"** — it turns a weak `state` into a **diagnosis** (D13: diagnosis, not the "weak" label).
The diagnosis names the *cause*, and the cause names the action (Spec 5 maps it). Deterministic,
engine-side, **no LLM** (D12).

**Out of scope:** the action itself (Spec 5); how it's explained/voiced (Specs 6/9).

## 2. The diagnosis set (D13 seed — extensible, P3)

A **registry** (not a hardcoded enum) so new types add without schema change (P3). Phase-A seed:

| Diagnosis | Read from | Action (Spec 5) |
|---|---|---|
| **never-attempted** | Spec 3 state = unknown | teach first (lesson) |
| **weak-prerequisite** ⭐ | a prerequisite (`skill_edges`) is `< developing` | **fix the deepest unmet prerequisite first** |
| **decaying** | high `p_known`, low `R` (stale) | short spaced review |
| **looks-memorized** | `effective_mastery ≥ 0.6`, `first_try_rate < 0.5` | varied/transfer practice — framed as *recall vs durable understanding*, never "score dropped" (D30) |
| **repeated-mistake** | same wrong pattern on the skill | name the misconception + worked example |
| **low-mastery-low-volume** | weak, none of the above | more practice |

## 3. Diagnosis logic — prerequisite-first (the moat behavior ⭐)

The ordering is the point, and it's **topological**:

1. **Traverse prerequisites (`skill_edges`) first.** If any prerequisite is `< developing`, the
   diagnosis is **weak-prerequisite**, pointing at the **deepest unmet prerequisite** (walk to the root
   of the weakness). Practicing the current skill is futile while its base is broken — and *no generic
   chatbot can produce this*, because it has no prerequisite graph and no measured base-skill state.
   This is D13's ⭐ made executable.
2. **Only if all prerequisites hold**, classify by the skill's own evidence: unknown → never-attempted;
   stale → decaying; memorized clause → looks-memorized; repeated wrong pattern → repeated-mistake;
   else → low-mastery-low-volume.

Output — **exactly one primary diagnosis** (+ optional supporting), so the Planner gets a focused input (INV-29):
```
Diagnosis {
  skill_id,
  primary:    { type, reason, evidence_summary, prerequisite_chain? },  # drives the plan (Spec 5)
  supporting: [ { type, reason } ]                                      # other issues detected, non-driving
}
```

## 4. Invariants

| # | Invariant | From |
|---|---|---|
| INV-23 | Diagnosis is **deterministic and engine-side** — no LLM in the path. | D12 |
| INV-24 | Always returns a **cause (diagnosis), never just "weak."** | D13 |
| INV-25 | **Prerequisite-first:** if a prerequisite is weak, that is the diagnosis (deepest unmet node), regardless of the skill's own attempts. | D13 ⭐ |
| INV-26 | Every diagnosis **carries its evidence** — no naked diagnosis. | D31 |
| INV-27 | The engine is **read-only** — reads the model, writes nothing. | D4, D26 |
| INV-28 | The diagnosis set is an **extensible registry** — a new type adds without schema change or touching existing types. | P3 |
| INV-29 | Returns **exactly one primary diagnosis** (+ optional supporting) — never a flat set of co-equal issues, so the Planner (Spec 5) gets a focused, deterministic input. | planning determinism |

## 5. Public interfaces

```
diagnose(user_id, skill_id)                  -> Diagnosis
diagnose_learner(user_id, framework_id)      -> [Diagnosis]   # prioritized Learning Opportunities, for Spec 5
```
Read-only. Callers: **Spec 5** (Planner maps diagnosis → action), **Spec 6** (wraps the reason + evidence).

## 6. Dependencies & ADR links

- **Spec 1** (skill graph + `get_prerequisites`), **Spec 2** (Evidence Vector), **Spec 3** (state).
- Feeds **Spec 5** (Action Planner), **Spec 6** (Justification).
- **ADR-E — Diagnosis registry**: the extensible taxonomy contract (P3) + the prerequisite-traversal rule.

## 7. Freeze sensitivity — **Med**

Reads `skill_edges` / prerequisites, which inherit Spec 1's *provisional* `framework_id` scope. If the
graph's shape or scope changes post-hierarchy, the traversal is unaffected in *logic* but re-runs against
the new edges. No schema of its own. Safe to finalize the logic now; verify the graph shape at build time.

## 8. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | A skill with a weak prerequisite → **weak-prerequisite**, pointing at the deepest unmet node, even if the skill itself has attempts | INV-25 ⭐ |
| AC-2 | Same inputs → same diagnosis (deterministic); no LLM invoked (architecture test) | INV-23 |
| AC-3 | Every `Diagnosis` has a non-empty `evidence_summary` | INV-26 |
| AC-4 | The memorized clause yields **looks-memorized** with recall-vs-understanding framing, not a "mastery dropped" signal | §2, D30 |
| AC-5 | The engine performs zero writes to learner state | INV-27 |
| AC-6 | Registering a new diagnosis type requires no schema change and does not alter existing diagnoses | INV-28 |
| AC-7 | `diagnose` returns exactly one `primary`; other detected issues appear as `supporting`, not co-primary | INV-29 |

---

**Reconciliation summary:** makes Article III's diagnosis-not-label rule executable — a prerequisite-first
topological diagnosis (the ⭐ moat action), an extensible registry (P3), evidence-carrying diagnoses (D31),
deterministic + read-only (D12/D26), and the memorized state surfaced as a *diagnosis*, not a number drop
(D30). No new philosophy.
