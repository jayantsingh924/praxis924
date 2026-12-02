# 0010. An exercise has two identities: `Exercise.id` is the row, `slot_key` is the exercise

**Status:** Accepted
**Date:** 2026-07-18
**Origin:** `preserve-exercise-attempts-on-regeneration` (Stage 2), design decision D7

## Context

Lesson regeneration used to replace a lesson's exercises wholesale:
`_persist_exercises_step` issued `DELETE FROM exercises WHERE lesson_id = ?` and re-inserted
with fresh UUIDs. `ExerciseAttempt.exercise_id` was `ON DELETE CASCADE` and `NOT NULL`, so
every regeneration silently destroyed every learner's attempt history for that lesson.

Stage 1 stopped the destruction (`SET NULL` + nullable), but only by orphaning: history
survived without being attached to anything. Answering "did this learner already try this
question?" still required an identity that outlives a regeneration — and a UUID minted at
insert time can never be one, because regeneration mints a new one every run.

The obvious repair — "just don't delete, match on question text" — fails the moment the LLM
rewords a question, which is the normal case. Identity had to come from something the
generator controls deterministically, not from generated content.

## Decision

**1. `Exercise.id` (UUID) is the relational identity.** Foreign keys, joins, row addressing.
Nothing else. It answers *which row*, never *which exercise*.

**2. `slot_key` is the business identity.** Format `<type>.<variant>.<ordinal>`
(`mcq.std.03`), unique per `(lesson_id, slot_key)`. It answers "is this the same exercise as
before", and it is what any human-facing correlation must key on. A future feature that says
"the learner keeps getting slot 3 wrong" keys on `slot_key`; keying it on `Exercise.id` is the
bug returning under a new name.

**3. The two were deliberately not merged.** `slot_key` is not the primary key because it is
scoped to a lesson and is meaningless outside one; the UUID is not the business identity
because it is minted per insert. Collapsing them either way reintroduces the coupling this ADR
exists to break.

**4. `ExerciseAttempt` keeps its UUID FK and does not gain a `slot_key` column.** Stage 1
already guarantees the row survives regardless, so a second identity column on attempts would
be a second thing to keep in sync for no gain.

**5. `slot_key` derives only from plan shape, never from LLM output.** The ordinal is a
position within exercise type, a pure function of `target_count` and the capability list. The
variant segment is the constant `"std"` — reserved for future kinds (`coding.easy.00`) and
specifically *not* difficulty, because difficulty comes from LLM-extracted metadata and would
re-key rows whenever the model phrased things differently.

**6. Therefore `target_count` and the capability list are a contract, not tuning knobs.**
`test_exercise_identity_contract.py` pins both — including at the workflow call sites, by
reading the source, because the planner's own default (5) differs from what the call sites
pass (10). Every failure message says the same thing: *identity contract changed, a migration
strategy is required*.

**7. `NULL slot_key` means "authored outside the generation plan".** Postgres `UNIQUE` ignores
NULLs, so admin-authored exercises coexist freely and are invisible to regeneration — it never
updates, deletes, or counts them.

**8. Planning happens inside a checkpointed DBOS step.** The plan comes from an LLM call, so a
crash-recovery replay could legitimately produce a *different* plan — which, once slot keys are
identity, would remap learner history onto the wrong slots. Checkpointing pins the plan to the
run. This is why `_plan_exercises_step` exists rather than planning in the workflow body.

**9. Three concepts, permanently separate.** Decision 1 splits *identity* from *row*; a third
concept hides behind both and must not be folded back in:

| Concept | Column | Answers | May change when |
| --- | --- | --- | --- |
| Business identity | `slot_key` | "is this the same exercise as before?" | never, without a migration |
| Logical plan position | (planner only, not persisted) | "which slot of the plan is this?" | the plan shape changes |
| Presentation order | `order_index` | "where does this appear in the lesson?" | an admin reorders, freely |

These **coincide for a freshly generated lesson** — slot 3 is `mcq.std.03` at `order_index` 3 —
which is exactly what makes conflating them look correct in testing. It is not: an admin reorder
moves presentation order while identity holds still, and a lesson carrying exercises from before
Stage 2 has neither aligned.

*Historical note, so the coupling is not mistaken for a rule:* the backfill migration
(`f6c3d0e2b4a5`) derived slot keys **from** `order_index` for pre-Stage-2 rows, because nothing
better existed to key them by. That was a one-time, migration-only coupling, now frozen into
those rows' keys. It is not an invariant and must not be re-created — new code derives
`slot_key` from plan shape and `order_index` from presentation, independently.

## Alternatives considered

**Match on question text.** Rejected: the LLM rewords questions on virtually every run, which is
the normal case, not the edge case. Identity would dissolve exactly when it was needed.

**Make `slot_key` the primary key.** Rejected: it is scoped to a lesson and meaningless outside
one, and every existing FK would have to become composite.

**Put difficulty in the variant segment** (`mcq.beginner.03`). Rejected: difficulty comes from
LLM-extracted metadata, so a model that phrased a lesson as "intermediate" one run and
"beginner" the next would re-key every exercise in it. An identity key must never depend on LLM
output — hence the constant `"std"`.

**Give `ExerciseAttempt` a `slot_key` column.** Rejected: Stage 1 already guarantees the attempt
row survives, so this is a second identity to keep in sync for no gain.

**Keep delete-then-insert and reattach attempts afterwards.** Rejected: it makes every
regeneration a data-repair operation, and any interruption between the delete and the reattach
loses the mapping permanently.

**Diff-and-patch instead of upsert** (compute added/removed/changed, apply). Rejected: it needs
the same stable key to compute the diff against, so it is the upsert plus extra machinery.

## Consequences

* Regeneration is an upsert. Exercise rows, and the attempts pointing at them, survive it.
* A slot whose generation fails keeps its previous exercise. A failed run can no longer leave a
  lesson one exercise short, and placeholder junk from a quota outage can never overwrite a
  good exercise — the filter that once guarded only fill-gaps now guards every path.
* Fill-gaps detects gaps by slot key, not by per-type counts. A gap is a planned key with no
  row.
* Admin reordering changes `order_index` and never `slot_key`: reordering is curation, not
  identity.
* Changing `target_count` or the capability order is now a migration, not an edit. That is the
  intended cost.
* An attempt can end up attached to a semantically different question if the LLM rewrites a
  slot substantially. Unavoidable while objectives are LLM-generated; Stage 3's revision
  snapshots make the *record* correct even when the "same exercise" grouping is approximate.
* Backfilled keys have no ground truth — existing rows were keyed by `order_index` within type.
  This is an assignment, not a recovery, and it is why the backfill migration verifies itself
  (raising on any NULL or duplicate) instead of letting the constraint fail opaquely later.

## Amendment 1 (2026-08-06) — the mutation point moved to publish

Draft-first generation ("AI can never overwrite published work. AI only proposes changes.
Authors publish them.") means generation no longer writes live content on a **published**
lesson at all — it lands in a `LessonRevision` draft, and the live rows change only when an
author **publishes** the draft, or **restores** a revision.

The decision above is unchanged: `slot_key` is still the business identity and persistence is
still an upsert on `(lesson_id, slot_key)`. What moved is *where the guarantee is observed*.
The contract tests that asserted "regenerate a published lesson, attempts survive" were
correct to fail — they were watching a boundary that no longer mutates anything. They now
assert the same guarantee at the two paths that can change what a learner sees:

* `publish_draft` — exercise primary keys are preserved, so attempts stay attached.
* `restore_revision` — same, and it snapshots before restoring so the restore is itself undoable.

Regeneration on an **unpublished** lesson still writes through (no audience, no ceremony), and
the original tests cover that path with a `draft` fixture. Proof lives in
`backend/app/tests/test_draft_first_learner_safety.py`.

The rule for new code is therefore stricter than before: any path that writes lesson content
must (a) `snapshot_lesson` before overwriting, and (b) route through `save_draft` when the
lesson is published.

**Regression requirement — read this before "simplifying" the pipeline:**

> **Removing draft-first from the generation pipeline MUST fail the Flow A tests.**

If someone deletes the `lesson_is_published(...)` branch in `_persist_sections_step` /
`_persist_exercises_step` on the reasoning that "a draft is an extra hop, just write straight
through", `test_ai_regeneration_of_a_published_lesson_leaves_the_live_lesson_untouched` fails
immediately with `regeneration deleted live learner-facing rows`. That is the test doing its
job, not an obstacle to route around. It drives the **real** persistence steps for exactly this
reason: a test that only exercises `save_draft` would stay green while published content was
being destroyed.

## Reversal condition

This decision is load-bearing for Stage 3 (revisions hang off slot identity) and for anything
that reasons about an exercise across regenerations. It should not be reversed while
regeneration exists in its current form. If exercises ever become immutable — authored once,
never regenerated — the dual identity buys nothing and the UUID alone suffices.

## References

* `openspec/changes/preserve-exercise-attempts-on-regeneration/design.md` — D1, D2, D3, D7
* `backend/app/tests/test_exercise_identity_contract.py` — the pinned contract
* `backend/app/tests/test_exercise_regeneration_regression.py` — `{slot_key: UUID}` stability
* `backend/app/tests/test_draft_first_learner_safety.py` — the same guarantee at publish/restore
  (Amendment 1)
* [ADR 0004](0004-dbos-durable-generation-workflow.md) — why planning must be a step
* [ADR 0002](0002-hybrid-schema-migrations.md) — the expand/contract migration discipline used here
