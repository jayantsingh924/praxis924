## Metadata

**Risk:** P2 to build, **P0 to execute.** The tooling is low-risk; running it against production is the most destructive operation this codebase will ever perform. Build now, execute later, never routinely.

**Phase:** Design and tooling now. Execution gated behind Stage 2 + Stage 3 of `preserve-exercise-attempts-on-regeneration`.

**Owner:** Content Platform

**Requires:** `preserve-exercise-attempts-on-regeneration` Stages 2 and 3 complete. Regenerating a full curriculum before slot identity and revisions exist means generating content under a model that is about to change.

**Blocked by:** Nothing outstanding. The premise gate (task 1.1) was answered by the maintainer on 2026-07-18 — see *Premise* below. Execution remains gated on Stages 2 and 3 landing.

**Blocks:** Nothing. This is deliberately a leaf.

**Deployment:** No migration. Ships as an offline script, never an HTTP endpoint.

## Why

The curriculum on production is demonstrably the output of at least two different generation configurations, not one coherent syllabus. Measured on the dev corpus (2026-07-18): **214 of 427 exercises (50%) are `fill_blank` or `calculation`** — kinds the planner no longer emits at all (`exercise_planner.py:40-42` hardcodes `capabilities` to `mcq` and calls the others "legacy kinds kept in the enum for old rows"). Exercises per lesson average 6 against a current target of 10, ranging 3–10. Production is larger (150 lessons, 524 exercises) and has the same shape.

Carrying that forward means every future migration, every quality review, and every learner-facing improvement has to accommodate content nobody would generate today. The intent is a single, deliberate reset to a v2 baseline — and then never again.

## Premise — validated 2026-07-18

Production's 22 accounts are **invited beta testers**: friends the maintainer added to test the platform and give feedback. They are students who are expected to keep using it. The maintainer has accepted that their testing progress is destroyed by the migration, on the basis that the replacement curriculum is materially better than what they are losing.

This was confirmed directly by the maintainer on 2026-07-18, after being shown the concrete consequence: that a named account with 18 attempts and a live review schedule would return to zero completions, zero attempts, and no review schedule, while their login and profile stayed intact.

Two things follow and are **not** waived by that confirmation:

- **Notification is still required** (task 5.5). Accepting the loss on testers' behalf is not the same as telling them it is coming. They are real people who will return to an empty profile.
- **This does not generalise.** The confirmation covers this cohort, at this stage, once. It is not standing permission for future resets — see the policy in design D8.

The original concern is retained below, because the data pattern that raised it was real and the same check should be re-run if this change is ever revisited:

- Signups are spread across 11 separate days (2026-07-05 → 2026-07-17), roughly two per day — a pattern that looks organic rather than a batch of invites.
- **36 of 52 exercise attempts (69%) belong to accounts that are not the maintainer's.** One account was active on 2026-07-17.
- 15 learners hold live `review_schedules`, meaning they are mid-way through spaced-repetition cycles that only exist because they completed lessons.
- Someone wrote 6 discussion comments and 2 lesson notes.

All of the above turned out to be explained by word-of-mouth spread among an invited group rather than organic acquisition. Recorded because the signup pattern genuinely did not look like a batch of invites, and anyone re-reading this should know the question was asked and answered rather than assumed.

## What Changes

- A new offline script, `app.scripts.reset_content`, that deletes the curriculum graph in dependency order inside a single transaction.
- **Dry-run is the default.** The script reports what it would delete and what learner data would be destroyed by cascade, and exits. Deleting requires an explicit opt-out of dry-run *plus* a typed confirmation token.
- A mandatory backup gate: the script refuses to run destructively unless it is pointed at a backup taken within a configurable freshness window, and that backup has been restore-tested.
- **BREAKING (data):** executing the reset destroys learner progress, attempts, review schedules, time-spent records, notes, likes, bookmarks, discussion comments, and challenge attempts. This is a consequence of the schema, not an option the script chooses — see design D1.
- A written **Production Content Reset Policy**: destructive content reset is permitted before public launch and forbidden after. Post-launch curriculum change happens through revisions, versioning, and migration only.

## Capabilities

### New Capabilities
- `content-reset`: The scripted reset operation — scope, safety gates, dry-run contract, and the policy governing when a destructive reset is permitted at all.

### Modified Capabilities
None. This adds an operational tool; it changes no existing product behaviour.

## Impact

**New**
- `backend/app/scripts/reset_content.py`
- `docs/ops/content-reset-runbook.md`

**Touched**
- `docs/ops/production-deployment.md` — link the runbook.
- `CLAUDE.md` — record the reset policy alongside the existing "don't nuke prod" section.

**Explicitly NOT touched by the reset**
- `users`, `user_sessions`, auth, roles, settings.
- `taxonomy_entries` — despite living in `models/content.py`, it is a curated classification lookup reseeded from `seed_data/taxonomy.json` on every startup and deliberately decoupled from the Technology/Framework catalog. Deleting it would be pointless (it returns on restart) and signals the wrong intent.

**Operational landmine**
- `SEED_POOL_DIR` (`main.py:79-83`) auto-imports a content pool on **every startup** when set. If it is set in production, a reset is silently undone by the next restart. The script must detect this and refuse to proceed rather than produce a reset that quietly reverts.
