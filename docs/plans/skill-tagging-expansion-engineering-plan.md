# Skill Tagging Expansion — engineering plan (React first)

**Status: prepared 2026-07-27, awaiting (1) OQ#2 decision, (2) taxonomy approval.** Once both
land, everything below is mechanical. No schema changes anywhere in this plan.

## Execution order (strict)

```
1. OQ#2 fix (Option A)                      — ✅ DONE (PR #29 deployed, archived)
2. Taxonomy approval                        — ✅ RATIFIED 2026-07-27 (6 rulings, one rename)
3. seed_react_skills.py + tests             — ✅ DONE (7-test contract, PR #30)
4. Dev rehearsal                            — ✅ DONE (173 tagged, 6/12, backfill clean)
5. Prod rollout window                      — ✅ EXECUTED 2026-07-27
```
**ARC COMPLETE.** Acceptance:
[`../ops/production-acceptance-2026-07-27-react-skill-graph.md`](../ops/production-acceptance-2026-07-27-react-skill-graph.md)
— prod: 233 tagged exercises, attribution 6/12, 11 canonical nodes, 9 edges, invariance
clean. Next frameworks (Vue/.NET/Angular/…) follow this same plan as pure adapter mappings.

## 1. Seed script — `app/scripts/seed_react_skills.py`

Mirror `seed_rest_api_skills.py` exactly (house pattern; consistency beats cleverness):

- `CANONICAL` = the 6 approved nodes; `EDGES` = the 5 approved DAG pairs — global
  (`upsert_canonical_skill`), so re-running never duplicates (partial unique index on slug).
- **One structural difference from FastAPI:** React spans **three Framework rows** (the three
  path slugs), so `LESSON_SKILLS` / `LESSON_PRIMARY` are keyed per framework and `seed()`
  iterates all three. No `_split_multi_skill` needed (taxonomy draft §5 — one primary per
  lesson).
- Tail of `main()` calls the existing platform-wide `backfill_challenge_skills(db)` and
  prints the attribution line — same output contract the acceptance report consumed.
- *Refactoring proposal (optional, NOT required):* extract a shared
  `_seed_taxonomy(db, spec)` helper both scripts call. Benefit is real for curriculum #4+;
  deferring keeps this change purely additive. Owner's call; default = mirror.

## 2. Expected effects (measured against current prod state)

| Metric | Today | After rollout |
|---|---|---|
| Canonical skills | 5 | 11 |
| Tagged exercises | 60 | ~230 (18 React lessons × ~9.6 avg) |
| Challenge attribution | 0/12 (0%) | **6/12 (50%)** — `your-first-component`'s 6 challenges → `ui-composition`; `what-is-fastapi…`'s 6 stay NULL (its lesson is outside the 5 tagged REST lessons — correct, not a gap to "fix" here) |
| learner_skill_state rows | 0 | >0 for any learner with attempts on React lessons (prod has 12 historical exercise attempts; whichever fall on React lessons reconstruct) |

**Learner-visible consequence, flag deliberately:** after `backfill_mastery_state.py`,
learners with pre-tagging React attempts stop being "warming up" — dashboards/presence
start showing focus items. That is the feature working, but it is the first time tagging
retroactively lights up real users; worth a sanity pass on one such learner in verification.

## 3. Tests

- `test_react_skill_taxonomy_contract.py` — the approved slugs/edges are a frozen contract
  (mirrors `test_exercise_identity_contract` philosophy): renaming a canonical slug re-keys
  a controlled vocabulary and needs a migration decision, not a drive-by edit.
- Seed idempotency: run `seed()` twice on a dev-shaped fixture → identical node/edge/tag
  counts (pattern exists in `test_skill_canonical.py` to crib from).
- OQ#2 parity tests per the decision note (live in the fix change, not here).
- CI: no new gates needed — content gate is content-pool-scoped and unaffected (tagging is
  DB-side, deliberately NOT exported to the pool; the pool stays skill-agnostic v2 schema).

## 4. Prod rollout runbook (condensed — full pattern = 2026-07-27 window)

Backup (verified) → before-snapshot (**expect `learner_skill_state` to CHANGE this time** —
invariance scope is source-of-truth tables only: users/progress/attempts/bookmarks/notes/
chat; state is a rebuildable projection) → deploy (seed script + OQ#2 fix ship via normal
CD) → `seed_react_skills` → `backfill_mastery_state` → verify: attribution 6/12, tagged
counts, one backfilled learner's presence sane, source-tables byte-identical → report.
Rollback: skill tags are data — `UPDATE exercises SET skill_id = NULL WHERE …` per
framework + re-run `backfill_challenge_skills`; state rows rebuild by replay.

## 5. Risks

1. **Wrong LESSON_PRIMARY** → wrong challenge attribution. Self-healing: fix the dict,
   re-run seed (idempotent re-tag) + `backfill_challenge_skills` re-derives. Low blast.
2. **Taxonomy churn after approval** — slugs are a controlled vocabulary; the contract test
   makes churn loud. Get the names right in review (draft §6.2).
3. **OQ#2 skipped under time pressure** → the exact corruption the backlog entry describes.
   The rollout runbook refuses to list `backfill_mastery_state` until the fix is merged.
4. **Planner surface area grows 5→11 skills** — planner/diagnosis are already
   skill-count-agnostic (queries, not enums); no code change expected, but the dev
   rehearsal (step 4) exists to catch surprises before prod.
