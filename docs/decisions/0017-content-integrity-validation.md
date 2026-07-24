# 0017. Content Integrity Validation (CIV)

**Status:** PROPOSED — full design for owner review. **Freeze before any implementation** (CCSS discipline).
**Date:** 2026-07-25
**Sibling of:** [ADR 0016 (CCSS)](0016-canonical-content-synchronization-system.md) — a SEPARATE subsystem.
CCSS synchronizes faithfully; CIV validates what is being synchronized. Neither mutates content.

## Context

CCSS v1 correctly synchronized the pool into the DB and thereby exposed a pre-existing data-model defect:
two live "Python" technologies (`python` + `python-2`, a create-collision artifact). The incident was
repaired as a one-time operational task (hash-verified merge + soft delete — see §Repair boundary). This ADR
designs the **permanent subsystem** that detects this class of problem, reports it consistently, blocks
critical operations, and **never silently mutates data**.

## 1. Scope

CIV validates **both sides** (canonical pool AND database) at every level:
**Technology → Domain → Framework/Path → Lesson → Section → Exercise → cross-references (pool↔DB).**
It is **deterministic** (rule-based, no LLM — same authority model as the exercise validators) and
**read-only** by construction.

## 2. Severity model

Four levels, each with **defined behavior** — behavior is part of the contract, not left to callers:

| Severity | Meaning | Sync (pull/push) | CI | UI |
|---|---|---|---|---|
| **INFO** | Notable, not a defect (e.g. empty path) | Allow | Pass | Show (collapsed) |
| **WARNING** | Suspicious, not integrity-breaking (e.g. `-N` slug artifact) | Allow | Pass, annotated | Show |
| **ERROR** | Integrity violated, blast radius limited to one scope (e.g. duplicate lesson slug in a path) | **Block the AFFECTED scope only** | **Fail** | Show prominently |
| **CRITICAL** | Structural integrity broken globally (e.g. duplicate live technology) | **Block ALL sync** | **Fail** | Banner |

## 3. Rule registry

Rules are a **declarative registry** (id, severity, description, recommendation), not logic scattered in
code — new rules are added to the registry; severities are data, reviewable in one place.

| ID | Level | Rule | Severity | Fix recommendation |
|---|---|---|---|---|
| CIV-T01 | Technology | duplicate **name** among live techs | CRITICAL | consolidate via guarded repair (see §Repair) |
| CIV-T02 | Technology | duplicate slug (should be impossible; DB drift) | CRITICAL | repair script |
| CIV-T03 | Technology | live slug is another live slug + `-N` (collision artifact) | WARNING | investigate origin; consolidate |
| CIV-T04 | Technology | live tech absent from pool / pool tech with no live DB tech | WARNING | export or import the missing side |
| CIV-D01 | Domain | duplicate slug under one parent | CRITICAL | repair script |
| CIV-D02 | Domain | branch+leaf violation (D9: subdomains AND paths) | CRITICAL | move paths or subdomains |
| CIV-D03 | Domain | domain's `technology_id` ≠ parent domain's | CRITICAL | repair script |
| CIV-P01 | Path | duplicate slug under one domain | ERROR | rename/merge |
| CIV-P02 | Path | same path slug under multiple live techs | WARNING | verify intentional (e.g. "fundamentals" ok) |
| CIV-P03 | Path | 0 live lessons | INFO | fill or remove |
| CIV-L01 | Lesson | duplicate slug within a path | ERROR | rename/merge |
| CIV-L02 | Lesson | `-N` slug shadowing a live sibling | WARNING | investigate; likely collision artifact |
| CIV-L03 | Lesson | live lesson under a soft-deleted parent (orphan) | CRITICAL | restore parent or trash lesson |
| CIV-L04 | Lesson | broken parent reference | CRITICAL | repair script |
| CIV-S01 | Section | duplicate `section_type` per lesson | ERROR | keep newest, trash duplicate |
| CIV-E01 | Exercise | duplicate `slot_key` per lesson | ERROR | keep newest, trash duplicate |
| CIV-X01 | Cross | pool scope that stops resolving in the DB after a pull | WARNING | re-pull / investigate mapping |

## 4. Output contract (stable, additive-only — same discipline as CCSS)

```jsonc
{
  "summary": {"info": 0, "warning": 0, "error": 0, "critical": 0, "clean": true},
  "issues": [
    {
      "rule": "CIV-T01",
      "severity": "critical",
      "entity": {"level": "technology", "path": "python-2"},   // slug path of the offender
      "message": "duplicate technology name 'Python' (python, python-2)",
      "recommendation": "consolidate via guarded repair script"
    }
  ]
}
```
A schema-freeze test enforces additive-only, exactly like CCSS's.

## 5. Execution points

1. **Manual** — `GET /admin/integrity/report` + an admin panel section.
2. **CI** — `python -m app.scripts.check_content_integrity` in `ci.yml`; non-zero exit on ERROR/CRITICAL.
3. **Before sync** — CCSS pull/push call CIV first and apply the severity table (CRITICAL → 409 for all,
   ERROR → 409 for the affected scope, with the report in the response body).
4. **Before release** — a line item in the release checklist (report must be clean).

## Repair boundary (what CIV is NOT)

**CIV never fixes anything.** It detects → reports → blocks. Repair is a separate, one-time, human-approved
operational task per incident, following the pattern proven by the python-2 consolidation:

```
hash-verify (canonical hash, both sides) → ABORT if anything is unique/different →
preserve learner-visible state (publication, progress) → SOFT-delete only (reversible) →
re-run the integrity report to confirm clean
```

A future "suggested repair" feature may *describe* fixes (v2, advisory-only) — it still never executes them.

## Non-goals (v1)

Auto-fix of any kind; LLM/semantic duplicate detection (same content under different slugs) — possible v2,
advisory-only; scheduled/background runs (the four execution points cover the lifecycle).

## Rollout slices (after freeze)

1. **Engine** — rule registry + `validate(db, pool_dir) -> report` (pure; productionize the incident
   report script) + output-contract freeze test.
2. **CI gate** — the CLI + `ci.yml` wiring.
3. **Sync integration** — CCSS pull/push call CIV per the severity table.
4. **Admin surface** — `GET /admin/integrity/report` + panel section.
