# Spec 2 — Attempt Stream & Evidence Model

> **Status:** ✅ **locked (2026-07-24)** · **Freeze-sensitivity:** Med-High (attempts reference exercises/
> lessons; skill mapping via the provisional `exercises.skill_id`) · **Depends on:** [Spec 1](01-learner-model.md)
> (this is the *sole writer* of its `learner_skill_state`) · **Supersedes:** the Phase-1 update/backfill
> in [design doc §5, §8](../learner-intelligence-mentor-engine-design.md) *under*
> [Constitution v1.0](../mentor-os-discovery/01-decisions-ledger.md).

## 1. Purpose

Spec 1 defined *what the learner model is*; **Spec 2 defines how it changes.** It owns the **attempt
stream** (the append-only event log that IS the mastery event source in Phase A), the **Evidence Vector**
(the six-dimensional read of how strong the evidence is), and the **BKT×decay update** that is the single
writer of `learner_skill_state`. This is the Observe→Understand edge of the loop.

**Out of scope (delegated):** what may be *claimed* from the evidence (rungs/gates/classification) → Spec 3;
choosing an action → Specs 4/5.

## 2. The attempt stream (append-only — INV-10)

Builds on the **existing** `ExerciseAttempt` ([`models/progress.py`](../../../backend/app/models/progress.py))
and `ChallengeAttempt` ([`models/challenge.py`](../../../backend/app/models/challenge.py)) — do not
rebuild them. Reconciliation deltas:

```
exercise_attempts   (EXISTING: user_id, exercise_id nullable SET NULL, exercise_revision_id,
                     lesson_id, is_correct, answer, created_at)
  + hint_count    Integer null      -- ADDED (design §1.2): nullable; client wiring is Phase 3
  + duration_ms   Integer null      -- ADDED: nullable; Phase 3

  RULE (INV-10): append-only. No UPDATE / DELETE of a persisted attempt, ever. A correction is a NEW
  attempt row. Enforce at the repository layer + a contract test (Spec 1 AC-9).
  skill mapping: attempt → exercise → exercises.skill_id (Spec 1). skill_id NULL (orphaned/legacy
  exercise) is TOLERATED: counted at lesson level, updates NO skill (graceful, never guessed).

challenge_attempts  (EXISTING: scores JSONB, feedback) — a STRONGER signal than MCQ (§4).
```

## 3. The Evidence Vector

Computed per `(user_id, skill_id)` from the attempt stream. This is the object the Assertion Policy
(Spec 3, D6/D7) gates on — Spec 2 *computes* it, Spec 3 *judges* it.

| Dimension | Definition | Phase-A availability |
|---|---|---|
| **Volume** | # attempts on the skill | ✅ now |
| **Diversity** | # distinct exercise identities (`slot_key`) attempted | ✅ now |
| **Consistency** | first-try-correct rate (memorize/guess proxy) | ✅ now |
| **Recency** | retrievability `R = exp(-Δt/half_life)` from `last_practiced_at` | ✅ now |
| **Certainty** | `(1 - 2^(-attempts/2)) × R` (statistical estimator) | ✅ now |
| **Independence** | are attempts independent? same-session clustering (`created_at` gaps), repeated `slot_key`, solved-after-hint | 🟡 **partial** now (clustering + repeat detection); full needs hint instrumentation (Phase 3) |

Independence ships partial and sharpens later — same shape as first-try-rate. It never *blocks* an
update; it *weights* how much a batch of attempts counts as evidence.

## 4. The update: BKT × decay (the engine logic)

Runs inside the single-writer contract `apply_attempt_evidence` (Spec 1 INV-1), per the attempt's
`skill_id`. Reconciled from design doc §5.

**BKT update** (params are `rule_version`-stamped, D11; MCQ defaults):
`P(L0)=0.25, P(T)=0.15, P(G)=0.25, P(S)=0.10`.
```
p = state.p_known                       # or P(L0) on first attempt
correct:  p_obs = p(1-S) / [ p(1-S) + (1-p)G ]
wrong:    p_obs = pS     / [ pS     + (1-p)(1-G) ]
p_known' = p_obs + (1-p_obs)·T          # transit
```
**Stronger signal for coding challenges** (D-…): a passed challenge is not a guess — feed the same
update with `P(G)=0.05`, treating `scores.correctness ≥ 70` as correct. This is how the challenge
signal *earns more weight* than an MCQ.

**Decay / stability** (design §5.2): on a **spaced** correct review (Δt ≥ ~1 day),
`half_life = min(half_life × 1.8, 180)`; a wrong answer resets it toward 1. `p_known` (once-learned)
persists; `R` (remembered-now) is derived on read (Spec 1 INV-4).

**Purity (INV-2):** the update is a pure function of `(prior state, attempt, engine_version)` — so
replaying the append-only stream reproduces the state exactly. No wall-clock, no randomness enters
`p_known` (Δt uses the attempt's stored `created_at`, not `now()`).

## 5. Inferred-signal channel (D9 / Spec 1 INV-6)

LLM/conversation-inferred signals (a suspected misconception from a reflection) enter a **separate,
flagged channel** — recorded as evidence, `source='inferred'`, that **may lower certainty or trigger a
probe but can NEVER write `p_known`.** Only attempt-derived evidence moves mastery. This is the write-path
enforcement of D4/D9; a contract test asserts an inferred signal leaves `p_known` unchanged (Spec 1 AC-7).

## 6. Public interfaces

```
record_attempt(user_id, exercise_id|challenge_id, is_correct|scores, answer, [hint_count, duration_ms])
        -> appends the (immutable) attempt, then calls apply_attempt_evidence for its skill_id
compute_evidence_vector(user_id, skill_id) -> EvidenceVector          # the six dimensions above
record_inferred_signal(user_id, skill_id, signal, source='lucy')      # flagged channel, never p_known
backfill(user_id) / rebuild_state(user_id, skill_id, engine_version)  # replay the stream (Spec 1 recovery)
```
`record_attempt` is the ONLY entry that writes mastery, and it does so only via Spec 1's
`apply_attempt_evidence`. Correctness for MCQ is still computed client-side today (existing
`AttemptRequest`); Spec 2 does not change that in Phase A but notes it as a known validity limit
(the mastery number is *provisional* until server-side grading / non-MCQ items land).

**Provisional-evidence rule (ratified 2026-07-24):** MCQ-derived evidence is tagged **lower-confidence**;
**MCQ alone may never reach the highest (Mastery) assertion rung** — that requires stronger evidence
(coding challenge / non-MCQ). Mastery is labeled *provisional* until so backed. Enforced in Spec 3.
Aligned with D8 (admit uncertainty) / D19 (don't overclaim).

## 7. Backfill (cold start, design §8)

Replay existing `exercise_attempts` oldest→newest per skill into `learner_skill_state`. **Must tolerate
`exercise_id IS NULL`** (use `exercise_revision_id` / the skill map) — an inner join would silently drop
orphaned attempts and understate mastery (existing `progress_repository` already tolerates this). New
learners start at `P(L0)=0.25` (`unknown` until they attempt) — no placement test (cold-start decision).

## 8. Invariants (adds to Spec 1's)

| # | Invariant | From |
|---|---|---|
| INV-11 | The BKT update is **deterministic and pure** given `(prior state, attempt, engine_version)`; no `now()`/randomness in `p_known`. | D10 (enables INV-2) |
| INV-12 | `record_attempt` is the **only** mutation path to `p_known`; the inferred channel never touches it. | D4, D9, Spec 1 INV-1/6 |
| INV-13 | Coding-challenge evidence uses a **lower guess** (higher confidence) than MCQ — signal strength is explicit, not incidental. | design §5.1 |
| INV-14 | An attempt whose `skill_id` is NULL updates **no** skill (counted at lesson level only) — never guessed onto a node. | D22 spirit |
| INV-15 | **Raw attempts are immutable** — no field on a persisted attempt ever changes; only *derived* state is replayed/recomputed. (INV-10 forbids delete/insert-over; INV-15 additionally forbids in-place field edits.) | D10, north-star #2 |

## 9. Dependencies & ADR links

- **Spec 1** — writes its `learner_skill_state` via the single contract; reads its skill map.
- Existing `ExerciseAttempt` / `ChallengeAttempt` / `progress_repository`.
- **ADR-C — ALTER `exercise_attempts`** (`hint_count`, `duration_ms`, nullable, `server_default` on the
  model per the CLAUDE.md hybrid-schema trap) + the **append-only enforcement** (INV-10).
- Reuses [ADR 0010](../../decisions/0010-exercise-identity-slot-key-vs-uuid.md) (attempts survive regeneration).

## 10. Freeze sensitivity — **Med-High**

Attempts already exist and are hierarchy-stable; the new coupling is **skill mapping via
`exercises.skill_id`** — which inherits Spec 1's *provisional* `framework_id` scope. If the skill-graph
attachment level changes post-hierarchy, the mapping (not the attempt schema) changes. The `ALTER
exercise_attempts` migration itself is low-risk and hierarchy-independent — it *could* land early if ever
desired, but stays parked with the rest.

## 11. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | BKT update matches known-value fixtures (hand-computed) across correct/wrong/first-attempt | §4 correctness |
| AC-2 | Replaying the append-only stream reproduces `learner_skill_state` byte-for-byte | INV-11 → Spec 1 INV-2 |
| AC-3 | A coding-challenge pass moves `p_known` **more** than an equivalent MCQ correct | INV-13 |
| AC-4 | An `record_inferred_signal` call leaves `p_known` unchanged | INV-12 (D9) |
| AC-5 | An attempt with `skill_id IS NULL` updates no `learner_skill_state` row | INV-14 |
| AC-6 | Backfill over a stream containing `exercise_id IS NULL` rows produces correct state (no dropped attempts) | §7 |
| AC-7 | The update uses the attempt's `created_at` for Δt, not `now()` (replay at any wall-clock is identical) | INV-11 |
| AC-8 | An in-place field UPDATE on a persisted attempt is rejected (raw immutability); only derived state recomputes | INV-15 |

---

**Reconciliation summary:** adopts the existing attempt tables (no rebuild); adds `hint_count`/
`duration_ms` + append-only enforcement (INV-10); formalizes the six-dimension Evidence Vector with
Phase-A availability; makes the BKT update **pure/replayable** (INV-11) and the inferred channel
**mastery-inert** (INV-12); pins the coding-challenge weighting (INV-13) and NULL-skill tolerance
(INV-14). No contradiction of the design doc — refinements the Constitution requires.
