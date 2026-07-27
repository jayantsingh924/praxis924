# Decision note — OQ#2: the mixed-evidence rebuild gap

**Status: AWAITING OWNER DECISION.** Prepared 2026-07-27 (autonomous prep pass). This is the
gate in front of Skill Tagging Expansion: `backfill_mastery_state.py` is the documented
rollout tool after a curriculum is tagged, and running it today would corrupt any learner
state that contains challenge evidence. Nothing here is implemented — this note exists so
the decision takes five minutes, not a session.

## The defect, precisely

`mastery_repository._observations_for` (the replay source) reads **only `ExerciseAttempt`
rows** — challenge replay was explicitly deferred pre-wire. Since 2026-07-27,
`apply_attempt_evidence(is_challenge=True)` writes real challenge evidence incrementally.
So the two paths that INV-B swears are equivalent ("incremental write MUST equal in-order
replay") now consume **different attempt streams**:

| | Incremental (live) | Replay (`rebuild_and_persist`) |
|---|---|---|
| MCQ attempts | ✅ | ✅ |
| Passing challenge Submits | ✅ (CHALLENGE_PARAMS) | ❌ absent |
| `non_mcq_attempts` | ✅ incremented | ❌ never written (stays stale) |

Running the backfill on a learner with a challenge pass therefore: overwrites
`p_known/attempts/first_try_correct/distinct_items` from an MCQ-only recomputation
(discarding the challenge's BKT contribution) while leaving `non_mcq_attempts` untouched —
a row that then *claims* non-MCQ evidence its own numbers no longer contain.

## The window that makes this decision cheap RIGHT NOW

**Production has `challenge_attempts = 0` today** (window snapshot, 2026-07-27) and zero
attributed challenges (0/12). The "historical replay = retroactive credit" concern in OQ#2
is currently a **null set on prod**: extending the replay source *now* changes no one's
state retroactively, because there is nothing to replay yet. Every week of delay grows the
set of learners for whom this becomes a real policy question. Deciding before the data
exists is strictly easier than after.

## Option A — extend the replay source (recommended)

`_observations_for` additionally reads the learner's **passing Submit** `ChallengeAttempt`
rows, joined through `lesson_challenges.skill_id`, merged with MCQ observations in
`created_at` order, marked `is_challenge=True`. `_Projection`/`_fold` gain a `non_mcq`
counter; `rebuild_and_persist` writes `non_mcq_attempts` from it.

**Design details that must hold (from reading the live code):**
1. **Replay must mirror D4 exactly**: only `is_submit AND passed` rows become observations
   (failing submits and Runs are never evidence) — but `is_first_attempt_on_item` on the
   incremental path is computed against **all prior Submits** (pass or fail:
   `challenge_service._emit_mastery_evidence`, `prior_submits <= 1`). Replay must therefore
   scan all Submits per challenge to order them, while emitting observations only for
   passes. Getting this wrong silently breaks INV-B again, just more subtly.
2. **Known replay shadows carry over unchanged** (already documented for exercises):
   attempts whose challenge was cascade-deleted by regeneration, or whose challenge was
   re-attributed to NULL, cannot be re-mapped on replay — the incremental path captured
   them live. Same class, same acceptance, same docstring treatment.
3. **No `ENGINE_VERSION`/`rule_version` bump**: the math is unchanged; this aligns the
   replay source with what the single writer already does. It is an INV-B repair, not an
   algorithm change (ADR 0019 §6 versioning does not trigger).
4. **Policy consequence, stated honestly**: this decides OQ#2 as **"yes — challenge history
   replays"**. Any future rebuild grants credit for past challenge passes. Today that is a
   no-op (null set); after tagging expansion it is exactly the behaviour a learner would
   expect ("I solved that challenge, why did my mastery vanish on a rebuild?").

**Tests (new, in `test_mastery_backfill.py` / `test_mastery_repository.py`):**
mixed MCQ+challenge stream → incremental row == rebuilt row field-for-field including
`non_mcq_attempts` (the INV-B parity test that does not exist today); failing-submit and
Run rows excluded from replay; first-submit semantics parity; cascade-orphaned challenge
attempt absent from rebuild without error.

**Effort:** ~half a day including tests. Touches only `mastery_repository.py` (+tests).

## Option B — guard-and-skip (defers OQ#2)

`rebuild_and_persist` (or the backfill script's loop) skips any (learner, skill) whose
existing row has `non_mcq_attempts > 0`, logging a warning and counting skips in the
report. No replay-source change.

- ✅ Closes the destructive path with ~15 lines.
- ❌ INV-B stays violated; the module's own contract keeps lying.
- ❌ The **recovery path is closed** for exactly the learners with the richest evidence —
  a mixed-evidence row that genuinely needs rebuilding (D49 recovery, engine bump replay)
  has no tool until Option A is built anyway.
- ❌ OQ#2 returns later with real data attached, when it is harder.

## Recommendation

**Option A, implemented BEFORE the React tagging backfill runs** (it is the next
`backfill_mastery_state.py` trigger). Option B is acceptable only as a stopgap if the owner
wants more time on the replay-policy question — but the null-set window means there is
nothing to gain by waiting, and INV-B stays broken meanwhile.

Suggested vehicle: a small OpenSpec change (`fix-mixed-evidence-rebuild`) — one capability
delta on the learner-model evidence spec, ~6 tasks, shippable independently of tagging.

**Decision needed from the owner (one line):** Option A / Option B / Option A-later-B-now.
