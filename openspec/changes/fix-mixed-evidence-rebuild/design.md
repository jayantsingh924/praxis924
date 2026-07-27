## Context

One writer, two read paths. The incremental path (live) already applies challenge evidence;
the replay path (recovery/backfill) does not. This change makes replay a faithful mirror.
The subtleties below are the whole design — get any one wrong and INV-B breaks *quietly*
instead of loudly.

## Decisions

### D1 — Replay emits observations ONLY for passing Submits, but judges "first" against ALL Submits

The incremental hook (`challenge_service._emit_mastery_evidence`) fires only on
`is_submit AND passed`, with `is_first_attempt_on_item = (prior submits ≤ 1)` where the
count includes **failing** submits (and the just-recorded attempt itself). Replay must
reproduce both halves: scan every Submit per challenge to establish ordering, emit an
observation only for the passing ones, and mark a pass `is_first_on_item` iff it is the
learner's **earliest Submit of any result** on that challenge. Consequence (verified
against the live code, preserved deliberately): a learner whose first submit failed and
second passed gets `is_first=False` on the pass — so that challenge never increments
`distinct_items`/`first_try_correct` on either path. Parity means reproducing the
incremental path's exact semantics, not "improving" them here.

### D2 — Deterministic merge order

MCQ and challenge observations merge sorted by `(created_at, source)` with MCQ before
challenge on exact timestamp ties. Real ties are effectively impossible (different requests),
but replay must be a pure function of the stream — an unstable sort would make two rebuilds
of the same history disagree with each other.

### D3 — `non_mcq_attempts` joins the projection

`_Projection` gains a `non_mcq` counter; `_fold` increments it per challenge observation;
`rebuild_and_persist` writes it. Without this, a rebuild would zero the Mastery-rung signal
(`has_non_mcq_evidence` reads `non_mcq_attempts > 0`) while claiming to be a faithful
reconstruction.

### D4 — Replay shadows stay accepted, now symmetrical

Exercises: attempts with `exercise_id` NULL (regeneration orphan) are absent from replay.
Challenges: attempts whose challenge row was cascade-deleted, or whose `skill_id` was
re-derived to NULL/another skill, are absent or re-homed on replay. Both are the same
documented limitation — the incremental path captured them when the link was live; replay
reflects the links as they exist now. No mitigation here (the ADR 0010-class challenge
identity gap remains tracked separately).

### D5 — No version bump

`ENGINE_VERSION` and `MASTERY_RULE_VERSION` are identities of the *math* and *parameters*.
Neither changes. A bump would trigger recompute-by-replay platform-wide for a repair whose
entire point is that replay now equals what was already written.

## Risks / Trade-offs

- **Retroactive credit is now policy** (owner-decided): any learner with historical
  challenge passes gains their BKT contribution on the next rebuild. Today that set is
  empty in production; the parity tests pin the behavior before it isn't.
- The challenge-side replay query joins `challenge_attempts → lesson_challenges` per
  (learner, skill) — same shape and cost class as the existing exercise-side join; the
  backfill iterates (learner, skill) pairs already.
