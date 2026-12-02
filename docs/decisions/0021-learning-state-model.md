# 0021. The Learning State Model (LSM)

**Status:** FROZEN — owner-approved 2026-07-25 alongside [learner-projection.md](../architecture/learner-projection.md)
and the [Learner State Inventory](../architecture/learner-state-inventory.md); implementation underway
under the Execution Mode Directive.
**Date:** 2026-07-25
**Note:** originally drafted as ADR 0018; renumbered to 0021 on 2026-07-25 after a numbering collision
with [0018-mentor-os-skill-graph-schema.md](0018-mentor-os-skill-graph-schema.md) was discovered during
Learner Architecture verification (two unrelated ADRs had independently claimed "0018"). No content
changed — this is a filename/identifier fix only.
**Relationship:** Learner Projection defines *how the curriculum is shaped for learners* (navigation).
The LSM defines *where the learner is and how far they've come* (state). Every learner surface consumes
both; neither may be re-derived feature-locally.

## Context (audit-verified, 2026-07-25)

Every learner-state subsystem currently computes its own progression on raw keys, independently:
progress % is **platform-global** (React shipping would sink every Python learner's ring), XP is
**client-derived in a page component**, resume lives **only in localStorage** (three competing
"continue" mechanisms), roadmap unlock flattens a whole technology, achievements/review-queue/activity
key raw lesson IDs with no ancestry. Each new feature has re-invented progression logic — that is the
bug factory this ADR closes.

## Decision

**One server-owned Learning State Model. No learner feature may compute its own progression or
navigation. Clients only render projections of this state.**

### 1. The state (per learner)

| Component | Kind | Definition |
|---|---|---|
| **Track** | chosen (stored) | `{technology, domain_path, framework}` — the learner's declared direction (onboarding/customize). Legacy technology-only values remain readable. |
| **Position** | derived, canonical shape | the learner's location on the FULL hierarchy: `{technology, domain, framework, path, lesson}`. "Current Track" shown anywhere = Track + Position concatenated (e.g. Python ▸ Web Development ▸ FastAPI ▸ Relationships & Ownership ▸ Lesson 4). |
| **Resume** | derived, **canonical object** | a first-class frozen shape every surface consumes: `{last_opened, last_completed, current_lesson, last_activity, resume_reason}` (`resume_reason` ∈ continue_lesson · next_in_path · next_path · review_due · track_start · all_caught_up). Computed server-side from stored activity; the SHAPE is contract, not an ad-hoc derivation per surface. |
| **Progress** | derived, **always scoped** | progress NEVER exists as a single number. Every value carries its scope: lesson → path → framework → domain → technology → platform. The platform aggregate is just one more scope, never the primary ring (primary = the learner's track scope). |
| **XP / level** | derived, **server-only** | one server formula (versioned constant), returned in state; a client computing XP is a defect. |
| **Streak / active days** | derived | as today (date-based) — already state-shaped. |
| **Daily goal** | derived | today's target vs activity (heartbeat-fed). |
| **Unlocks** | derived, **part of the state** | `completed_path → unlock next path`; sequential within the track's path order. The UI NEVER calculates a lock — it renders `unlocked: bool` from state. Roadmap week-unlock is a projection of this same rule. |
| **Review queue** | stored schedule, projected through LSM | `ReviewSchedule` as today, surfaced with ancestry breadcrumbs — same service, so future spaced-repetition upgrades slot in without a parallel system. |
| **Recommendations** | derived (v1: trivial), **service-only** | the ONLY pipeline is `Learning State → Recommendation service → cards`. A dashboard (or any surface) computing its own recommendation is a defect. v1 = "continue Position; then review queue." Mentor OS later *feeds* this slot; it never bypasses it. |

### 2. The service and API

- **`services/learner_state.py`** — the ONLY place learner state is computed. It resolves a lesson's
  ancestry (lesson → path → framework → domain → technology) **once**, via one resolver shared with the
  Learner Projection. Everything above is a pure function of (track, LessonProgress, attempts, activity,
  schedules) — consistent with the house rule *derive, don't cache derivable state*.
- **`GET /learner/state`** — one composite response (track, position, progress rollups, xp, streak,
  daily goal, counts). Surface-specific endpoints (`/progress/resume`, summary, roadmap) are thin
  projections over the same service. Contracts additive-only + schema-freeze tests (CCSS discipline).

### 3. Consumption rules (binding)

Dashboard, Continue Learning, Progress, XP, Roadmap, Search (result state), Recommendations, Unlocks,
Notifications, Daily goals — **all consume the LSM**. A PR that computes progression, resume, XP or
unlock logic inside a page/component or a feature-local endpoint is wrong by construction (code review
+ a grep-able rule: the formula constants live only in `learner_state.py`).

## Consequences

- Cross-device resume for free (server-derived Position); localStorage demoted to offline hint.
- Shipping a new technology never distorts existing learners' stats (track-scoped primary progress).
- Mobile/desktop clients inherit identical behavior — they render, never recompute.
- Achievements stay global-threshold in v1; per-track achievements become trivial later (state already
  has rollups).
- Migration: existing stored data (LessonProgress, attempts, schedules, sessions) is already sufficient
  — the LSM is almost entirely a **read-model**; the only schema touch is the structured Track on the
  profile (small migration, legacy value tolerated).

## Out of scope (v1)

Mentor OS intelligence (BKT/skill mastery feeds recommendations *through* the model later) · per-track
achievements · offline sync · notification redesign.

## Versioning (same discipline as CCSS)

The LSM is a **foundational subsystem**: on completion it is **LSM v1 — Frozen**. Changes to v1 are bug
fixes + additive-only contracts (schema-freeze tests). A breaking change or fundamentally new capability
ships as **LSM v2 via its own ADR** — never incremental patches to a frozen design.

## Required final design artifact before ANY implementation

**The Learner State Inventory** ([learner-state-inventory.md](../architecture/learner-state-inventory.md)):
every current source of learner state in the system (DB tables, localStorage, API responses, client-side
calculations, cached values, progress/XP/resume/unlock/recommendation/notification logic) classified as
**Canonical / Derived / To Be Removed**, each with an owner and a migration destination. Implementation
does not begin until every source has a destination — this is what prevents parallel state systems from
surviving the migration.

## Implementation order (owner-set)

```
1. Freeze ADR 0021 (+ inventory sign-off)
2. Learner State Service          (services/learner_state.py — the only computer of state)
3. Resume API                     (canonical Resume object)
4. Projection APIs                (learner-projection.md §1)
5. Dashboard   6. Continue Learning   7. Roadmap   8. Browse   9. Search   10. Notifications
11. React P3 release (then P4 → React complete → Next.js)
```
As each surface flips, its old feature-local computation is **deleted in the same PR** (inventory's
"To Be Removed" column is the checklist).

## Amendment 2 (2026-08-07) — the checkpoint act, and who owns membership

Owner ruling **R9**: the in-lesson checkpoint ("Quick Check") is **mandatory to attempt**
before the quiz, **never** to pass; the **quiz remains the evidence gate** for completion.

**This reopened the closed act vocabulary deliberately** (ACTS 10 → 11, REASON_CODES 12 → 13),
on the owner's reasoning that the checkpoint is a canonical journey step rather than a UI
concern: *"Agar Journey Authority ko hi nahi pata ki learner ko next kya karna hai, to phir
Authority incomplete hai."* The act is `take_checkpoint`, reason `CHECKPOINT_UNATTEMPTED`, and
it sits between `finish_reading` and `take_quiz`.

**Membership is NOT part of this contract — ownership is.** The wording matters, so it is
stated the way the owner asked for it:

> **Checkpoint membership is defined by Lesson State Service and consumed by Journey
> Authority and all presentation layers.**

Today that function returns the first two MCQs by `order_index`. That rule is an
implementation detail and may change freely — to three questions, to an adaptive set, to
formats that are not MCQs at all — without touching this ADR. What may **not** change is that
one service decides and everything else consumes: before this amendment the lesson viewer and
the practice list each derived the set independently, which is the A1 defect class.

The facts are named generically (`checkpoint_ids`, `checkpoint_total`, `checkpoint_attempted`)
for the same reason.

**The ladder is unchanged.** No rung was added; `quiz_done` still requires every gradeable
exercise to have ≥1 attempt, mastery still needs skill evidence, and the challenge still never
gates (OQ-3 / R2). A lesson with no checkpoint reports `checkpoint_attempted: true`, so the new
step can never stall a learner.

