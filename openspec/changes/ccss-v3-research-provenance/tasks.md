## 0. Baseline — measure before changing the format

- [ ] 0.1 Record every scope's current content hash per lesson (6 scopes, 152 lessons) to a file.
  Task 6.1 diffs against this to prove no lesson's sync state moved. Without the artefact, "nothing
  diverged" is a claim rather than a measurement.
- [ ] 0.2 Record today's sync status verbatim: `147 in_sync · 0 pool_ahead · 0 db_ahead ·
  5 diverged`, the 5 being `javascript/javascript-fundamentals`. Those 5 are **out of scope** and
  must still be exactly 5 at the end — if the number moves, this change did it.
- [ ] 0.3 Record the provenance baseline: **15 lessons with `method = research` citations** and
  **16 open `LessonRevision` drafts**. These are the round-trip subjects and the draft-visibility
  subjects respectively.
- [ ] 0.4 Confirm the round-trip target: pick one research-grounded PUBLISHED lesson whose live
  sections (not a draft) are research-grounded. If none exists, that is itself the finding — every
  research result currently sits in drafts, and 7.x must publish one deliberately as part of the
  test rather than pretending the state already exists.

## 1. Serialize provenance (D1)

- [ ] 1.1 Extend `content_serialization.serialize_db_lesson` to emit a `research` block: `mode`,
  `pack` (`name`, `kind`, `pinned_version`, `license`, `trust_tier`, `source_url`, `chunk_count`),
  and `citations` (`order_index`, `source_name`, `snippet`, `score`, `composite_rank`, `method`).
- [ ] 1.2 Do **NOT** export `chunk_id` or `data_source_id` — they are UUIDs of rows that will not
  exist in the target database, and a remapped id would point a citation at unrelated evidence.
- [ ] 1.3 Keep `score` (raw cosine) and `composite_rank` (trust-weighted blend) as **separate**
  fields. Collapsing them destroys the interpretability the Phase 1 citation contract protects.
- [ ] 1.4 Do not export pack chunk text beyond the snippets already on the citations.
- [ ] 1.5 Assert a standard lesson serializes with `mode = "standard"` and an empty citation list —
  not with the block omitted, which would be indistinguishable from unknown.

## 2. Schema v3 + import (D3, D4)

- [ ] 2.1 Bump `manifest.schema_version` to 3 on write; keep reading v2.
- [ ] 2.2 Record the mode explicitly in the database (design open question: leaning a nullable
  `ContentItem.research_mode`, `NULL` = unknown). New column ⇒ guarded migration +
  `server_default` on the model, per the hybrid-schema rule.
- [ ] 2.3 Import citations in `import_content_pool` as an idempotent upsert keyed on
  `(lesson_id, order_index)`, with `chunk_id` / `data_source_id` NULL.
- [ ] 2.4 Assert **exercises are untouched** by provenance import: no row created, deleted or
  re-keyed, `slot_key` values unchanged, `exercise_attempts` still attached. Provenance must not be
  able to damage exercise identity.
- [ ] 2.5 Assert BOTH schema directions: a v2 file into a v3 reader ⇒ provenance `unknown`; a v3
  file into a v2-shaped read ⇒ the extra key is ignored and content still imports. One direction
  tested is how an asymmetry ships.
- [ ] 2.6 Assert repeated import converges (same rows twice) and that changed citations converge on
  the pool's version.

## 3. Provenance hashing and verification (D2, D5)

- [ ] 3.1 Add a provenance hash. **`canonical_lesson_hash` stays byte-identical in behaviour** —
  same fields, same output for the same content.
- [ ] 3.2 Extend `verify_scope` to compare provenance separately and return
  `provenance_verified` + `provenance_mismatches`.
- [ ] 3.3 A sync whose content verifies but whose provenance does not returns 200 and **names the
  mismatch**. Silence here would reproduce the original bug in a new place.
- [ ] 3.4 Assert re-running research over unchanged prose leaves the content hash and sync state
  unchanged, while the provenance comparison reports the difference. This is the case that
  justifies D2 — verify it rather than assuming it.
- [ ] 3.5 Surface provenance verification in the sync UI so a mismatch is visible, not just present
  in a JSON response.

## 4. Report unknown correctly (D3)

- [ ] 4.1 `GET /admin/content/{id}/provenance` gains `unknown` alongside `research` / `standard`.
  It must stop deriving mode purely from "has research citations" once a lesson can arrive from a
  file that never carried the answer.
- [ ] 4.2 The Grounding panel gains a **third branch**: "grounding not recorded". It currently has
  two, and an `unknown` lesson rendering as "generated from the lesson seed" is exactly the false
  assertion this change exists to remove.
- [ ] 4.3 Distinguish "research ran but retrieved nothing" from "research never applied" — both
  have zero citations and they are not the same fact.
- [ ] 4.4 Assert the badge, the panel and the API agree in all three states.

## 5. Publish-then-push visibility (priority 2)

- [ ] 5.1 Mark lessons with open AI drafts wherever a push is selected, stating that draft content
  will NOT be exported.
- [ ] 5.2 Assert draft content is genuinely excluded: a lesson with research-grounded content in an
  unpublished draft, pushed, puts **live** content in the pool and leaves the live rows unchanged.
- [ ] 5.3 Document the workflow in one place: **Generate → review draft → Publish → Push → commit →
  deploy → Pull**. It is already the behaviour; it has never been written down.

## 6. Contract verification — assert, do not assume

- [ ] 6.1 **No lesson's content hash moved** (diff against 0.1) and **no lesson changed sync state**.
  Run before trusting anything else in this change: adding a JSON key that silently re-hashed 152
  lessons would be a fleet-wide false alarm.
- [ ] 6.2 The 5 `javascript/javascript-fundamentals` divergences are still exactly 5, unchanged.
- [ ] 6.3 Exercise identity contract intact: `slot_key`, `target_count = 10`, the capability list,
  the `(lesson_id, slot_key)` UPSERT.
- [ ] 6.4 Draft-first intact: nothing in this change writes live sections.
- [ ] 6.5 Re-run the research suites (Phase 1, Phase 2, admin-research-control) and record counts.
  This change touches the serializer that the provenance endpoint feeds, so those suites are the
  regression net.
- [ ] 6.6 Zero provider spend: assert no research or LLM call happens anywhere in this change's
  tests. Nothing here needs to generate content.

## 7. Acceptance — the owner's round-trip test

- [ ] 7.1 Publish a research-grounded draft so live content is genuinely research-grounded (per 0.4
  this may not exist yet, and inventing it would invalidate the test).
- [ ] 7.2 Push its scope; inspect the `git diff` and **quote the emitted `research` block**.
- [ ] 7.3 Import that pool into a **FRESH, EMPTY database** — not a re-import into the same one,
  which would pass while proving nothing about self-containment.
- [ ] 7.4 In the fresh database assert: `mode = research`, citations present with their snippets and
  both score fields, pack version/licence/trust tier available, and `chunk_id` NULL.
- [ ] 7.5 Assert the **badge is visible in a real browser** against the fresh database, because the
  badge is what a person actually reads.
- [ ] 7.6 Report each of the audit's six questions as answered/unchanged, and state plainly whether
  anything was lost in the round trip. A single lost field is a failure of this change's purpose.

## 8. Production content policy (priority 4, D6)

- [ ] 8.1 State the rule in the docs: **Git/CCSS is the deployable source of truth; production
  edits are temporary until promoted.**
- [ ] 8.2 Make production drift explicit in the console: `db_ahead` in production must say "this
  exists only here and a Pull will overwrite it", not merely appear in a list.
- [ ] 8.3 Add promotion as a **downloadable artefact**, not a pool-file write: the production
  checkout is `git reset --hard` on every deploy, so a written file would be destroyed and would
  give a false sense of having saved the work.
- [ ] 8.4 Keep `can_push: false` in production and make the refusal explain why.
- [ ] 8.5 Amend **ADR 0015 and ADR 0016** — they currently describe v2 as current and say nothing
  about provenance. Leaving them stale is how the next reader concludes provenance was never meant
  to travel.

## 9. Quarantine the Markdown pool (priority 3, D7)

- [ ] 9.1 **Prove no dependants first.** `content_sync` imports `pool_service.default_pool_dir`, so
  the module cannot simply be deleted — establish that only the admin buttons and `SEED_POOL_DIR`
  use `import_pool` / `export_pool`.
- [ ] 9.2 Remove the admin Export/Import-pool actions and their endpoints (or gate them behind an
  explicit legacy flag, default off).
- [ ] 9.3 Fix `SEED_POOL_DIR`: point it at `import_content_pool`, or refuse the configuration with
  an explanation. As it stands a configured seed would import **0 lessons from a v2 pool while
  appearing to succeed** — worse than either working or failing.
- [ ] 9.4 Assert the lossy importer can no longer create `slot_key = NULL` exercises through any
  routine path.
- [ ] 9.5 Mark `openspec/specs/content-pool/` and ADR 0005 as historical rather than current.

## 10. Docs and hand-off

- [ ] 10.1 `CLAUDE.md`: provenance travels in CCSS v3; it is verified but NOT in the content hash and
  why; absent provenance means unknown, never standard; publish-then-push; the Markdown pool is
  quarantined.
- [ ] 10.2 `docs/project-plan.md`: close the pipeline-audit finding with the measured outcome.
- [ ] 10.3 Record what did NOT change (content hashes, the 5 JS divergences, generation behaviour) so
  the next person does not re-derive it.
- [ ] 10.4 Note the verification posture: pytest is CI-pending in this environment; assertions run
  against the real modules.
