## Why

The Mentor OS learner model was designed to consume coding-challenge evidence, and that
evidence has never been wired to it. Every part of the mechanism already exists and sits
one connection apart:

- `mastery_service.CHALLENGE_PARAMS` (`p_g=0.05`, "a pass is not a guess") is defined and
  referenced **only by tests** — no production code path passes `is_challenge=True`.
- `assertion_service.classify` takes `has_non_mcq_evidence`, and **no production caller
  ever passes `True`** (verified). Its default is `False`.
- Consequently INV-17 ("MCQ-only evidence can never reach Mastery — that rung requires a
  non-MCQ / challenge signal") caps **every learner on every skill at the Firm rung,
  permanently**, and every assertion is emitted `provisional=True` forever.

Meanwhile the product *does* produce the missing signal: learners submit code, an AI grades
it against the full problem, and a pass is recorded in `challenge_attempts`. That signal
stops at the database. The strongest evidence a learner can generate — writing working
code — contributes nothing to their skill state, their diagnosis, their plan, or what Lucy
says to them.

The blocker is that a challenge has no skill dimension. `lesson_challenges` carries only a
free-text `topics` JSON array of LLM-authored labels; there is no link to the canonical
`skill_nodes` vocabulary that lessons (`content_item_skills`) and exercises
(`exercises.skill_id`) already use. Without that link there is nothing to attribute the
evidence to.

This change closes the wire. It is deliberately the smallest slice that makes the Mastery
rung reachable and makes challenge outcomes visible to the Mentor OS — and nothing more.

## What Changes

- `lesson_challenges` gains a **nullable** `skill_id` FK to `skill_nodes`, mirroring
  `exercises.skill_id`. All queries MUST tolerate `skill_id IS NULL` (an untagged challenge
  simply produces no evidence, per ADR 0019 INV-F / D22).
- A challenge's skill is **derived from its lesson's already-mapped primary skill**, not
  hand-authored per challenge. `lesson_challenges` rows have no business identity (no
  `slot_key` equivalent — see design.md), and `regenerate_challenges` deletes and re-inserts
  the whole list, so a per-challenge mapping would be destroyed on every regeneration.
  Deriving from the lesson makes the mapping regeneration-stable by construction.
- `challenge_service.grade_attempt` routes a **passing Submit** through
  `mastery_repository.apply_attempt_evidence(..., is_challenge=True)`, using the existing
  `CHALLENGE_PARAMS`. Best-effort and isolated: the attempt is already committed and
  `learner_skill_state` is a rebuildable projection, so a failure here must never cost the
  learner their submission.
- `has_non_mcq_evidence` becomes driven by real challenge evidence, making the **Mastery
  rung reachable** and assertions non-provisional once a learner has demonstrated a skill
  in code.
- Mentor OS may attach a **challenge** (not only a published lesson) to a weak skill in
  `today_focus`, so "Recommended today" can point at practice, not just reading.
- Single `skill_id`, deliberately **not** a `challenge_skills` many-to-many with weights.
  A multi-skill challenge is real and expected, but weighted attribution is Phase B and is
  not needed to unblock anything here (YAGNI).

### Explicitly NOT in this change

No new Practice UI surface. No Topic Practice pages. No leaderboard, contests, XP, streaks,
or heatmaps. No deterministic test-runner, hidden test cases, or assertion harness. No
acceptance-rate / success-rate statistics (they are not defensible against a stochastic LLM
judge). No interview simulation. No richer per-signal evidence — the grader's
correctness/complexity/style sub-scores stay display-only in this phase. No challenge
variant generation.

## Capabilities

### New Capabilities
- `challenge-mastery-evidence`: how a coding-challenge outcome becomes learner-model
  evidence — skill attribution, the evidence-application rules for a challenge signal,
  non-MCQ evidence unlocking the Mastery rung, and recommending a challenge for a weak
  skill.

### Modified Capabilities
- `challenges`: a persisted challenge gains canonical-skill linkage, and a passing Submit
  additionally emits mastery evidence. The existing cost model (persist-once, O(lessons))
  and the "no placeholder persistence on provider failure" requirement are unchanged and
  must not be contradicted.

> **Note:** the Mentor OS / learner model has **no OpenSpec capability spec today** — it is
> documented only by ADR 0018 (skill graph) and ADR 0019 (learner skill state). This change
> deliberately does **not** backfill that spec; `challenge-mastery-evidence` covers only the
> challenge→learner-model edge. Backfilling a full `mentor-os` capability spec is tracked
> separately.

## Impact

**Schema (Alembic migration required — this is an ALTER, not a new table):**
- `lesson_challenges.skill_id` — nullable UUID FK → `skill_nodes.id`, `ondelete="SET NULL"`,
  indexed.

**Backend:**
- `app/models/challenge.py` — new column.
- `app/services/challenge_service.py` — `grade_attempt` emits evidence; skill resolution on
  challenge creation/regeneration.
- `app/repositories/challenge_repository.py` — persist `skill_id` in `create_many`.
- `app/repositories/mastery_repository.py` — `has_non_mcq_evidence` derivation.
- `app/services/assertion_service.py` — caller now supplies real non-MCQ evidence (the
  function signature already supports it; no change to its logic).
- `app/services/mentor_delivery.py` — `today_focus` may attach a challenge.
- `app/scripts/seed_rest_api_skills.py` — extend to backfill existing challenges.

**API:** no new routes, no request/response shape changes to existing learner endpoints in
this phase.

**Frontend:** none. This slice ships no UI.

**Data:** existing `lesson_challenges` rows backfill to a skill where their lesson is
mapped; untagged rows stay `NULL` and are inert. Historical `challenge_attempts` are **not**
replayed into mastery state in this change — evidence begins at the wire-up (stated
explicitly so the absence is deliberate, not an oversight).

**Risk:** the challenge subsystem currently has **zero direct test coverage** (no
`test_challenge*.py`, no `code_runner` tests). This change adds tests for the evidence path
as part of its own scope rather than inheriting that gap.
