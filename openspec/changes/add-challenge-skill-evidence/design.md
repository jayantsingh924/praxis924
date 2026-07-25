## Context

The Mentor OS learner model (ADR 0018 skill graph, ADR 0019 learner skill state) consumes
graded evidence through exactly one writer: `mastery_repository.apply_attempt_evidence`
(INV-A). Today that writer is called from exactly one place —
`progress_repository.record_attempt`, for quiz exercises, with `is_challenge=False`
hard-coded.

Three pieces of the challenge path were built in anticipation of this wire and are inert:

| Piece | Location | State today |
|---|---|---|
| `CHALLENGE_PARAMS` (`p_g=0.05`) | `mastery_service.py:40` | defined; referenced only by tests |
| `is_challenge` parameter | `mastery_repository.py:41,124` | accepted; never `True` in production |
| `has_non_mcq_evidence` | `assertion_service.py:53` | accepted; **never `True` in production** |

The third has a compounding effect. `assertion_service` INV-17 states MCQ-only evidence can
never reach the Mastery rung, and the rung calculation reads
`elif has_non_mcq_evidence and state == STRONG`. With no caller ever supplying `True`, every
learner is capped at Firm on every skill, and every assertion carries
`provisional=not has_non_mcq_evidence` → permanently `True`.

The structural blocker is attribution: `lesson_challenges` has no link to `skill_nodes`. Its
only classification is `topics`, a free-text JSON array of LLM-authored strings generated per
lesson (`llm_service.generate_challenge_list`), with no controlled vocabulary — `"Routing"`,
`"routing"`, and `"Path Routing"` are three distinct values. It cannot be used for
attribution or navigation.

**Constraint that shapes everything below:** `lesson_challenges` rows have **no business
identity**. Exercises solved this with `slot_key` (ADR 0010) precisely because regeneration
used to destroy learner history. Challenges have only a UUID, an `order_index`, and an
LLM-authored `title` — and `challenge_service.regenerate_challenges` does a hard
`delete_for_lesson` + `create_many`. Any per-challenge hand-authored mapping is destroyed on
the next regeneration.

## Goals / Non-Goals

**Goals:**
- Give a challenge a canonical-skill attribution that is **stable across regeneration** without
  first inventing a business identity for challenges.
- Make a passing Submit produce learner-model evidence through the single sanctioned writer.
- Make the Mastery rung reachable and assertions non-provisional once code evidence exists.
- Let Mentor OS recommend a challenge — not only a lesson — for a weak skill.
- Add the first direct test coverage this subsystem has ever had, for the new path.

**Non-Goals:**
- Weighted multi-skill attribution (`challenge_skills` with weights) — Phase B.
- Consuming the grader's correctness/complexity/style sub-scores as graded signal — they stay
  display-only.
- Replaying historical `challenge_attempts` into mastery state.
- Any UI, any new learner-facing route, any gamification, any deterministic test runner.
- Backfilling a full `mentor-os` OpenSpec capability spec.

## Decisions

### D1 — Store `skill_id` on the challenge; do not derive it at read time

A nullable `lesson_challenges.skill_id` FK → `skill_nodes.id` (`ondelete="SET NULL"`, indexed),
mirroring `exercises.skill_id` exactly. Queries MUST tolerate `NULL` (ADR 0019 INV-F / D22: an
untagged item writes no state).

*Alternative considered:* compute the skill from the lesson on every grade, storing nothing.
Rejected for two reasons: it costs a join on the grading hot path, and — more importantly — it
permanently forecloses per-challenge precision. Phase A populates the column uniformly by
derivation, but the column is where a future admin override or per-challenge mapping will live.
Deriving at read time would make that a schema change later instead of a data change.

### D2 — Derive the skill from the lesson's **modal exercise skill**, not from `content_item_skills`

On challenge creation, resolve the skill as the most common non-NULL `exercises.skill_id`
among that lesson's exercises (ties broken by lowest `order_index` for determinism). If the
lesson has no skill-tagged exercises, leave `skill_id` NULL.

The `ContentItemSkill` association is the wrong source, by its own definition:

> *"A lesson legitimately teaches several skills; the load-bearing **assessed** edge is
> `exercises.skill_id` (where the graded signal is)."* — `models/skill.py`

`content_item_skills` is a many-to-many with **no primary designation and no weight column** —
there is literally no way to ask it "which skill does this lesson primarily assess". It is a
"what to study" edge. A challenge is an *assessed* artifact, so it belongs on the assessed
edge, alongside exercises. This also means a challenge and the quiz questions of the same
lesson accumulate evidence against the **same** skill, which is exactly the intent — the
challenge is the non-MCQ confirmation of what the MCQs probed.

*Alternatives considered:*
- **Hand-authored per-challenge map** (the `seed_rest_api_skills.py` pattern, which is
  deterministic and human-owned — the house standard). Rejected for Phase A **only** because
  challenges have no business identity to key the map on; it would be erased by
  `regenerate_challenges`. This is the right answer *after* challenges get a `slot_key`
  equivalent.
- **LLM tags the skill at generation time.** Rejected. It contradicts the established position
  that skill tagging is deterministic and human-owned ("deterministic; no LLM" in the seed
  script), and canonical skills are a controlled vocabulary an LLM would fragment.
- **Add `is_primary` to `content_item_skills`.** Rejected as scope creep into the skill-graph
  schema for a problem the assessed edge already answers.

> **D2 IS A CONSEQUENCE OF THE MISSING CHALLENGE IDENTITY, NOT THE DESIRED END-STATE.**
>
> Derivation was chosen because `lesson_challenges` rows have no business identity to key a
> hand-authored map on (see Context and D3), *not* because deriving attribution is better than
> authoring it. The house standard for skill tagging is deterministic and human-owned
> (`seed_rest_api_skills.py`). Do not read D2 as canonical architecture, and do not build
> further attribution logic on the assumption that it is.
>
> **Its correctness has a precondition: roughly one assessed concept per lesson.** A lesson that
> genuinely spans several concepts — e.g. an Authentication lesson covering JWT, dependency
> injection, security headers, and middleware — will have its challenges collapsed onto whichever
> skill its exercises happen to assess most often, silently mis-attributing the rest. Today's
> curriculum satisfies the precondition; a future one may not. When it stops holding, the fix is
> Phase B (`challenge_skills` with weights), not a better heuristic here.

### D3 — Regeneration stability comes from derivation, not from persistence

Because the skill is *derived from the lesson* rather than authored *per challenge*,
`regenerate_challenges` (delete + re-insert) re-derives the same `skill_id` on the new rows.
The attribution self-heals instead of being destroyed. This is the whole reason D2 is
acceptable despite challenges having no business identity — it sidesteps the identity problem
rather than pretending it is solved.

**This does not close the identity gap.** Learner `challenge_attempts` still cascade-delete on
regeneration (`ondelete="CASCADE"` on `challenge_attempts.challenge_id`) — the exact class of
data loss ADR 0010 fixed for exercises. That remains a real, known defect and is out of scope
here; it is called out in Risks so this change is not mistaken for having fixed it.

### D4 — Emit evidence only on a passing **Submit**, best-effort and isolated

In `challenge_service.grade_attempt`, after the attempt is recorded and only when
`is_submit and result["passed"]`, call
`apply_attempt_evidence(..., is_challenge=True, correct=True)`.

- **Runs never count.** `POST /content/run-code` records nothing and is not graded; only a
  Submit is a graded observation. This matches `has_solved`, which already filters
  `passed AND is_submit`.
- **Failing submits are not emitted as negative evidence in Phase A.** An LLM judge's "needs
  work" verdict is noisier than its "accepted" verdict, and `CHALLENGE_PARAMS` (`p_g=0.05`) is
  calibrated for the confidence of a *pass*. Feeding failures in would apply a low-guess-floor
  model to the noisier signal. Deferred deliberately, flagged in Open Questions.
- **Best-effort, wrapped in try/except with `db.rollback()`**, exactly mirroring
  `progress_repository.record_attempt`'s mastery hook. The attempt is already committed and is
  the source of truth; `learner_skill_state` is a rebuildable projection. A mastery failure
  must never cost a learner their submission.

### D5 — Track non-MCQ evidence as a counter on `learner_skill_state`

Add `non_mcq_attempts` (integer, `server_default="0"`, not null) to `learner_skill_state`,
incremented by `apply_attempt_evidence` when `is_challenge=True`. `has_non_mcq_evidence` is
then `state.non_mcq_attempts > 0` — an O(1) read from a row the caller already has.

*Alternative considered:* derive it on read with an `EXISTS` over
`challenge_attempts JOIN lesson_challenges ON skill_id`. Rejected: `get_presence` classifies
every tracked skill on a request-path endpoint, so this is N extra queries (or one more join)
per presence fetch, to recover a fact the projection can simply carry. `learner_skill_state`
already denormalizes exactly this kind of counter (`attempts`, `first_try_correct`,
`distinct_items`), so this is consistent with its design rather than a new pattern.

Per CLAUDE.md the column declares `server_default="0"` **on the model**, not only in the
migration — otherwise `create_all` and Alembic build different schemas from the same model.

### D6 — Mentor recommendation prefers a generated challenge, and never leaks a draft

`mentor_delivery._attach_lessons` currently resolves one **published** lesson per focus skill.
Extend the focus item with an optional challenge reference resolved the same way:
`lesson_challenges` joined to its `ContentItem`, filtered to
`status == published` **and** `is_generated == True`, ordered deterministically.

- The `published` filter is non-negotiable — it mirrors the draft-leak fix already applied to
  `_attach_lessons`.
- The `is_generated` filter is a deliberate quality gate: an ungenerated challenge triggers
  first-open generation, which correctly raises a retryable 503 when the provider is down.
  Recommending "practice this today" and handing the learner a 503 is a worse experience than
  recommending nothing, so unsolved-but-ungenerated challenges are simply not surfaced.
- A skill with no eligible challenge leaves the reference empty and the card degrades to the
  lesson link it shows today (D22 spirit: degrade, never dead-link).

## Risks / Trade-offs

- **A stochastic grader can produce a false pass, and `p_g=0.05` treats a pass as near-certain
  evidence.** → Only `is_submit AND passed` counts; BKT is incremental, not a jump to
  certainty; and the Assertion Policy independently gates the rung behind
  `MIN_ATTEMPTS_ANY` / `MIN_DISTINCT_ANY` plus certainty and retrievability thresholds. One
  lucky pass cannot mint Mastery on its own. Accepted, and the reason failing submits are not
  also fed in (D4).
- **Attribution is lesson-granular, so every challenge in a lesson maps to one skill.** → A
  lesson whose challenges genuinely span skills will over-attribute to the modal one. Accepted
  for Phase A; the `skill_id` column is per-challenge precisely so Phase B can refine it
  without a migration.
- **Regeneration still cascade-deletes learner attempts** (pre-existing, ADR 0010-class
  defect). → Explicitly NOT fixed here. Deriving the skill means regeneration no longer loses
  *attribution*, which could be misread as having made regeneration safe. It has not. Tracked
  separately.
- **Historical challenge passes earn no credit.** → Learners who already solved challenges see
  no retroactive movement. Accepted to keep the slice bounded; a one-off replay script is an
  Open Question, and `learner_skill_state` being a rebuildable projection means it stays
  possible later.
- **Two ALTERs on live tables.** → `lesson_challenges` and `learner_skill_state` both need
  Alembic migrations; neither is a new table, so the create_all race described in CLAUDE.md
  does not apply, but CD's pre-flight stamp check does. See Migration Plan.
- **Untagged content makes the whole feature a silent no-op.** → Only lessons with
  skill-tagged exercises produce challenge evidence, and today that is one framework's five
  lessons (`seed_rest_api_skills.py`). This change is correct but its *visible* effect is
  bounded by tagging coverage. Stated so the small blast radius is not mistaken for a bug.

## Migration Plan

1. Alembic revision adding `lesson_challenges.skill_id` (nullable, FK, `SET NULL`, indexed)
   and `learner_skill_state.non_mcq_attempts` (int, not null, `server_default="0"`). Both
   declared on the models with matching `server_default` so `create_all` and Alembic agree.
2. Deploy code. Both columns are inert until populated — no behavior change on deploy.
3. Backfill existing `lesson_challenges.skill_id` by running the D2 derivation over published
   lessons (extend `seed_rest_api_skills.py`, keeping it idempotent as that script already is).
4. Verify: a passing Submit on a tagged lesson moves `learner_skill_state` and increments
   `non_mcq_attempts`; a submit on an untagged lesson writes nothing.

**Rollback:** the feature is data-driven. Setting `skill_id` back to NULL disables evidence
emission with no code change. The columns themselves are additive and nullable/defaulted, so a
code rollback leaves a readable schema.

## Open Questions

1. **Should failing submits become negative evidence?** Deferred (D4). Needs a calibration
   decision on the LLM judge's false-negative rate before it can be answered honestly.
2. **Should historical `challenge_attempts` be replayed into mastery state?** Possible because
   the projection is rebuildable; deliberately not done here. Owner call.
3. **Does an admin need a route to override a challenge's `skill_id`?** No route exists for
   exercise skill tagging either (it is script-driven today), so Phase A stays consistent with
   that. Revisit when the skill graph grows past one framework.
4. **When challenges get a `slot_key` equivalent, does attribution move from derived (D2) to
   hand-authored (the house standard)?** Likely yes — noting it so D2 is understood as a
   consequence of the missing identity, not a preference.
5. **Should evidence carry a per-source weight?** Today every observation is applied with equal
   force and the only differentiation is the guess floor (`MCQ_PARAMS` vs `CHALLENGE_PARAMS`).
   Not all non-MCQ evidence is equally strong: a lesson challenge, a timed interview simulation,
   and a reviewed capstone are three very different confidence signals, and a future model may
   want to weight them accordingly. **Not implemented in this phase** — noted so that changes to
   the `apply_attempt_evidence` signature stay additive and do not foreclose a `weight`
   parameter later. Introducing weighting is an engine change governed by ADR 0019's versioning
   rules (`engine_version` / `rule_version`), not a tuning knob.
