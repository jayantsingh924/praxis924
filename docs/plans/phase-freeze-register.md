# Phase Freeze Register

**Purpose (owner, 2026-07-31):** one line per completed phase, so months later nobody
has to reconstruct whether a phase is settled and what may legitimately reopen it.
A FROZEN phase is not reopened for polish, wording, animation, or UX taste — only for a
correctness or architecture bug. New ideas about a frozen phase become **next-phase
work**, not amendments.

| Phase | Status | Frozen | Reopen ONLY if | Never reopen for |
|---|---|---|---|---|
| **Mentor OS v1** (skill graph, mastery, learner state) | 🧊 FROZEN | 2026-07-25 | a demonstrated architectural limitation | new features, tuning |
| **Observation + Recommendation Engine** (ADR 0024) | 🧊 FROZEN | 2026-07-30 | correctness of a rule / evidence chain | new observation kinds (→ contract extension) |
| **Lucy voice + stance laws** (Voice Guide §7) | 🧊 FROZEN | 2026-07-30 | a law contradicts the constitution | copy preferences, tone tweaks |
| **Mentor Notes card** (Slice 2 + synthesis) | 🧊 FROZEN | 2026-07-30 (9.3/10) | it states something untrue | polish, rewording |
| **Completion State Machine** (Step 1) | 🧊 **FROZEN** | **2026-07-31** | **correctness or architecture bug** | **UX polish, wording, animation, features** |

## Notes per phase

- **Completion State Machine** — canonical ladder `unread → reading → quiz_done →
  reviewed → practiced → mastered`, derived never stored, consumed by all six surfaces.
  Contract: [`completion-state-machine-contract.md`](completion-state-machine-contract.md)
  (RATIFIED + Amendments 1–2). Walkthrough:
  [`product-walkthrough-2026-07-31-step1.md`](product-walkthrough-2026-07-31-step1.md)
  (scenarios A–E; 2 defects found and fixed before freeze). Known items deliberately
  left OUT of this phase and owned by later steps: the finish moment after a quiz
  (Step 3), the `interrupted` presentation (Step 3), dashboard IA (Step 5), and the
  browse/path page still reading the legacy aggregate for its checkmark.
- **`sync_legacy_completed` is a migration bridge, not debt** — it materializes the
  legacy `completed` column FROM the canonical derivation for aggregate consumers
  (summary, resume, achievements, emails). Learner-facing surfaces must never read it.
  It is removed when each aggregate is individually migrated — that removal is
  ordinary future work, not a Step-1 reopen.

## Process this register belongs to (owner, standing)

```
Code → Self review → Student walkthrough → Fix → FREEZE → Next phase
```

The walkthrough is a **product** review (happy path, interrupted, partial, refresh,
cross-session, vocabulary consistency), not an engineering one. Anything confusing,
inconsistent, emotionally flat, or continuity-breaking is fixed in the CURRENT phase
before the freeze.
