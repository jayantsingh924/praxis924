# Spec 1 — Learner Model

> **Status:** ✅ **locked (2026-07-24)** · **Freeze-sensitivity:** ✅ Resolved — `framework_id` skill
> scope **VERIFIED** 2026-07-24 (backend V2 frozen; Framework is the content-owning leaf, §9) · **Supersedes:** the Phase-0/1 schema in
> [learner-intelligence-mentor-engine-design.md §3](../learner-intelligence-mentor-engine-design.md)
> *under* [Constitution v1.0](../mentor-os-discovery/01-decisions-ledger.md). Governing rule: a spec may
> refine that design, never contradict the Constitution.

## 1. Purpose

The Learner Model is the **Truth layer** (separation of powers, D26): the single, authoritative,
evidence-derived representation of what a learner knows. It is *the moat* (D1) — the thing a generic
chatbot cannot have. Everything else (Diagnosis, Planner, Justification, Lucy) **reads** it; only the
attempt-replay path **writes** it.

Two parts:
- **The skill graph** — the structure knowledge is measured against (framework-scoped prerequisite DAG).
- **The per-learner state** — a rebuildable *projection* of the learner's attempt stream onto that graph.

**Out of scope (delegated):** how attempts mutate the state (BKT×decay update, Evidence Vector) → Spec 2;
what may be *claimed* from the state (rungs/gates/state-classification) → Spec 3.

## 2. Responsibilities

| Owns | Does NOT own |
|---|---|
| Skill-graph schema + graph invariants (DAG, admin-protection) | The mastery update algorithm (Spec 2) |
| `learner_skill_state` schema + versioning | The Assertion Policy / claim gating (Spec 3) |
| Read-side derivations intrinsic to the model (effective mastery via decay-on-read, certainty) | Diagnosis, planning, intervention (Specs 4/5/7) |
| The write **contract** (only the replay path writes; reproducible; versioned) | Recommendation/measurement records (Specs 6/8) |

## 3. Canonical schema

Reconciled from the design doc; **bold = added by this spec to satisfy the Constitution.**

```
skill_nodes                                  -- the graph (per framework)
  id              UUID PK
  framework_id    UUID FK → frameworks.id  ON DELETE CASCADE, indexed   -- ✅ VERIFIED scope (2026-07-24): Framework is the frozen content-owning leaf (§9)
  name            String(120)
  slug            String(120)                -- unique within framework
  description     Text null
  order_index     Integer default 0
  source          String(20) default 'ai'    -- 'ai' | 'admin'  (admin never overwritten, INV-8)
  created_at / updated_at
  UNIQUE (framework_id, slug)

skill_edges                                  -- prerequisite DAG
  id, skill_id FK→skill_nodes CASCADE, prerequisite_id FK→skill_nodes CASCADE
  UNIQUE (skill_id, prerequisite_id)         -- app-level cycle rejection (INV-7)

content_item_skills                          -- lesson → skills (many-to-many)
  content_item_id UUID FK→content_items CASCADE, skill_id UUID FK→skill_nodes CASCADE
  PRIMARY KEY (content_item_id, skill_id)

exercises.skill_id  UUID FK→skill_nodes ON DELETE SET NULL, nullable, indexed
                                             -- SET NULL: a node can be re-derived without destroying the exercise

learner_skill_state                          -- one row per (learner, skill); a PROJECTION, not truth-of-record
  id                UUID PK
  user_id           UUID FK→users CASCADE, indexed
  skill_id          UUID FK→skill_nodes CASCADE, indexed
  p_known           Float default 0.25         -- BKT latent P(mastered)  [written only by Spec 2]
  half_life_days    Float default 1.0          -- decay stability
  last_practiced_at DateTime(tz) null
  attempts          Integer default 0          -- denormalized, rebuildable counters …
  first_try_correct Integer default 0          -- (memorize/guess proxy)
  distinct_items    Integer default 0          -- ← ADDED: D7 needs "≥2 distinct items"
  engine_version    String  not null           -- ← ADDED (D11): BKT/decay algorithm version
  rule_version      String  not null           -- ← ADDED (D11): threshold/policy config version
  evidence_hash     String  null               -- ← ADDED (D10): fingerprint of the attempts that produced this row
  updated_at        DateTime(tz)
  UNIQUE (user_id, skill_id)
```

**Derived on read (never stored — INV-4):**
```
retrievability R  = exp(-Δt / half_life_days),  Δt = now - last_practiced_at
effective_mastery = p_known × R
certainty         = (1 - 2^(-attempts/2)) × R          -- statistical estimator confidence (NOT self-efficacy)
```
State classification (unknown/weak/developing/strong) is **Spec 3's** job; Spec 1 exposes the raw inputs.

## 4. Invariants (derived from the Constitution — each is a build-failing contract)

| # | Invariant | From |
|---|---|---|
| INV-1 | `learner_skill_state` is written **only** by the attempt-replay/update path; no other code (esp. Lucy/LLM) may set `p_known`. | D4, D26 |
| INV-2 | State is **fully rebuildable** by replaying the learner's attempt stream at a given `engine_version`: `rebuild(attempts, v) == stored`. | D10 |
| INV-3 | Every row carries `engine_version` + `rule_version`; state from version X is never silently mixed with version Y. | D11 |
| INV-4 | Effective/display mastery is **derived on read**; personalization is never a stored sticky label — improving evidence hardens the path automatically. | D28 |
| INV-5 | The model exposes raw signals (attempts, first_try, distinct_items, last_practiced, certainty) but **never itself decides what may be claimed**. | D6, D8 |
| INV-6 | LLM/conversation-inferred signals may be recorded as flagged-inferred evidence but **never write `p_known`**. | D9 |
| INV-7 | `skill_edges` form a **DAG**; a cycle-creating insert is rejected. | Article III |
| INV-8 | `source='admin'` skill nodes are **never overwritten** by regeneration. | design §4.4 (mirrors slot_key) |
| INV-9 | A learner challenge or a discovered corruption **never edits state in place** — both resolve via re-test / replay, preserving INV-2. | D46, D49 |
| INV-10 | **Attempt history is append-only** — attempts are never edited or deleted; a correction is a *new* event or a replay. Replay (INV-2) and versioning (INV-3) depend on this. | D10, D11, north-star #2 |

## 5. Public interfaces

**Reads (all consumers — Diagnosis/Planner/Justification/Lucy — are read-only):**
```
get_skill_graph(framework_id)            -> {nodes, edges}
get_prerequisites(skill_id)              -> [skill_node]           # topological, for the planner
get_skill_state(user_id, skill_id)       -> SkillState             # p_known, effective_mastery, certainty, counts, version
get_learner_skills(user_id, framework_id)-> [SkillState]           # grouped, for the progress surface
```
**Writes — exactly one internal contract (implemented in Spec 2):**
```
apply_attempt_evidence(user_id, skill_id, evidence, *, engine_version, rule_version)   # only writer of p_known
rebuild_state(user_id, skill_id, engine_version)                                       # replay (D49 recovery)
```
There is **no public write API for mastery** (INV-1). LLM-inferred signals enter through a *separate*
flagged-evidence channel (Spec 2) that cannot touch `p_known` (INV-6).

## 6. Versioning (D11)

- `engine_version` = the BKT/decay algorithm identity; `rule_version` = the threshold/config identity;
  `evidence_hash` = fingerprint of the contributing attempts (staleness/rebuild detection).
- On a version bump, states are **recomputed by replay** (INV-2), not migrated in place. Assertions from
  an obsolete version are identifiable and invalidatable (D49) — this is what makes a discovered
  corruption *quarantinable* instead of catastrophic.
- **Cheap now, impossible to backfill** — these columns must exist from the first migration, or no
  historical state is ever comparable across engine versions (kills the D19/Phase-C holdout analysis).

## 7. Dependencies

- **Content hierarchy** (`frameworks`, `content_items`, `exercises`) — the structural anchor. ⚠ freeze-sensitive (§9).
- **Spec 2 (Attempt Stream & Evidence)** — the sole writer; implements `apply_attempt_evidence` + the Evidence Vector.
- **Spec 3 (Assertion Policy)** — reads §3 raw signals to gate claims + classify state.
- **Specs 4/5** (Diagnosis/Planner) — read the graph + prerequisites + state.
- Reuses [ADR 0010](../../decisions/0010-exercise-identity-slot-key-vs-uuid.md): attempts survive
  regeneration (`exercise_attempts.exercise_id` SET NULL), the longitudinal signal this model rebuilds from.

## 8. ADR links (required before code)

- **ADR-A — Skill graph schema** (`skill_nodes`/`skill_edges`/`content_item_skills`/`exercises.skill_id`).
- **ADR-B — `learner_skill_state` + versioning** (D10/D11) — supersedes design-doc §3 Phase-1; must declare
  `server_default` on the model, not only in the migration (CLAUDE.md hybrid-schema trap).
- Both are **parked** until the freeze lifts.

## 9. Freeze sensitivity — **RESOLVED (2026-07-24)**

**The skill-graph scope is VERIFIED: `framework_id`.** Backend Content Hierarchy V2 is frozen (tag
`v2-content-architecture`, live in prod). `Framework` is the stable content-owning leaf — `ContentItem`
(lesson) belongs to `Framework`, exercises to lessons, and skills are taught/measured there; `Domain` is a
grouping layer that owns no content. So `framework_id` is the correct anchor. *Future-additive only (not a
blocker):* cross-framework skill-sharing, if a skill is ever taught across multiple paths.

Remaining Content Hierarchy V2 work (Phase 3 frontend, Phase 4 AI-gen, Phase 5 pool) does **not** alter
the `Framework` schema, so it does not affect this spec. Mentor OS's remaining gate is
curriculum-generation stability + beta, **not** the hierarchy schema.

## 10. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | `rebuild_state(replay)` byte-equals the stored state | INV-2 (reproducibility) |
| AC-2 | An AST/architecture test: no module outside the updater writes `p_known` (mirrors the LLM-runnable ban) | INV-1 |
| AC-3 | A cycle-creating `skill_edges` insert raises, graph stays a DAG | INV-7 |
| AC-4 | A regeneration pass leaves every `source='admin'` node unchanged (mirrors the slot_key contract test) | INV-8 |
| AC-5 | Same `p_known`, later `now` → smaller `effective_mastery`, **zero writes** | INV-4 (decay-on-read) |
| AC-6 | Every `learner_skill_state` row has non-null `engine_version` + `rule_version` | INV-3 |
| AC-7 | A recorded LLM-inferred signal leaves `p_known` unchanged | INV-6 |
| AC-8 | Deleting a skill node SET-NULLs `exercises.skill_id`; the attempt/state history survives | ADR 0010 alignment |
| AC-9 | Any UPDATE/DELETE on a persisted attempt is rejected (append-only); a correction creates a new row | INV-10 |

---

**Reconciliation summary (what this spec changed vs the design doc):** added `distinct_items` (D7),
`engine_version`/`rule_version`/`evidence_hash` (D10/D11); made INV-1/INV-6 explicit (only the replay
path, never the LLM, writes mastery — D4/D9); reframed `learner_skill_state` explicitly as a
version-stamped, rebuildable projection (D10/D11) rather than a plain cache. No contradiction of the
design doc — only refinements the Constitution now requires.
