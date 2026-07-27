# Runbook — Combined production window: React P3 release + challenge-evidence deploy (PR #28)

**Prepared 2026-07-27 (owner-approved sequence; execution owner-gated).** One window, two
releases, **serial — P3 first, PR #28 second** — so any anomaly attributes cleanly to either
the curriculum release or the code deploy, never ambiguously to both.

**Where:** on the EC2 box (`ssh`, repo dir), same as
[`lx-prod-migration-runbook.md`](lx-prod-migration-runbook.md). **During the whole window: no
pushes to `main` except the PR #28 merge itself** — any `main` push (docs included) redeploys
prod (CLAUDE.md). Batch all doc commits for after the window closes.

## Preconditions (verify, don't assume)

- [ ] PR #28 `MERGEABLE`/`CLEAN`, CI green (was, as of 2026-07-27).
- [ ] `main` unchanged since preflight (`3bdc305`); if it moved, re-check PR #28 CI first.
- [ ] Box healthy: all four containers `healthy`; `git status --porcelain` clean on the box.
- [ ] Owner present — Phases A, C, D, E each contain a production write.

## Expected deltas (measured on dev, 2026-07-27)

| Metric | Before (prod, LX-verified) | After P3 release | After PR #28 |
|---|---|---|---|
| Published lessons | 140 | **146** (+6 React P3) | 146 |
| P3 lessons/sections/exercises | — | 6 / 24 / 56 (`effects-and-data-fetching`) | — |
| Schema | head `d5a7c9e1b3f6` | unchanged | head **`fa7bd293c9c0`** (+2 cols) |
| `lesson_challenges.skill_id` | column absent | absent | present; backfill attributes rows on the 6 FastAPI REST-API lessons only (expected low % — ship-inert ruling) |
| Learner base tables | snapshot | **byte-identical** | **byte-identical** |

P3 lesson slugs (publish exactly these 6): `what-effects-are-for`, `the-dependency-array`,
`cleanup`, `fetching-data`, `loading-error-states`, `the-connected-component-tree`.

## Phase A — Verified backup (hard gate) 🔴 owner

Exactly [`lx-prod-migration-runbook.md` §1](lx-prod-migration-runbook.md): `pg_dump -Fc` →
restore into `verify_restore` → crown-jewel counts match live → `dropdb verify_restore`.
Do **not** proceed on an unverified dump.

## Phase B — Before-snapshot (read-only)

Run the LX §2 invariance query → `/tmp/window-before.txt`, **plus** the challenge tables this
window touches:

```bash
docker compose exec -T db psql -U postgres -d practiceai -c "
SELECT 'lesson_challenges' k, count(*) v FROM lesson_challenges
UNION ALL SELECT 'challenge_attempts', count(*) FROM challenge_attempts
UNION ALL SELECT 'learner_skill_state', count(*) FROM learner_skill_state
ORDER BY 1;" | tee /tmp/window-before-challenge.txt
```

## Phase C — React P3 release (CCSS) 🔴 owner

1. **Pre-pull status** (admin sync UI / `/admin/sync/status`): expect the 6 P3 lessons as
   pool-ahead/new under `javascript/react`. **If any P1/P2 lesson shows `diverged`, STOP and
   diff before pulling** — the `db0aed7` pool capture should not have changed shipped content.
2. **Selected pull** (human-directed, pool wins) → mandatory **Verify** → expect
   `converged, remaining 0`; Sync History records the pull. Never reseed.
3. **Publish the 6 P3 lessons** (they arrive unpublished — CCSS never changes publication
   state; publishing is the explicit release act). Published count 140 → 146.
4. **Validators on prod** (read-only):
   `validate_curriculum` · `validate_pool` · `path_quality_report` — expect 0 findings.
5. **Invariance:** re-run Phase B → diff vs before must show **only** the content deltas
   (+6 published, +sections/exercises); learner tables byte-identical.
6. **Projection spot-checks** (from anywhere): guest browse JavaScript ▸ Frontend
   Development ▸ React → Effects & Data Fetching renders; search returns P3 lessons with
   full ancestry; desktop + 375px walkthrough of one P3 lesson.
7. **Tag** (safe mid-window — tags trigger no CI/CD): `git tag react-p3 && git push origin react-p3`.

**Rollback C:** unpublish the 6 lessons (returns learners to the pre-release catalogue);
content rows may stay (inert while unpublished). CCSS pull of the prior pool revision reverses
content if ever needed.

## Phase D — Merge + deploy PR #28 🔴 owner

1. Merge PR #28 with a **merge commit — NOT squash** (the 3-commit structure is the owner's
   reviewable/revertable contract; squashing destroys it).
2. CD runs: CI on `main` → deploy → **pre-flight migration check** → `alembic upgrade head`
   applies `fa7bd293c9c0` (two additive ALTERs, no backfill inside the migration).
3. Post-deploy: containers `healthy`;
   `docker compose exec -T backend alembic current` → `fa7bd293c9c0 (head)`;
   spot-check a lesson page + `/learn` + Lucy still serve.

Both new columns are **inert until backfilled** — deploy itself changes no behaviour.

**Rollback D:** `git revert` the merge commit + redeploy. Schema stays (additive, nullable /
defaulted — old code reads it fine); a data-level disable is
`UPDATE lesson_challenges SET skill_id = NULL;` (turns the feature fully off with no deploy).

## Phase E — Backfill (production WRITE) 🔴 owner

```bash
docker compose exec -T backend python -m app.scripts.seed_rest_api_skills
```

Idempotent (safe to re-run). Record BOTH printed lines verbatim in the acceptance report —
exercises tagged, and `Challenge attribution: X/Y (Z%)`. Expected: only challenges belonging
to the 6 FastAPI REST-API lessons attribute; most/all others stay NULL (ship-inert ruling —
this is correct, not a failure).

## Phase F — Production verification (read-only)

1. Re-run Phase B queries → `/tmp/window-after*.txt`; learner base tables **byte-identical**
   (content/challenge counts differ only by the expected deltas).
2. `SELECT count(*) FROM lesson_challenges WHERE skill_id IS NOT NULL;` matches Phase E's X.
3. Read-only API spot-checks: challenge list on a FastAPI lesson (response keys unchanged —
   no `skill_id` leaks); `GET /mentor/presence` for the demo learner (200, shape additive).
   **Do not create test users or submit attempts on prod.**
4. One real learner's `GET /learner/state` before/after (same JSON expected).

## ⚠️ Standing caution after this window ships

**Do NOT run `app/scripts/backfill_mastery_state.py` until the mixed-evidence rebuild gap is
resolved** (`docs/backlog.md`, "Mixed-evidence rebuild gap"): its MCQ-only replay would
overwrite any learner state that now contains real challenge evidence and leave
`non_mcq_attempts` stale. This window never invokes it — `seed_rest_api_skills` (Phase E)
tags content only and is safe — but the *next* arc (skill-tagging expansion) is that script's
documented trigger, so the gap must be closed (owner call on Open Question #2) first.

## Phase G — Close-out (after the window)

1. Acceptance report in `docs/ops/` (FastAPI-V1 format), including the §7.3 attribution
   numbers from Phase E.
2. `openspec archive add-challenge-skill-evidence` (`/opsx:archive`) — flips tasks.md §8.4.
3. `docs/curriculum/releases.md`: **owner call** — either a provisional "React P1–P3
   (Foundation)" entry now or wait for React-complete; registry precedent (FastAPI V1) is
   complete-curriculum entries. Draft fields ready: 3 paths · 18 lessons · 72 sections ·
   173 exercises · tag `react-p3` · pool `javascript/react` @ `db0aed7`.
4. Batch-push all held doc commits (this file's checkboxes, report, plan updates) in ONE
   push after verification — one redeploy, consciously.
5. `docs/project-plan.md`: flip React P3 release + challenge-evidence deploy rows; bump
   Last reconciled.
