## Metadata

**Risk:** P0 — active production data loss. Stage 1 is independently deployable and should not wait on the rest.

**Phase:** P0 (Stage 1) · P1 (Stages 2-3)

**Owner:** Content Platform

**Deployment:**
- Requires migration: yes — Alembic, one revision per stage.
- Zero downtime: yes. Stage 1 widens a column and swaps a delete rule; no table rewrite, no lock beyond the ALTER. Stage 2's constraint is added only after backfill verification, so it cannot fail mid-deploy.
- Rollback: `alembic downgrade` per stage. Stage 1's downgrade is **destructive** — it deletes orphaned attempts to restore `NOT NULL`. Export `SELECT * FROM exercise_attempts WHERE exercise_id IS NULL` first. This is a mandatory runbook step, not a suggestion.

**Requires:** none. Stage 1 depends on no other change.

**Blocked by:** none. Note `standardize-db-schema` (active, 9/31) adds Alembic revisions to the same linear history; whichever merges second rebases. It does not touch `exercises` or `exercise_attempts`, so there is no logical conflict.

**Blocks:**
- Exercise revisions and any lesson-level content versioning — both need stable exercise identity first.
- Skill- or objective-level progress reporting — depends on `Exercise.objective` being persisted (Stage 2).
- Any curriculum restructure that deletes lessons, which is unsafe for learner history until Stage 1 ships.

## Why

Regenerating a lesson silently destroys every learner's exercise attempt history for that lesson. `_persist_exercises_step` deletes all `Exercise` rows and re-inserts them with fresh UUIDs (`generation_workflow.py:201`); `ExerciseAttempt.exercise_id` carries `ondelete="CASCADE"` (`progress.py:42`), so the bulk delete cascades through learner history. Nothing warns the admin, nothing tells the learner, and nothing can recover the rows.

This is reachable today from the two least-guarded controls in the admin console: the lesson-row regenerate icon and the bulk-bar **Generate** button both `POST /admin/content/{id}/generate` with no confirmation — the only confirm dialog lives on the lesson detail page. Bulk-regenerating a set of already-published lessons is the widest-blast-radius unguarded action we ship.

The same event produces two contradictory outcomes, which is the clearest sign the identity model is wrong: `LessonProgress` and `ReviewSchedule` key on `lesson_id` and **survive** (a learner stays "completed" on content they never read), while `ExerciseAttempt` keys on `exercise_id` and **vanishes**.

## What Changes

- **BREAKING (data model):** `ExerciseAttempt.exercise_id` stops cascading on delete. Attempt rows outlive the exercise rows they reference.
- `ExerciseAttempt` gains a snapshot of the question it was answered against, so history stays readable regardless of what happens to the live exercise — following the existing `LessonCitation` precedent, which denormalizes `source_name` + `snippet` so citations survive chunk deletion.
- `Exercise` gains a **stable slot key** derived from the generation plan. Regeneration UPSERTs by `(lesson_id, slot_key)` instead of delete-then-reinsert, so an exercise keeps its identity across runs and "the learner previously got this wrong" logic keeps working.
- `Exercise` persists the **learning objective** its slot was planned against. `ExerciseSlot` already carries `objective` (`exercise_planner.py:18`) and `plan_exercises` already maps slots round-robin to objectives for coverage (`exercise_planner.py:71-78`) — the value is currently discarded at persist time. Persisting it makes learning objectives queryable at near-zero cost and is a prerequisite for later skill-level progress work.
- Exercise planning moves inside a `@DBOS.step`. It currently runs in the workflow body (`generation_workflow.py:371-373`), so crash-recovery replay can produce a different slot plan than the original run — unacceptable once slot keys are identity.
- The fill-gaps persistence path (`generation_workflow.py:525`) adopts the same slot-keyed upsert.
- Regenerate gains a confirmation on the lesson-row and bulk paths when any targeted lesson is published or already generated, matching the severity of the existing detail-page confirm.

## Capabilities

### New Capabilities
- `exercise-identity`: How an exercise is identified across regenerations — slot-key derivation, stability guarantees, and the contract that content-generation and progress both depend on.

### Modified Capabilities
- `progress`: Attempt history must survive regeneration and deletion of the referenced exercise; attempts carry a question snapshot.
- `content-generation`: Exercise persistence becomes a slot-keyed upsert rather than a wholesale replace; the planned learning objective is persisted; exercise planning becomes a checkpointed step.
- `lesson-authoring-workspace`: The existing "Regenerate is a guarded destructive action" requirement extends beyond the detail page to the lesson-row and bulk-selection paths.

## Impact

**Backend**
- `models/progress.py` — `ExerciseAttempt` FK behavior + snapshot columns.
- `models/content.py` — `Exercise` gains `slot_key` and `objective`.
- `services/generation_workflow.py` — `_persist_exercises_step`, `_persist_fill_exercises_step`, and the planning call site.
- `services/exercise_planner.py` — slot-key derivation on `ExerciseSlot`.
- `api/v1/progress.py` — populate the snapshot when recording an attempt.
- Alembic migration: column ALTERs on two existing tables (not `create_all` territory).

**Frontend**
- `_components/LessonRow.tsx`, `_components/LessonToolbar.tsx` — regenerate confirmation.

**Adjacent**
- `chat_messages.exercise_attempt_id` currently loses its referent when attempts cascade away; preserving attempts fixes that Lucy-history collateral damage for free.
- Backfill required for existing `Exercise` rows (no slot key) and existing `ExerciseAttempt` rows (no snapshot). Historical attempts cannot recover a snapshot — the migration must define what those rows show.

**Sequencing**
- `standardize-db-schema` is active at 9/31 and converts enums to plain strings on `ContentItem.status` / `generation_status`. It does not touch `Exercise` or `ExerciseAttempt`, so the migrations are independent — but both add Alembic revisions, so ordering must be resolved at merge, not authored in parallel and hoped for.

**Explicitly out of scope** (later changes): full content versioning / snapshots / rollback; catalog-vs-curriculum split; reusable lesson library; knowledge graph; skill graph; lifetime update feed; slug immutability; taxonomy approval persistence; syllabus draft-preview-apply.
