## Why

The owner's ⭐ next slice: *"Aaj tumhare liye ye 3 topics sabse important hain"* — the
moment Topic Practice becomes personal. Every ingredient already ships: the planner builds
a deterministic daily plan, delivery attaches an eligible lesson AND challenge per focus
skill, and the Recommendation Policy has already ruled how selection (D-5), repetition
(D-6), and completion feedback (D-9) must behave. What does NOT exist is the learner-facing
**actionable** form: today's plan as a set of concrete practice actions with visible
completion — the daily mentor experience, not a card of labels.

This slice is pure composition. **No new recommendation rules, no planner changes, no
schema changes** (per the standing directive and R6 Conservatism).

## What Changes

- **One read-only endpoint** `GET /practice/today`: the learner's existing daily plan
  (planner output, cached per day — INV-36 untouched) transformed into actionable items:
  - each item carries the **ratified D-5 action**: `challenge` when the diagnosis is
    `looks_memorized`, or `low_mastery_low_volume` at rung ≥ soft (and an eligible
    challenge exists); `lesson` for `never_attempted` / `weak_prerequisite`; `review`
    (lesson; challenge only if previously passed — D-2/D-6 spirit) for `decaying`.
    Eligibility = the shipped D6 gates; no eligible challenge ⇒ degrade to lesson (never a
    dead action).
  - each item carries `done` — **derived at read, D-9**: a challenge action is done on a
    passing Submit of that challenge today; a lesson action on lesson completion or any
    graded attempt on that lesson today. Nothing stored, no plan mutation, no intra-day
    refill.
  - TP-8 snapshot (`policy_version`, `generated_at`) and the item's existing
    `reason` + `recommendation_id` (D35 join key) pass through.
- **Frontend "Today's Practice"**: an actionable section at the top of `/practice` and an
  upgraded dashboard card — N items with action buttons (Start lesson / Solve challenge),
  tick states, est-minutes, and per-item "why" (reason passthrough). Copy via the existing
  `practice-framing` module; warming-up state stays Lucy's honest empty state.

### Explicitly NOT in this change

Planner/selection changes of any kind; D-8 staleness handling (planner-side, own change);
readiness %; proactive push (stays OFF, INV-51); any write endpoint; any schema change;
XP/streak mechanics on completion (a tick is feedback, not a reward system).

## Capabilities

### New Capabilities
- `guided-practice`: the daily plan as actionable, completion-aware practice guidance.

## Impact

- Backend: `practice_service.today()` + route in `api/v1/practice.py`; one bulk read
  helper for today's challenge/lesson activity in existing repositories. Read-only.
- Frontend: `/practice` Today section, dashboard card upgrade, `practice-service.ts` +
  framing additions.
- Tests: D-5 action-mapping table, D-9 derivation (done/undone across the day boundary),
  degrade-to-lesson, read-only proof, schema freeze; e2e walkthrough extension.
- Risk: low — composition over shipped primitives; the D-5 mapping is the only new logic
  and it implements an already-ratified ruling verbatim.
