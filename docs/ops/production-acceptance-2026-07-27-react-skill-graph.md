# Production Acceptance — React Skill Graph V1 rollout (2026-07-27, second window)

**Scope:** PR #30 (ratified React taxonomy + `seed_react_skills.py` + contract tests) +
production data rollout per `docs/plans/skill-tagging-expansion-engineering-plan.md` §4.
Every production write owner-approved via interactive prompts. Backup first.

| Check | Evidence | Result |
|---|---|---|
| Backup | `practiceai-20260727T135616Z.dump` (780K) restore-verified: `21\|1\|12\|146` restored == live | ✅ |
| Merge/deploy | merge `91549bd`, CI green, Deploy green, containers healthy | ✅ |
| Seed | 6 canonical nodes; **173 exercises tagged** (58/59/56 per React path) — identical to dev rehearsal | ✅ |
| Challenge attribution | **0/12 → 6/12 (50.0%)** — `your-first-component`'s 6 → `ui-composition`; the 6 on untagged lessons stay NULL (correct) | ✅ |
| Mastery backfill | **0 learners / 0 attempts — verified correct, not a failure**: all 12 historical prod attempts sit on `getting-started-with-python` (10) and `what-is-fastapi-and-your-first-app` (2), both untagged lessons. State will build via the live hook as learners practice tagged content | ✅ |
| Invariance | before/after snapshot diff **EMPTY** — users (21), progress, attempts, content (146/146 published), challenges, state: all byte-identical | ✅ |
| Graph totals | canonical nodes 5→11 · DAG edges 4→9 (REST + React sets, disjoint) | ✅ |

**Noted (not a defect):** prod users 23 → 21 since the previous window — two account
deletions in the interim (self-service deletion exists); restored backup matches live, so
data integrity is unaffected.

**Platform state after this window:** two curricula (FastAPI REST + React Foundation) feed
one canonical skill graph under ADR 0022 governance. Lucy's guidance vocabulary is now
competency-based across both. Next frameworks are adapter mappings, not architecture.

✅ **ACCEPTED.** Rollback: tagging is data (`UPDATE exercises SET skill_id = NULL …` per
framework + re-run challenge re-derivation); code via `git revert 91549bd`.
