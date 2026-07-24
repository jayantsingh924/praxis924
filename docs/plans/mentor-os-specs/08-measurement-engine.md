# Spec 8 — Measurement Engine

> **Status:** ✅ **locked (2026-07-24)** · **Freeze-sensitivity:** Med (joins recommendations + attempts +
> `skill_edges`) · **Depends on:** [Spec 5](05-action-planner.md) / [Spec 7](07-intervention-engine.md)
> (recommendation_id, prediction), [Spec 2](02-attempt-stream-evidence.md) (attempts),
> [Spec 1](01-learner-model.md) (graph) · **Implements:** Constitution **Article IV — Evidence**
> (D18–D22, D35, D47, D49).

## 1. Purpose

Spec 8 closes the loop: **did the recommendation work?** It joins a recommendation (via `recommendation_id`,
D35) to the learner's **next relevant attempt** and computes the within-learner mastery delta — the L1
north-star. Crucially, it is **honest about what that proves**: a leading indicator in Phase A, not causal
proof (D19).

## 2. The unit of measurement (D18)

`(recommendation → learner acts → next relevant attempt)`, keyed by `recommendation_id` + `skill_id`.
**Not** "any Lucy message," **not** lessons-completed or time-spent.

- **next relevant attempt** = the next attempt on the *same* skill or a skill that *depends on it*
  (`skill_edges`), within a configurable window.
- **"better"** = within-learner **pre/post** mastery delta on that skill, with a within-learner
  **quasi-control** (intervened skills vs the learner's other weak skills that got no recommendation).

## 3. The metric hierarchy (D18) — and when each is real

| Level | Metric | Phase |
|---|---|---|
| **L1 Engine** | recommendation → next-attempt delta (the north-star) | **Phase A** ✅ |
| **L2 Learner** | mastery growth, review debt, skill-graph coverage | **Phase A** (partial) ✅ |
| **L3 Product** | recommendation acceptance, return, satisfaction | Phase B |
| **L4 Outcome** | assessment / interview / job readiness | Phase D |

## 4. Honesty (D19) — the most important part

- Phase-A metrics are a **leading indicator (correlation), NOT causal proof.** We report *"learners who
  act on recommendations improve on the next attempt,"* never *"Mentor OS works."*
- **Selection bias** (motivated learners improve anyway) is only removed by a **randomized holdout** →
  Phase C. The Phase-A schema is built so a holdout slots in (D11 versioning tags which engine produced
  which recommendation).
- **This is P4 applied to ourselves** — the same evidence discipline we hold Lucy to, we hold our own
  effectiveness claims to.

## 5. Behavior

1. On a recommendation (Spec 5/7), the prediction + `recommendation_id` are already stored (D17/D35).
2. When the next relevant attempt arrives, compute `observed_delta` (pre/post) and compare to the
   `predicted` delta → **prediction_held** (feeds D47: falsified predictions are acknowledged, not hidden).
3. **Unknown-preserved (D22):** if the learner ignored it, there is no next attempt, or interventions
   **overlap** (ambiguous attribution) → `outcome='unknown'`. Never a guessed delta.
4. **Versioned (D49):** every measurement carries the `engine_version` that produced the recommendation;
   metrics are aggregated **within a version**, never mixed across — this is what makes the Phase-C A/B
   comparison valid.

```
measurement_records
  id                UUID PK
  recommendation_id UUID FK, indexed         -- the join key (D35)
  skill_id          UUID FK
  baseline          Float                     -- pre-recommendation mastery
  observed_delta    Float null                -- null while outcome='unknown'
  predicted_delta   Float                     -- from D17
  prediction_held   Boolean null              -- D47
  outcome_status    String default 'unknown'  -- measured | unknown | overlapping  (D22)
  window            Interval
  engine_version / rule_version               -- D49
  computed_at
```

## 6. Invariants

| # | Invariant | From |
|---|---|---|
| INV-52 | Unit = `(recommendation → act → next relevant attempt)` keyed by `recommendation_id`; never vanity metrics. | D18 |
| INV-53 | Phase-A metrics are **labeled leading-indicator, not causal** — no causal claim is emitted from correlation. | D19, P4 |
| INV-54 | **Unknown outcomes are preserved** (ignored / no-attempt / overlapping) — never a guessed delta. | D22 |
| INV-55 | **Falsified predictions are recorded and surfaceable** (`prediction_held=false`), never silently dropped. | D47 |
| INV-56 | Metrics are aggregated **within an `engine_version`**, never mixed across — the A/B substrate. | D49, D11 |
| INV-57 | The engine is **read-only** — it observes and never mutates learner truth, **recommendations, or history**; measurement is read-only analytics. | D4, D26 |

## 7. Public interfaces

```
record_outcome(recommendation_id)                 -> MeasurementRecord   # observes the next relevant attempt
get_effectiveness(engine_version, window)         -> L1 aggregate        # the north-star
get_learner_health(user_id)                        -> L2 metrics          # mastery growth, review debt, coverage
```
Read-only wrt learner truth. Callers: analytics, the admin surface, Spec 9 (Lucy may cite a *held*
prediction, never an unknown).

## 8. Dependencies & ADR links

- **Spec 5/7** (recommendation + prediction), **Spec 2** (attempts), **Spec 1** (graph for "relevant").
- **ADR-H — `measurement_records`** + the effectiveness-metric definition (D18) and the leading-indicator
  labeling (D19).

## 9. Freeze sensitivity — **Med**

Joins recommendations + attempts + `skill_edges` (for "dependent skill") — inherits the provisional skill
scope. Logic finalizable now; the "relevant attempt" traversal verifies against the completed graph at build.

## 10. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | Delta is within-learner pre/post keyed by `recommendation_id`; never lessons/time | INV-52 |
| AC-2 | An ignored / no-next-attempt / overlapping recommendation → `outcome='unknown'`, no guessed delta | INV-54 |
| AC-3 | A prediction that misses is recorded `prediction_held=false` and is surfaceable | INV-55 (D47) |
| AC-4 | The effectiveness API/record carries a "leading-indicator, not causal" flag; no causal claim is produced | INV-53 (D19) |
| AC-5 | Aggregating across two `engine_version`s is rejected / partitioned, never silently mixed | INV-56 |
| AC-6 | The engine performs zero writes to `learner_skill_state`, recommendations, or attempts | INV-57 |

---

**Reconciliation summary:** closes Article IV — the recommendation→next-attempt loop (D18) keyed by
recommendation identity (D35), labeled leading-indicator not proof (D19), Unknown-preserved (D22),
falsified-prediction-surfacing (D47), version-partitioned for future A/B (D49). Read-only. Mostly
integration over the identities Specs 5/7 already mint.
