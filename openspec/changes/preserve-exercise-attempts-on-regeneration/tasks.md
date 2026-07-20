## 1. Stage 1 — Stop the data loss (independently shippable)

- [x] 1.1 Audit every query touching `exercise_attempts` for null-safety on `exercise_id` — progress summary, accuracy stats, achievement sync (`sharp_shooter`), Lucy error-correction lookups, and any admin analytics. Record the list in the PR description.
- [x] 1.2 Fix each join found in 1.1 to tolerate `exercise_id IS NULL` (outer join or explicit null branch). An inner join that silently drops orphans would understate accuracy.
- [x] 1.9 Expose an orphaned-attempt count (`exercise_id IS NULL`) on the existing admin analytics endpoint, so an unexpected jump is observable. Prod does run a CloudWatch agent (`docs/ops/cloudwatch-monitoring.md`), but it is **host-level only** — CWAgent memory/swap/disk metrics plus nginx access/error logs. Application logs are not shipped and there is no in-app metrics client, so an application counter cannot reach CloudWatch without new plumbing (PutMetricData calls, or shipping app logs plus a metric filter). That is out of scope here; `admin_analytics.py` is the surface admins already load.
- [x] 1.10 Document the before/after verification query in the deploy notes: record `count(*)` on `exercise_attempts` before and after the first post-deploy regeneration and assert it is unchanged. Written up as "Deploying a migration that touches learner data" in `docs/ops/production-deployment.md`, including the FK-verification query (because `alembic current` proves the revision ran, not that the DDL took effect) and the mandatory orphan export before any downgrade.
- [x] 1.3 Change `ExerciseAttempt.exercise_id` in `models/progress.py` to `nullable=True` with `ondelete="SET NULL"`.
- [x] 1.4 Write the Alembic migration for 1.3: widen the column to nullable, drop the existing FK constraint, recreate it with `ON DELETE SET NULL`.
- [x] 1.5 Add a regression test: seed a lesson with exercises and attempts, delete the exercises, assert the attempt rows survive with a null `exercise_id`.
- [x] 1.6 Add a regression test at the workflow level: run generation twice over a lesson with recorded attempts, assert the attempt count is unchanged.
- [x] 1.7 Verify `chat_messages.exercise_attempt_id` referents are no longer orphaned by regeneration, and that no code assumes an attempt's exercise is always loadable.
- [x] 1.8 Run the migration against a copy of production data and confirm no constraint violation on existing rows. **Superseded by the real thing, 2026-07-18:** the Stage 1 migration applied cleanly to production itself, and Stage 2's backfill was additionally rehearsed against a scratch copy of the full exercise corpus (427 rows, 0 nulls, 0 duplicate `(lesson_id, slot_key)` pairs) before its constraint revision ran. Note this is stronger evidence than the task asked for on prod data, and weaker on the *copy* rehearsal for Stage 1 specifically — that step was skipped, and the migration's success in prod is what stands in for it.

## 2. Stage 2 — Stable slot identity

Ordered as six commits. **The contract tests land before any code that depends on
them.** `target_count` and the capability list stopped being implementation details
the moment slot keys became identity; the tests are what make that visible to the
next person who edits the planner.

### Commit 1 — Identity contract (tests only, no production code)

- [x] 2.1 Pin `target_count == 10` with a failure message that names the consequence: "Exercise identity contract changed — slot keys are derived from plan shape. A migration strategy is required before this value moves."
- [x] 2.2 Pin the capability list and its ordering, with the same failure message. Ordering matters because slot keys are positional within type.
- [x] 2.3 Assert the planner is deterministic: identical `LessonMetadata` in, identical slot layout out, across repeated calls.
- [x] 2.4 Assert generated slot keys are unique within a plan.
- [x] 2.5 Assert generated slot keys are sequential within each exercise type, with no gaps.

### Commit 2 — Schema (additive only)

- [x] 2.6 Add `slot_key` (nullable) and `objective` columns to `Exercise` in `models/content.py`.
- [x] 2.7 Write the additive Alembic migration for 2.6. No constraint yet, no backfill yet — this commit must be safe to deploy and sit idle.

### Commit 3 — Backfill and constrain

- [x] 2.8 Backfill `slot_key` for existing rows from `order_index` within exercise type.
- [x] 2.9 Verify the backfill produced no nulls and no duplicate `(lesson_id, slot_key)` pairs; resolve collisions before proceeding.
- [x] 2.10 Write a second migration adding the `(lesson_id, slot_key)` unique constraint, run only after 2.9 passes.

### Commit 4 — Planner emits slot keys

- [x] 2.11 Add a `slot_key` field to `ExerciseSlot` in `services/exercise_planner.py`, derived positionally. Use a namespaced, extensible form (`<type>.<variant>.<ordinal>`, e.g. `mcq.basic.03`) rather than a flat `mcq:03`, so adding coding or project exercise kinds later does not require re-keying every existing row.
- [x] 2.12 Confirm the Commit 1 tests still pass against the real derivation rather than a placeholder.

### Commit 5 — Persistence becomes an upsert

- [x] 2.13 Move metadata extraction, validation, and exercise planning from the workflow body (`generation_workflow.py:371-373`) into a `@DBOS.step`.
- [x] 2.14 Rewrite `_persist_exercises_step` as an upsert keyed on `(lesson_id, slot_key)`; remove the bulk `DELETE`. A slot that generates no valid item leaves its existing exercise untouched.
- [x] 2.15 Apply the same upsert to `_persist_fill_exercises_step` in the fill-gaps path.
- [x] 2.16 Persist `ExerciseSlot.objective` onto the `Exercise` row; tolerate an empty objective without failing generation.

### Commit 6 — Regression suite

- [x] 2.17 Assert regeneration issues no `DELETE` against `exercises` and that exercise primary keys are stable across two runs.
- [x] 2.18 Assert a resumed workflow replays its checkpointed plan rather than re-planning.
- [x] 2.19 Assert `PATCH /admin/content/{id}/exercises/reorder` leaves `slot_key` unchanged.
- [x] 2.20 Invariant: after generation or fill-gaps, a lesson's live exercise count equals its planned slot count exactly — never one short, never one over. Assert across a regeneration and across a partially-failed run.
- [x] 2.21 Assert attempts recorded before a regeneration still resolve to the same exercise row afterwards (the payoff Stage 1 could not deliver on its own).
- [x] 2.22 Identity-stability test: snapshot the full `{slot_key: Exercise.id}` mapping after a first generation, regenerate, and assert every surviving `slot_key` maps to the **same UUID**. Then re-plan with an extra slot and assert only the new `slot_key` produced a new UUID — every pre-existing pair is untouched. This catches the regression class where a refactor quietly reverts persistence to replace-mode: attempts would survive (Stage 1 holds) but silently detach from their exercise, which no other test in this suite would notice.

## 3. Stage 3 — Readable history

- [x] 3.1 Add the `exercise_revisions` model: exercise slot reference, question, options, answer, content hash, created timestamp. Rows are immutable.
- [x] 3.2 Write the Alembic migration for 3.1, with a unique index on the content hash scoped to the slot so identical content dedupes.
- [x] 3.3 On exercise persistence, create a revision only when the content hash differs from the slot's current revision. Hash a **canonical serialization of the whole exercise payload**, not a fixed tuple of question/options/answer — otherwise a later field (difficulty, hint, explanation) changes the exercise while leaving the hash identical, and the system silently reuses a stale revision. Canonical form: sorted keys, stable separators, explicit nulls, and a `metadata_version` field inside the hashed payload so the hashing scheme itself can change without colliding with rows written under the old scheme:

      ```json
      {"answer": "...", "difficulty": "...", "explanation": "...", "hint": "...",
       "metadata_version": 1, "options": [...], "question": "..."}
      ```
- [x] 3.9 Add a test that adding a new field to the exercise payload changes the hash. It is the guard for 3.3 — a hash that ignores new fields fails silently and only shows up as learners reading the wrong question months later.
- [x] 3.4 Add `exercise_revision_id` to `ExerciseAttempt` (nullable, no cascade) and populate it in `api/v1/progress.py` when recording an attempt.
- [x] 3.5 Write the Alembic migration for 3.4. Leave pre-existing attempts null — do not fabricate snapshots.
- [x] 3.6 Add a test asserting an attempt against a since-rewritten slot still returns the original question text.
- [x] 3.7 Add a test asserting regeneration with byte-identical content creates no new revision row.
- [x] 3.8 Render "question no longer available" for attempts with a null `exercise_revision_id` wherever attempt history is surfaced.

## 4. Regenerate confirmation (independent of stages 1-3)

- [x] 4.1 Extract the confirmation copy currently inline in `LessonHeader.tsx:57-66` into a shared helper so the three call sites cannot drift.
- [x] 4.2 Guard the lesson-row regenerate action in `_components/LessonRow.tsx` when the lesson is `published` or `generated`; leave `pending` unguarded.
- [x] 4.3 Guard the bulk Generate action in `_components/LessonToolbar.tsx`, with copy naming the selected count and the published count.
- [x] 4.4 Verify the confirmation is reachable and dismissible at a 375px viewport width.
- [ ] 4.5 Add a frontend test covering: guarded when generated, guarded when published, unguarded when pending, and no request sent on cancel.

## 5. Specs, docs, and release

- [x] 5.1 Correct the stale `EXERCISE_PLAN` description in `openspec/specs/content-generation/spec.md` (it claims 3 mcq / 2 fill_blank / 2 calculation; the code plans 10 slots with capabilities hardcoded to mcq).
- [x] 5.2 Update `CLAUDE.md` to document that exercises have stable slot identity and that attempt history is decoupled from exercise lifetime.
- [x] 5.6 After Stage 2 lands, promote design decision D7 into `docs/decisions/0010-exercise-identity-slot-key-vs-uuid.md`. Scope it as a system-wide rule, not Stage 2 implementation notes: why UUID is relational identity, why `slot_key` is business identity, why the two were not merged, why `ExerciseAttempt` retained its UUID FK, and how revisions and regeneration depend on the rule. `design.md` records what this change decided; the ADR is what survives the archive.
- [ ] 5.3 Rebase this change's Alembic revisions against `standardize-db-schema` if that change merges first; do not author parallel heads.
- [x] 5.4 Run `uv run pytest -q` and the migration-drift check (`scripts/check_migration_drift.sh`) green before merge.
- [x] 5.5 Deploy Stage 1 on its own and confirm in production that regeneration no longer reduces the `exercise_attempts` row count. **Confirmed 2026-07-18:** Stage 1 shipped independently; during the Stage 2 prod smoke test a draft lesson was regenerated end to end and `exercise_attempts` held at 52 with 0 orphans before and after.
