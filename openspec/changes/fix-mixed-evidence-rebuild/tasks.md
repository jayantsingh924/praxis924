> Owner-approved 2026-07-27 (Option A). Scope is `mastery_repository.py` + tests only.
> Merge when green; STOP after — React tagging waits for the taxonomy review.

## 1. Replay extension

- [x] 1.1 `_observations_for`: add the challenge stream — all Submits for the (learner, skill) via `lesson_challenges.skill_id`, per-challenge first-Submit ordering, observations emitted only for passes (`is_challenge=True`), merged deterministically with MCQ observations by `(created_at, source)`
- [x] 1.2 `_Projection` + `_fold`: reconstruct the `non_mcq` counter from challenge observations
- [x] 1.3 `rebuild_and_persist`: write `non_mcq_attempts`; update module docstrings (remove the "Phase-1-follow-on" deferral note)

## 2. Parity tests (`test_mastery_backfill.py`)

- [x] 2.1 Mixed MCQ+challenge stream: incremental row == rebuilt row field-for-field, including `non_mcq_attempts`; idempotent on re-run
- [x] 2.2 Runs and failing Submits excluded; fail-then-pass yields `is_first=False` parity (distinct_items/first_try_correct match the live path)
- [x] 2.3 Orphaned/unattributed challenge history tolerated (challenge deleted → rebuild omits it without error)
- [x] 2.4 Full targeted suite (mastery/mentor/challenge/backfill) green; no regression

## 3. Close-out

- [ ] 3.1 `openspec validate fix-mixed-evidence-rebuild --strict` green; PR; CI green; merge (merge commit); archive after deploy confirms
- [ ] 3.2 Update `docs/backlog.md` mixed-evidence entry → resolved; note in `skill-tagging-expansion-engineering-plan.md` that step 1 is done
