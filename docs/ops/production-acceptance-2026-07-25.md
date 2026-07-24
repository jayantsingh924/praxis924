# Production Acceptance Report — 2026-07-25

**Scope:** FastAPI + Python Fundamentals curricula, CCSS v1.0, content repairs.
**Method:** every claim below was verified **against the running production system** (SSH → in-container,
read-only first), not inferred from local state. Baseline snapshots taken before any mutation.

## Deployment

| Check | Evidence | Result |
|---|---|---|
| Deployed commit | box `git log -1` = `2730f8c` (the production-readiness merge) | ✅ |
| Repo/pool cleanliness | `git status --porcelain` = one **mode-only** change (`scripts/check_volume_identity.sh` 644→755, chmod +x; content untouched) | ✅ (benign, documented) |
| Containers | backend / db / frontend / redis all `healthy` post-deploy | ✅ |
| Deployed code version | container has v2 exporter (`SCHEMA_VERSION = 2`) + `/admin/sync/*` endpoints | ✅ |

## CCSS (production)

| Check | Evidence | Result |
|---|---|---|
| Capabilities | `{can_pull: true, can_push: false, environment: "production"}` — push disabled by governance | ✅ |
| Pre-pull status | 107 in_sync, **21 diverged** — exactly the 21 repaired lessons (6 fastapi + 15 fundamentals); pool (repaired) vs prod DB (pre-repair) | ✅ expected |
| Controlled pull | 21 selected, human-directed (pool wins) · verify: **21/21 converged, remaining 0** · Sync History recorded | ✅ |
| Post-pull status | **Synced — 128/128 in_sync, 0 diverged** | ✅ |

## Content

| Check | Evidence | Result |
|---|---|---|
| Counts | 3 live techs · 18 paths · 128 lessons · 512 sections · 1,261 exercises | ✅ |
| Integrity report | **0 CRITICAL · 0 WARNING · 0 INFO** (no duplicate techs/slugs/orphans; no python-2 on prod) | ✅ |
| Course audit (pre-pull) | 45 student-facing defects **live on published content** (optionless MCQs, dup options/questions) | ❌ → fixed by the pull |
| Course audit (post-pull) | **0 findings** across 13 audited paths / 98 lessons / 973 exercises | ✅ |
| Published count | **128 published before = 128 published after** — the pull changed content only, never publication state (Contract §5, test-proven) | ✅ |

## Student safety (read-only baseline → post-pull, byte-identical)

22 users · 1 lesson-progress (1 completed) · 11 exercise attempts (11 with live exercise, **0 orphaned**) ·
26 achievements · 1 review schedule · 122 sessions · 5 time-spent rows · 0 notes/bookmarks/likes ·
**0 broken lesson references.** Every count identical before and after the pull. **No learner data changed.**

## Remaining risks

1. **No scheduled DB backups on the box** (known, tracked — inventory §10). DR runbook untested. Highest operational risk.
2. ADR 0017 (Content Integrity Validation) designed but not implemented — integrity is currently verified by manual runs, not a CI/sync gate.
3. Course audit scripts are session artifacts, not committed CI checks (folded into ADR 0017's scope).
4. Visual verification checklist (responsive/theme) for the new admin sync UI still pending.

## Recommendation

✅ **APPROVED FOR PRODUCTION.** Both curricula are live, defect-free by every deterministic gate,
canonically synchronized (Git = DB), with learner data proven untouched. Rollback path: `git revert` the
merge + redeploy (content changes are additionally reversible via CCSS pull of the prior pool revision).
