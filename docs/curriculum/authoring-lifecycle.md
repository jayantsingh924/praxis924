# The Authoring Lifecycle — standard operating procedure for every curriculum release

The official pipeline for ALL future technologies (FastAPI, React, Next.js, Docker, Kubernetes, …).
It is the exact chain that produced the verified 2026-07-25 production baseline. **No shortcuts** — a
curriculum is complete only when it has passed every stage.

```
Curriculum Idea
      ↓
Blueprint Design            owner designs; invariants are conceptual truths, never implementation choices
      ↓
Blueprint Review → FREEZE   owner approves; register the machine-readable blueprint in curriculum_validation
      ↓
Generate (full path)        seed script → DBOS generation; Curriculum Engineering Lead works autonomously
      ↓
Self-Review + Repair        frozen rubric attack-review; regenerate_flagged_slots for defects
                            (update-only, slot_key preserved, before/after diff recorded)
      ↓
Course Audit                deterministic: completeness, structure, B6 exercise gates, blueprint engine → 0 findings
      ↓
Integrity Validation        no duplicates/orphans/collisions (interim inline rules; ADR 0017 subsystem later)
      ↓
Export Canonical Pool       export_content_pool (faithful v2 JSON) — authoring machine only (Contract §9)
      ↓
Git Commit                  human commits; Git is the canonical record
      ↓
CI Validation               ci_content_gate: fresh DB from the pool → CCSS round-trip + integrity + audit; PR blocked on failure
      ↓
CCSS Pull (production)      incremental, selected, mandatory Verify (never reseed — production data-safety rule)
      ↓
Production Verification     read-only: counts, published unchanged, CCSS Synced, student snapshot byte-identical
      ↓
Production Acceptance       written report; APPROVED or BLOCKED with reasons
```

## Production data-safety rule (binding, owner-set 2026-07-25)

No production operation may **reset, recreate, truncate, or reseed** the production database. All
curriculum updates are **incremental through CCSS**. Existing users, progress, attempts, XP,
achievements, bookmarks, notes, and **publication state** must remain unchanged by content operations.
A **verified backup must exist before any write**, and a **post-deployment verification** must prove
learner data is unchanged (before/after snapshots byte-identical).

## Where each stage lives

| Stage | Tooling |
|---|---|
| Blueprint registry | `services/curriculum_validation.py` (`BLUEPRINTS`) |
| Generation | `app/scripts/seed_*.py` + DBOS `generation_workflow` |
| Repair | `app/scripts/regenerate_flagged_slots.py` (B6-gated) |
| Audit / gates | `services/exercise_validators.py` (B6) + `app/scripts/ci_content_gate.py` |
| Pool export/import | `app/scripts/export_content_pool.py` / `import_content_pool.py` (ADR 0015) |
| Sync | CCSS (ADR 0016): `/admin/sync/*`, Developer Contract, Sync History |
| Prod verification | student-safety snapshot + acceptance report (see `docs/ops/`) |
