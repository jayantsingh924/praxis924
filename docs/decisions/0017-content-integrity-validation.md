# 0017. Content Integrity Validation (CIV)

**Status:** PROPOSED — design draft for owner review. No implementation until accepted.
**Date:** 2026-07-25
**Sibling of:** [ADR 0016 (CCSS)](0016-canonical-content-synchronization-system.md) — a SEPARATE subsystem,
not CCSS v1.1. CCSS synchronizes faithfully; CIV validates what is being synchronized.

## Context — the incident that motivates this

CCSS v1 correctly synchronized the canonical pool into the local DB — and thereby exposed a pre-existing
data-model defect: **two "Python" technologies** (`python` + `python-2`, both created 2026-07-22; the
`-2` slug is a create-collision artifact, confirmed by 4 lessons with `-2`-suffixed slugs under it). The
pull also resurrected the soft-deleted `python` (imports un-delete by design, for rebuilds), making both
live. **Sync was correct; the data was not.** Without an integrity layer, tomorrow it's a duplicate React,
a FastAPI under the wrong parent, or the same lesson in two paths — silently preserved by a faithful sync.

## Decision (proposed)

A **Content Integrity Validator**: a read-only engine that scans the canonical pool AND the DB against a
set of integrity rules, produces an **Integrity Report**, and (for critical violations) **blocks sync**.

**Boundaries (mirroring CCSS discipline):**
- CIV **observes and reports; it never mutates content.** Fixing data is a human/maintenance action.
- CIV is **deterministic** — rule-based, no LLM (same authority model as the exercise validators).
- CIV runs **before sync** (a pull/push with critical violations → 409 with the report) and **on demand**
  (admin panel + CLI + CI).

## Rules (v1)

| Level | Rule | Severity |
|---|---|---|
| Technology | duplicate **name** among live techs (e.g. two "Python") | **critical** |
| Technology | slug that is another live tech's slug + `-N` suffix (collision artifact) | warning |
| Technology | a live tech absent from the canonical pool, or vice versa | warning |
| Domain | duplicate slug under one technology; branch-and-leaf violation (D9) | **critical** |
| Framework/Path | duplicate slug under one domain; same path slug under multiple technologies | **critical** |
| Lesson | duplicate slug within a path; `-N`-suffixed slug shadowing a sibling (collision artifact) | warning |
| Lesson | orphaned (framework/domain/tech soft-deleted above it while it is live) | **critical** |
| Section/Exercise | duplicate `section_type` per lesson; duplicate `slot_key` per lesson; broken lesson reference | **critical** |
| Cross | pool scope whose tech/domain slugs don't resolve in the DB after a pull (mapping drift) | warning |

**critical → sync blocked** (409 + report). **warning → reported, sync proceeds.**

## Shape

- `services/content_integrity.py` — `validate(db, pool_dir) -> IntegrityReport` (pure, testable).
- CCSS pull/push call it first; `GET /admin/integrity/report` for the panel; CLI for CI
  (`python -m app.scripts.check_content_integrity`, non-zero exit on critical) wired into `ci.yml`.
- Report format mirrors the sync panel: per-level ✅/⚠️/❌ with the offending slugs.

## Immediate remediation (this incident — one-time, human-approved, NOT the validator)

1. Canonical pool is already correct (one `python`). **DB fix = consolidate:** keep `python` (canonical),
   migrate anything unique out of `python-2` (its 1 published lesson + review of the 85-lesson set, of
   which 4 are `-2` collision duplicates), then soft-delete `python-2`. Local-only (prod verified clean).
   Executed as a guarded, dry-run-first script **after owner sign-off** — it touches a published lesson.
2. CI gains the integrity check so this class of defect can never reach production again.

## Out of scope (v1)

Auto-merge/auto-fix of any kind; LLM-based semantic duplicate detection (e.g. same lesson content under
different slugs) — a possible v2, advisory-only per the authority model.
