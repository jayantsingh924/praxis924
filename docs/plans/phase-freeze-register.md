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
| **Attempt Persistence + Quiz Memory** (Step 2A+2B) | 🧊 **FROZEN** | **2026-07-31** (owner-approved) | correctness bug (wrong answer restored, stale not detected, orphan crash) | overlay / visual work — that is 2C |
| **Checkpoint Overlay** (Step 2C) | 🧊 **FROZEN** | **2026-07-31** (owner, 9.4/10) | a correctness issue | **wording, visuals, animation, interaction polish** |
| **Finish & Review** (Step 2D) | 🧊 **FROZEN** | **2026-08-01** (owner, closed) | a correctness issue **or** a real emotional gap found in live review | wording, visuals, animation, "while we're here" additions |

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
- **Attempt Persistence + Quiz Memory (2A+2B)** — `GET /progress/lessons/{id}/attempts`
  (latest attempt per exercise, attempt count, orphan-tolerant, revision-aware `stale`)
  + `ExerciseItem` hydration ("You got this 2 days ago", "Answer again", stored option
  order on restore). Owner-approved 2026-07-31. **Load-bearing details that must not be
  "simplified" later:** "Answer again" is what keeps a NEW attempt reachable — remove it
  and the state machine's `practiced` rung becomes unreachable on any revisit; and a
  `stale` attempt must never be restored (the question changed under it).
- **Checkpoint Overlay (2C)** — inline trigger → focus layer over the lesson → answer →
  back to the same paragraph. Design + the six owner rulings:
  [`checkpoint-overlay-design.md`](checkpoint-overlay-design.md) §1a. Recording:
  [`../demos/phase-2c-2026-07-31/`](../demos/phase-2c-2026-07-31/).
  **Known and deliberately NOT fixed at freeze (owner-ruled non-blockers):** the layer
  fades in but has no fade-out (it unmounts on close), and "Keep reading" could read
  warmer ("I'll come back to this"). Both are polish; they wait for a future pass that
  has its own reason to touch this file — reopening 2C for them is forbidden.
- **Finish & Review (2D)** — result → review walk (the walk IS the review act) → a breath
  that asks for nothing → exactly one next step. Design + rulings:
  [`finish-and-review-design.md`](finish-and-review-design.md) (§1a, §1b). Canonical
  recording: [`../demos/phase-2d-2026-08-01/`](../demos/phase-2d-2026-08-01/) — the
  reference for future regressions. It closed the emotional audit's headline gap; the
  three beats it must keep delivering are *I finished something → I learned something →
  I know what to do next*.
  **Parked, deliberately not built (owner):** the **10/10 path** — a learner who gets
  everything right sees the result and the breath but no teaching beat, because nothing
  slipped. Observe it in live review first; if it genuinely reads thin, solve it in the
  smallest possible way **without reopening 2D**.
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
