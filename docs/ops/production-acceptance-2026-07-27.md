# Production Acceptance Report — 2026-07-27

**Scope:** combined release window — **React P3 curriculum release** + **challenge→skill
evidence deploy (PR #28, OpenSpec `add-challenge-skill-evidence`)**, executed serially per
[`release-window-react-p3-challenge-evidence.md`](release-window-react-p3-challenge-evidence.md).
**Method:** every claim verified against the running production system (SSH → in-container,
read-only first); every production write individually owner-approved via interactive
permission prompts. Baseline snapshots taken before any mutation.

## Phase A — Verified backup

| Check | Evidence | Result |
|---|---|---|
| Dump | `~/backups/practiceai-20260727T040722Z.dump` (760K, `pg_dump -Fc`) | ✅ |
| Restore-verify | restored into `verify_restore`; crown-jewel counts `23 users \| 1 lesson_progress \| 12 exercise_attempts \| 140 content_items` — identical to live; scratch DB dropped | ✅ |

## Phase C — React P3 release (CCSS)

| Check | Evidence | Result |
|---|---|---|
| Pre-pull status | global 140 in_sync · **6 pool_ahead** (exactly the P3 lessons) · 0 db_ahead · **0 diverged** — P1/P2 pristine; STOP-gate condition satisfied | ✅ |
| Selected pull | 6 selected, `status=published`, inline **Verify: 6/6 converged, remaining 0** (232 ms); revision `7714a7c913b6` → `1b3f6c5a52f2`; Sync History recorded | ✅ |
| Curriculum gates | `validate_curriculum --slug effects-and-data-fetching`: **0 gate, 0 warn, 2 advisory → PASS** | ✅ |
| Quality audit | `path_quality_report --all`: **146 lessons · 1,433 exercises · 0 deterministic issues** (all 6 P3 lessons 0/0) | ✅ |
| Invariance | snapshot diff = ONLY `content_items` 140→146, `content_published` 140→146, `exercises` 1377→1433; **every learner table byte-identical** | ✅ |
| Live projection | browse `javascript ▸ frontend-development ▸ react` shows all 3 paths (P3 = 6 lessons); search "dependency array" returns the P3 lesson published+generated with full ancestry; sitemap includes P3 | ✅ |
| Tag | `react-p3` → `3bdc305` (pool capture `db0aed7`), pushed (no CI/CD trigger) | ✅ |

## Phase D — Challenge-evidence deploy (PR #28)

| Check | Evidence | Result |
|---|---|---|
| Merge | **merge commit `7f531a2`** (3-commit structure preserved — never squashed) | ✅ |
| CI on main | run `30237607589` — **green, 10m39s** (full pytest, content gate, drift check, image build+push) | ✅ |
| Deploy | run `30238056082` — **green, 55s**; box at `7f531a2`; all four containers healthy | ✅ |
| Migration | `alembic current` = **`fa7bd293c9c0 (head)`** — `lesson_challenges.skill_id` + `learner_skill_state.non_mcq_attempts` applied by CD pre-flight path | ✅ |

## Phase E — Backfill (`seed_rest_api_skills`)

| Check | Evidence | Result |
|---|---|---|
| Skill graph | 5 canonical skills seeded (idempotent); **60 exercises tagged** for `building-rest-apis-with-fastapi` | ✅ |
| Challenge attribution | **0 / 12 lesson_challenges tagged (0.0%)** — the 12 existing prod challenges sit on `what-is-fastapi-and-your-first-app` (6) and `your-first-component` (6), neither of which is a skill-tagged lesson. **Expected under the owner's ship-inert ruling**: the wire is live and NULL-safe; attribution grows with skill-tagging coverage | ✅ (recorded, per tasks.md §7.3/§9.5) |
| Invariance | post-backfill snapshot diff vs post-P3 snapshot = **EMPTY** — zero rows changed in any learner/content/challenge count | ✅ |

## Student safety (window-wide)

`users 23 · lesson_progress 1 (1 completed) · exercise_attempts 12 (0 orphaned) · bookmarks 0 ·
notes 0 · notifications 46 · chat_messages 22 · challenge_attempts 0 · learner_skill_state 0`
— **identical before and after every phase**. No learner data changed.

## Notes / open items

1. **Attribution is 0% on prod today by structure** (6/146 lessons exercise-tagged; none of the
   12 persisted challenges belong to them). First attribution appears when a learner opens
   challenges on a tagged REST-API lesson, or when tagging expands. This is the documented
   ship-inert outcome, not a defect.
2. **⚠️ Do NOT run `backfill_mastery_state.py`** until the mixed-evidence rebuild gap
   (`docs/backlog.md`) is resolved — blocker for the next tagging-expansion arc.
3. `validate_pool` (legacy markdown-pool validator) checks 0 files against the v2 JSON pool —
   superseded by CCSS inline Verify + CI content gate; noted for runbook hygiene.
4. OpenAPI schema is not served on prod (hardening), so response-shape verification rests on
   CI + the dev-stack e2e (response keys captured there) — acceptable, additive-only change.
5. `docs/curriculum/releases.md` registry entry for React deliberately **not** added — registry
   precedent is complete-curriculum entries; owner call whether to add a partial P1–P3 entry
   or wait for React-complete.

## Recommendation

✅ **ACCEPTED.** React P3 is live and defect-free by every deterministic gate; the
challenge-evidence wire is deployed, migrated, backfilled, and provably inert exactly where
content is untagged; learner data is proven untouched end to end. Rollback paths: unpublish
the 6 P3 lessons (content); `git revert 7f531a2` + redeploy (code);
`UPDATE lesson_challenges SET skill_id = NULL` (feature kill-switch, no deploy).
