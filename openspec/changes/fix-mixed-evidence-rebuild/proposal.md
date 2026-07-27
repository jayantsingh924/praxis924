## Why

`add-challenge-skill-evidence` (shipped 2026-07-27) made a passing challenge Submit real
learner-model evidence through the incremental writer — but the replay path
(`mastery_repository._observations_for` → `rebuild_and_persist`) still reads **only MCQ
`ExerciseAttempt` rows**. INV-B ("the incremental write MUST equal an in-order replay of the
same attempts") is therefore broken for exactly the case the wire activates: rebuilding a
learner who holds a challenge pass overwrites their state from an MCQ-only recomputation and
leaves `non_mcq_attempts` stale. `backfill_mastery_state.py` — the documented rollout tool
after every curriculum tagging — would corrupt those rows.

**Owner decision (2026-07-27): Option A — historical challenge replay becomes first-class**
(full analysis: `docs/plans/oq2-mixed-evidence-rebuild-decision.md`). Decided now because
production's challenge-attempt set is still empty, so extending the replay source has zero
retroactive effect today.

## What Changes

- `_observations_for` additionally replays the learner's **passing Submit**
  `ChallengeAttempt` rows for the skill (joined through `lesson_challenges.skill_id`),
  merged with MCQ observations in `created_at` order, marked `is_challenge=True` — exactly
  mirroring what the incremental path emits (D4: Runs and failing Submits are never
  evidence; first-on-item is judged against ALL prior Submits, pass or fail).
- The replay fold reconstructs `non_mcq_attempts`; `rebuild_and_persist` writes it.
- No algorithm change, no parameter change ⇒ **no `ENGINE_VERSION` / `rule_version` bump**
  (ADR 0019 §6 does not trigger); this aligns the replay source with the single writer.

### Explicitly NOT in this change

No schema changes. No behavior change on the incremental path. No change to
`backfill_mastery_state.py` beyond what it inherits from the repository. No skill tagging.

## Capabilities

### Modified Capabilities
- `challenge-mastery-evidence`: challenge evidence becomes rebuildable — state
  reconstruction replays it identically to the live emission.

## Impact

- `backend/app/repositories/mastery_repository.py` — `_observations_for`, `_Projection`,
  `_fold`, `rebuild_and_persist` docstrings/logic.
- Tests: parity/exclusion/ordering coverage in `test_mastery_backfill.py`.
- **Known replay shadows carry over unchanged** (documented, accepted): attempts whose
  challenge was cascade-deleted by regeneration or re-attributed to NULL cannot be re-mapped
  on replay — the incremental path captured them live (same class as orphaned
  `exercise_attempts`).
