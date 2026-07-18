## Context

Regeneration replaces a lesson's exercises wholesale. `_persist_exercises_step` (`generation_workflow.py:196-222`) issues `db.query(Exercise).filter(Exercise.lesson_id == lid).delete()` then re-inserts with fresh UUIDs. `ExerciseAttempt.exercise_id` is `ForeignKey("exercises.id", ondelete="CASCADE")` and `nullable=False` (`progress.py:42`). The bulk delete therefore cascades into learner history.

The current model has no concept of an exercise *position* that outlives its *content*. `Exercise` rows are treated as disposable generation output, while `ExerciseAttempt` treats them as durable referents. Those two beliefs are incompatible, and the DB resolves the conflict by deleting learner data.

Three pieces of the eventual answer already exist and should not be rebuilt:

- `ExerciseSlot` (`exercise_planner.py:15-18`) already models a planned position: `exercise_type`, `kind_label`, `objective`.
- `plan_exercises` (`exercise_planner.py:52-80`) already maps slots round-robin across learning objectives for coverage, and is deterministic given its input metadata.
- `LessonCitation` (`content.py:422-455`) already establishes the house pattern for surviving upstream deletion: denormalize `source_name` + `snippet` so a citation stays readable after its chunk is gone.

The constraint that shapes everything below: `plan_exercises` is deterministic, but its input is not. `learning_objectives` comes from `extract_lesson_metadata`, an LLM call. Two runs over the same lesson can legitimately produce different objectives.

## Goals / Non-Goals

**Goals:**
- No admin action can destroy learner attempt history. This is the P0 and it must be shippable on its own.
- Attempt history stays *readable* after the exercise it referenced is gone or rewritten.
- An exercise keeps a stable identity across regenerations where one is semantically defensible, so per-exercise learner signal (repeat mistakes, Lucy's error-correction context) survives.
- Persist the learning objective the planner already computes.
- Close the unguarded bulk-regenerate path that makes this trivially reachable.

**Non-Goals:**
- Full lesson versioning, content snapshots, diffing, or rollback.
- Reconstructing history for attempts already destroyed. It is unrecoverable; we only stop future loss.
- Learner-facing UI for attempt history against retired exercises. Data correctness first; presentation is a follow-up.
- Any change to how exercises are *generated* or graded.

## Decisions

### D1: Positional slot key, and an honest statement of what it does not guarantee

`Exercise` gains `slot_key`, unique per `(lesson_id, slot_key)`. Regeneration UPSERTs by that pair instead of delete-then-insert.

The key is **positional** — derived from the slot's ordinal within its exercise type, e.g. `mcq:03`. Considered and rejected:

- *Key on objective text or its hash.* Semantically ideal, but the objective is LLM-generated and varies between runs. A key that changes whenever the model rephrases "Understand loops" as "Understand iteration" is not a key.
- *Key on question-text hash.* Same defect, worse — the question changes by design on regeneration. Identity would never survive the very event it exists to survive.
- *Reuse `order_index`.* It is already mutated by exercise reorder (`PATCH /admin/content/{id}/exercises/reorder`), so admin reordering would silently rewrite identity.

Positional keying is stable in practice today: `capabilities` is hardcoded to `[mcq]` (`exercise_planner.py:42`) and `target_count=10` is fixed at both call sites, so slot count and type do not vary run to run.

But positional identity is a **heuristic, not a guarantee**. If slot 3's objective shifts from "Understand loops" to "Understand list comprehensions", the learner's old attempt is now attached to a materially different question. This is precisely why D1 cannot be the whole answer.

### D2: Attempt history is decoupled from exercise lifetime — this is the correctness guarantee

`ExerciseAttempt.exercise_id` becomes `nullable=True` with `ondelete="SET NULL"` (it is currently `nullable=False`, so the migration must widen it first).

This — not D1 — is what makes the guarantee hold. D1 is a heuristic that keeps identity attached *most* of the time. D2 means that even when the heuristic is wrong, when a slot disappears, when `target_count` changes, when someone hard-deletes an exercise by hand, the history row still exists. Shipping D1 alone would build learner-data safety on the assumption that an LLM keeps returning the same objectives, which is not an assumption worth betting learner data on.

Ordering follows from this: D2 ships first and independently.

### D3: Snapshot via an immutable revision row, not per-attempt denormalization

Attempts must stay readable, which means the question text must survive. Two ways:

- *Denormalize onto each attempt* (the literal `LessonCitation` pattern). Simple, one migration. But an attempt row is written per submission — this duplicates the question, options, and answer across every submission. At the scale being planned for (hundreds of thousands of learners), that is tens of gigabytes of duplicated text and it grows with usage, not with content.
- *Immutable `ExerciseRevision` row, referenced by attempts.* A revision is created when a slot's content actually changes; attempts carry `exercise_revision_id`. Storage scales with content churn (tens of rows per lesson) instead of with submissions (millions).

Choose the revision table. `LessonCitation`'s denormalization is right for its cardinality — one citation set per generation run — and wrong for this one.

This also lands on the same shape the architecture discussion arrived at independently (`slot → revision 1 → revision 2 → revision 3`), so the P0 fix is a first slice of the eventual versioning model rather than something to be undone later. It does **not** commit us to lesson-level versioning: revisions here are scoped to exercise content only.

### D4: Exercise planning moves inside a `@DBOS.step`

Planning currently runs in the workflow body (`generation_workflow.py:371-373`), outside any checkpoint. Every other LLM call in the file is step-wrapped. Today that produces a tolerable inconsistency; once slot keys are identity, a crash-recovery replay that re-plans differently would remap learner attempts to the wrong slots. Wrapping it makes the plan part of the durable record.

### D5: Persist the planned objective

`Exercise` gains `objective`, populated from `ExerciseSlot.objective`, which is computed today and discarded at persist time. Near-zero cost, and it is the prerequisite for any later skill-level or objective-level progress reporting. It is explicitly *not* a new entity in this change — a string column on `Exercise`, nothing more.

### D6: Confirmation matches blast radius, not code path

`lesson-authoring-workspace` already specifies "Regenerate is a guarded destructive action", but the guard was only implemented on the detail page (`LessonHeader.tsx:57-66`). The lesson-row icon and bulk-bar Generate reach the same endpoint unguarded.

Confirm when any targeted lesson is `published` or already `generated` — the states where destroying work is possible. First-time generation of a pending lesson stays frictionless. Bulk confirmation names the count and how many are published.

Note this is defence in depth, not the fix. After D2/D3 regeneration is no longer destructive to learner history; the confirm protects *authoring* work (hand-edited sections and exercises), which remains genuinely replaced.

### D7: Two identities, with an explicit boundary between them

After Stage 2 an exercise has two identifiers, and conflating them is how this class
of bug returns. The rule:

- **`Exercise.id` (UUID) is a database relation.** Use it for foreign keys, joins, and
  row addressing. Nothing else.
- **`slot_key` is the business identity.** Use it for "is this the same exercise as
  before", for correlating across regenerations, and for anything a human reasons about.

Concretely: a new feature that wants to say "the learner keeps getting slot 3 wrong"
must key on `slot_key`, not on `Exercise.id` — the UUID answers "which row", never
"which exercise". Existing call sites are not migrated wholesale in this change; the
boundary is documented so new code lands on the right side of it and old code moves
opportunistically.

`ExerciseAttempt` deliberately keeps its UUID FK rather than switching to `slot_key`,
because Stage 1 already guarantees the row survives regardless. Adding a second
identity column to attempts would be a second thing to keep in sync for no gain.

## Risks / Trade-offs

- **Positional keys drift if the plan shape changes** → `target_count` and `capabilities` become load-bearing. Assert plan shape in the workflow and pin the values with a test that fails loudly if either is changed without a migration strategy.
- **An attempt can end up attached to a semantically different question** → Unavoidable while objectives are LLM-generated. Mitigated by D3: the revision snapshot records what was actually answered, so the record is never *wrong*, only the "same exercise" grouping is approximate. Revisit if objectives ever gain stable ids.
- **Backfill has no ground truth** → Existing `Exercise` rows get slot keys assigned by current `order_index` within type; existing attempts get a null `exercise_revision_id`. Pre-change history renders as "question no longer available" rather than fabricating a snapshot. Do not invent data to make the migration look clean.
- **Orphan attempts become queryable** → Any aggregate that assumes a joinable exercise (accuracy stats, progress summary) must tolerate `exercise_id IS NULL`. Audit every join on `exercise_attempts` before shipping D2; a silently-dropped inner join would understate accuracy.
- **`chat_messages.exercise_attempt_id`** → Currently orphaned when attempts cascade away. D2 fixes it incidentally; verify no code assumes an attempt's exercise is always loadable.
- **Alembic ordering vs `standardize-db-schema`** → That change (9/31) converts enums to strings on `ContentItem`, and does not touch `exercises` or `exercise_attempts`, so there is no logical conflict. But both add revisions to a linear history; rebase whichever merges second rather than authoring both heads in parallel.
- **Storage from revisions** → Bounded by content churn, but a lesson regenerated repeatedly during authoring will accumulate revisions. Deduplicate on content hash so re-running generation without a real content change creates no new revision.

## Migration Plan

Three independently shippable stages. Stage 1 stops the bleeding and is worth deploying on its own.

**Stage 1 — stop the loss (small, urgent)**
1. Alembic: `exercise_attempts.exercise_id` → `nullable=True`, FK `ondelete` `CASCADE` → `SET NULL`.
2. Audit and fix every join/aggregate over `exercise_attempts` for null-safety.
3. Deploy. Regeneration now orphans attempts instead of deleting them — history is preserved, though not yet readable.

*Rollback:* restore the FK. Attempts orphaned in the interim would then cascade on the next delete; drop the orphans deliberately rather than leaving the restore to do it silently.

**Stage 2 — stable identity**
4. Add `Exercise.slot_key` (nullable) and `Exercise.objective`; derive `slot_key` in `ExerciseSlot`.
5. Backfill `slot_key` for existing rows from `order_index` within exercise type.
6. Add the `(lesson_id, slot_key)` unique constraint once backfill is verified non-null and non-colliding.
7. Convert `_persist_exercises_step` and `_persist_fill_exercises_step` to upsert; wrap planning in a `@DBOS.step`.

*Rollback:* revert the persistence step to replace-mode. Columns are additive and can stay.

**Stage 3 — readable history**
8. Add `exercise_revisions`; create a revision on content change, deduplicated by content hash.
9. Add `exercise_attempts.exercise_revision_id`; populate on new attempts.
10. Learner/admin surfaces render the snapshot when the live exercise is gone.

**Frontend (independent of all three)**
11. Regenerate confirmation on lesson-row and bulk paths.

## Open Questions

- **Does `is_correct` stay meaningful across a slot's revisions?** Grading happens at submission and is stored, so the value is historically accurate. But accuracy stats that aggregate a slot across revisions mix answers to different questions. Decide whether summary stats group by slot or by revision — this changes what the Progress page reports.
- **Should a *revision* be created on regeneration when content is unchanged?** Dedup by content hash says no. Confirm that regeneration genuinely produces byte-identical output often enough for this to matter, otherwise the hash is dead weight.
- **What does the learner see for an orphaned attempt?** Hiding it understates their history; showing "question no longer available" is honest but bare. Needs a product call, and it gates Stage 3's UI work only — not the data fix.
- **Should `fill-gaps` create revisions?** It appends rather than replaces (`generation_workflow.py:525`), so it may not touch existing slots at all. Confirm before assuming symmetry with the generate path.
