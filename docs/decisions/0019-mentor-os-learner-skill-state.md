# 0019. Mentor OS Learner Skill State — the canonical learner model (Phase 1)

**Status:** ACCEPTED · **Mentor OS Phase A — R&D stream** (product-owner authorized). Contract **FROZEN** before code.
**Date:** 2026-07-24
**Builds on:** [Constitution v1.0](../plans/mentor-os-discovery/01-decisions-ledger.md) (D4, D6, D9, D10, D11, D19, D22, D26),
[Spec 1 — Learner Model](../plans/mentor-os-specs/01-learner-model.md),
[Spec 2 — Attempt Stream & Evidence](../plans/mentor-os-specs/02-attempt-stream-evidence.md),
[Spec 3 — Assertion Policy](../plans/mentor-os-specs/03-assertion-policy.md),
[ADR 0018](0018-mentor-os-skill-graph-schema.md) (skill graph), [ADR 0010](0010-exercise-identity-slot-key-vs-uuid.md) (attempts survive regeneration).

## Context

`learner_skill_state` is **THE canonical learner model** — every future Mentor OS subsystem (Lucy,
recommendations, daily planner, weakness detection, progress timeline, analytics, notifications) **reads
it**. A wrong contract here is the one migration that ripples through the whole system, so it is frozen in
this ADR *before* implementation. It is a **materialized projection** (D10/D11) of the append-only attempt
stream — a rebuildable cache, **never a source of truth.**

**Fork check (blocker #4):** I looked for a genuine open fork with material trade-offs. There is none — the
Constitution (D4/D10/D11/D22) plus Spec 1/2/3 already determine every load-bearing choice (projection-not-
truth, single-writer, replayable, versioned, decay-on-read, synchronous-in-Phase-A). This ADR *formalizes*
those into one contract; it does not decide anything new. Where the design had a latent choice
(incremental-update vs always-replay), the Constitution's rebuildability rule settles it (see §4).

## Decision

### 1. Entity responsibilities

`learner_skill_state` — **one row per `(user_id, skill_id)`** — holds the *current projected* latent
mastery + denormalized evidence counters + version stamps. It is the Truth layer's per-learner projection.

```
learner_skill_state
  id                UUID PK
  user_id           UUID FK → users.id       ON DELETE CASCADE, indexed
  skill_id          UUID FK → skill_nodes.id ON DELETE CASCADE, indexed
  p_known           Float default 0.25        -- BKT latent P(mastered); written ONLY by the single writer
  half_life_days    Float default 1.0         -- decay stability
  last_practiced_at DateTime(tz) null
  attempts          Integer default 0         -- denormalized, rebuildable counters …
  first_try_correct Integer default 0         --   (memorize/guess proxy — Spec 3)
  distinct_items    Integer default 0         --   (D7 "≥2 distinct items" gate)
  engine_version    String not null           -- D11: BKT/decay algorithm identity
  rule_version      String not null           -- D11: params/thresholds config identity
  evidence_hash     String null               -- D10: fingerprint of contributing attempts
  updated_at        DateTime(tz)
  UNIQUE (user_id, skill_id)
```

**It does NOT own:** the attempt log (that is `ExerciseAttempt`/`ChallengeAttempt` — the *event source*);
claim gating / rungs (Spec 3, reads this); diagnosis / planning (Spec 4/5, read this). **Effective mastery,
certainty, and state classification are DERIVED on read (§5), never stored.**

### 2. Single-writer contract

**Exactly one code path writes `p_known`: `apply_attempt_evidence(user_id, skill_id, evidence, *,
engine_version, rule_version)`**, called from `record_attempt` and the challenge-grade path. No other
module — **especially Lucy / the LLM** — may set `p_known` (D4, D9; Spec 1 INV-1/INV-6). Enforced by an
**AST/architecture test** (mirrors the LangGraph-native-provider ban, ADR 0009): the build fails if any
module outside the mastery writer assigns `learner_skill_state.p_known`.

The **inferred-evidence channel** (LLM/reflection signals) is **Phase B** and, when it lands, writes a
*separate flagged* store — never `p_known`. Phase 1 has no inferred channel, so single-writer holds trivially.

### 3. Attempt-stream interaction

The attempt stream (`ExerciseAttempt`, `ChallengeAttempt`) is **append-only + immutable** (ADR 0018 family,
INV-10/INV-15) and **IS the mastery event source in Phase A.** Flow on a new attempt:
1. Append the (immutable) attempt row.
2. Resolve its skill via `exercises.skill_id`. **`skill_id IS NULL` → update NO skill** (D22 / ADR 0018
   INV-14) — an untagged exercise is never guessed onto a node.
3. Call `apply_attempt_evidence` for that skill.

`Δt` for decay uses the **attempt's stored `created_at`**, never `now()` (purity — §4).

### 4. Rebuildability guarantees (the crux)

`learner_skill_state` is a **cache**: `rebuild(user, skill, engine_version)` — replaying that learner's
attempts on that skill oldest→newest — **equals the stored state byte-for-byte** (D10; Spec 1 INV-2). This
is why "store current state only" is Constitution-compliant with principle #2 ("never store state without
history"): **the attempt stream IS the history**; `p_known` is only its latest projection.

- The **incremental update on write MUST equal the in-order replay.** BKT is an order-dependent Markov
  update, so this holds *iff attempts are applied in `created_at` order.*
- **Replay is the canonical recovery/verification path** (D49 — trace, quarantine, rebuild). `evidence_hash`
  fingerprints the contributing attempts so a stale/divergent projection is detectable.
- **Out-of-order insertion** (rare: a backfill, a late-arriving attempt) invalidates the incremental value
  → the row is reconciled by a **replay**, never by patching `p_known`.

### 5. BKT × decay ownership

A **pure `mastery_service` owns the math** — a pure function of `(prior_state, attempt, engine_version)`
with **no `now()` and no randomness** (INV-11), unit-tested against hand-computed known-value fixtures.

- **BKT** (`rule_version`-stamped params): `P(L0)=0.25, P(T)=0.15, P(G)=0.25` (MCQ) / **`P(G)=0.05`
  (coding challenge — a pass is not a guess; INV-13)**, `P(S)=0.10`.
- **Decay:** on a *spaced* correct review (`Δt ≥ ~1 day`) `half_life = min(half_life × 1.8, 180)`; a wrong
  answer resets it toward 1. `p_known` (once-learned) persists.
- **Derived on read (never stored, INV-4):** `R = exp(-Δt/half_life)`; `effective_mastery = p_known × R`;
  `certainty = (1 - 2^(-attempts/2)) × R`. So decay needs **no cron**. Spec 3 classifies state from these.

### 6. Versioning strategy

`engine_version` (algorithm identity) + `rule_version` (params/thresholds identity) + `evidence_hash`
(contributing-attempts fingerprint). **Cheap now / impossible to backfill → in the schema from day one**
(D11). On a **version bump**, states are **recomputed by replay** — never migrated in place — and assertions
from an obsolete version are identifiable/invalidatable (D49). **Metrics never mix `engine_version`s** — this
is what makes the Phase-C holdout/A-B valid (Spec 8 INV-56).

### 7. Event flow

```
attempt (append-only, immutable — created_at is the clock)
  → resolve skill via exercises.skill_id     (NULL → no skill update, D22)
  → apply_attempt_evidence(user, skill, evidence, engine_version, rule_version)   [SINGLE WRITER]
        → BKT update (pure) → p_known'
        → decay/half_life update (uses attempt.created_at, not now())
        → counters: attempts, first_try_correct, distinct_items
        → stamp engine_version, rule_version, evidence_hash
  → UPSERT learner_skill_state (UNIQUE user_id, skill_id)
READS: get_skill_state → derive effective_mastery / certainty ON READ.  Spec 3/4/5/9 are READ-ONLY consumers.
```
**Phase A is synchronous** (update inside `record_attempt`, design §5.1). The append-only `learner_events`
log + async processing is **Phase B (Observe engine)** — it keys off the *same* `user_id`/`skill_id`, so it
slots in without reworking this table (Constitution binding constraint).

### 8. Invariants (each a build-failing contract test)

| # | Invariant | From |
|---|---|---|
| INV-A | **Single writer** — only `apply_attempt_evidence` assigns `p_known` (AST test). | D4/D9, Spec 1 INV-1 |
| INV-B | **Rebuildable** — in-order replay of attempts == stored state, byte-for-byte. | D10, Spec 1 INV-2 |
| INV-C | **Pure update** — deterministic in `(prior, attempt, version)`; no `now()`/random; `Δt` from `attempt.created_at`. | INV-11 |
| INV-D | **Versioned** — every row has `engine_version` + `rule_version`; no cross-version aggregation. | D11 |
| INV-E | **Inferred-inert** — LLM/reflection signals never write `p_known`. | D9, Spec 1 INV-6 |
| INV-F | **NULL-skill tolerant** — an attempt with `skill_id IS NULL` updates no state. | D22, ADR 0018 INV-14 |
| INV-G | **Challenge weighting** — challenge evidence uses a lower guess than MCQ. | Spec 2 INV-13 |
| INV-H | **Derived-on-read** — `effective_mastery`/`certainty` are computed, never stored. | D28/INV-4 |

### 9. Migration strategy

- **`learner_skill_state`** — new table, `create_all`-additive; the migration **has_table-guards** its
  creation (create_all/CD race, same pattern as ADR 0018).
- **`exercise_attempts.hint_count` + `duration_ms`** — nullable ALTER, added **now** (unused until the
  Phase-3 client wiring) so the memorize-vs-understood instrumentation needs no later schema change. Nullable
  ⇒ no `server_default` required.
- **Backfill** — a one-off, **idempotent** script replays existing `exercise_attempts` (oldest→newest per
  skill) into `learner_skill_state`, tolerating `exercise_id IS NULL` (use `exercise_revision_id`/skill map).
  It only produces state for **skill-tagged** exercises, so it is a no-op until the Phase-0 tagging pass runs
  (post-beta). Because rebuild == replay, re-running is safe.
- **Version bump** — recompute-by-replay, never an in-place `p_known` ALTER.

## Consequences

- Empty table + two nullable columns land in prod on deploy (create_all + guarded migration) — **no
  behavioral change** (R&D stream, no learner-facing surface until Phase 2).
- **The learner-state contract is now frozen:** every future subsystem reads `get_skill_state` and **never
  writes** `learner_skill_state`. Lucy, recommendations, planner, and analytics are all read-only consumers
  by contract (D26) — enforced by the single-writer AST test.

## Out of scope (later)

- Assertion Policy rungs/gates (Spec 3, reads this) · daily planner (Spec 5) · Lucy tools (Spec 9).
- The `learner_events` append-only log + async processing + the inferred-evidence channel → **Phase B**.
