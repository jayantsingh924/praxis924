## Context

The reset was originally framed as "preserve users, reset content". The schema does not permit that separation. **17 foreign keys reference `content_items`, and 16 of them are `ON DELETE CASCADE`:**

| Table | Model | What dies |
|---|---|---|
| `lesson_progress` | `progress.py:22` | every completion record |
| `exercise_attempts` | `progress.py:50` | every attempt (via `lesson_id`) |
| `review_schedules` | `progress.py:66` | live spaced-repetition state |
| `lesson_time_spent` | `activity.py:44` | time-on-lesson analytics |
| `lesson_notes`, `lesson_likes`, `lesson_bookmarks`, `discussion_comments`, `content_issue_reports` | `engagement.py` | learner-authored content |
| `lesson_challenges`, `challenge_attempts` | `challenge.py` | challenge history |
| `lesson_sections`, `exercises`, `generation_runs`, `lesson_review_runs`, `lesson_citations` | `content.py` | the content graph itself |

Only `chat_sessions.lesson_id` (`chat.py:38`) is `SET NULL`.

There is a sharp irony here worth stating plainly: `preserve-exercise-attempts-on-regeneration` Stage 1 shipped specifically so that regenerating a lesson cannot destroy attempts. It closed the `exercise_id` door. A content reset walks through the `lesson_id` door instead and destroys them anyway. Stage 1 does not protect against this and was never intended to.

Production as of 2026-07-18: 4 technologies, 20 frameworks, 150 lessons, 524 exercises, 22 users, 52 attempts, 15 completions, 15 review schedules.

## Goals / Non-Goals

**Goals:**
- Make the destruction *visible and deliberate* before it happens, never discovered afterwards.
- Make the operation repeatable and reviewable — identical process in dev and prod.
- Make accidental execution effectively impossible.
- Write down, once, when a destructive content reset is permitted at all.

**Non-Goals:**
- Preserving learner progress across the reset. That is not achievable by deleting content (see D1) and pretending otherwise would produce a tool that lies about what it does.
- Generating the v2 curriculum. That is a separate authoring effort after this runs.
- Any change to how content is created, published, or versioned.
- Exposing reset over HTTP. It is an offline script, run by a human with shell access, deliberately.

## Decisions

### D1: The cascade is accepted, not worked around

Three options were considered:

**(a) Extend the Stage 1 pattern — make `lesson_id` `SET NULL` on the progress tables too.** Attempts, completions and review schedules would survive as orphans. Rejected: an orphaned `lesson_progress` row asserts "this learner completed lesson X" where X no longer exists — it is not preserved history, it is noise that inflates every completion metric forever. Attempts are a partial exception once Stage 3 revisions land (the snapshot makes them independently readable), but preserving attempts while completions and schedules die is a worse, more confusing outcome than a clean break.

**(b) Unpublish instead of delete.** Set every current lesson to `draft`, generate v2 alongside, leave the old graph intact. Nothing is destroyed; learners see only the new curriculum. Genuinely the safest option and it should be reconsidered if the premise in the proposal fails to validate. Rejected as the primary path because it permanently doubles the content graph, leaves 150 stale lessons inside every admin list, export, search index and quality report, and defers rather than resolves the legacy-content problem. It is recorded as the fallback, not discarded.

**(c) Accept the cascade, state it loudly, get consent first.** Chosen. The reset destroys learner data; the tool's job is to make that impossible to do by accident or in ignorance, not to soften it.

The dry-run report therefore leads with learner-data counts, not content counts. What is being destroyed that belongs to a person matters more than how many rows of generated markdown are going away.

### D2: Dry-run is the default; destruction requires two independent keys

Running the script with no arguments reports and exits. Destroying requires **both** an explicit flag and a typed confirmation token (`RESET_PRODUCTION_CONTENT`) that cannot be supplied by a mistyped flag or a shell-history recall of a similar command. Neither alone is sufficient.

Rejected: an interactive y/N prompt. It cannot be reviewed in a runbook, and it trains people to type "y" quickly.

### D3: The backup gate is a precondition, not a reminder

The script verifies a recent backup exists before proceeding, and refuses otherwise. A runbook step that says "take a backup first" is skipped under time pressure by exactly the person most likely to need it.

A backup that has never been restore-tested is a hypothesis, not a rollback. Restore-testing is a checklist item on the operator, not something the script can verify — so the script records the operator's attestation into its log rather than pretending to check it.

### D4: The script refuses to run when `SEED_POOL_DIR` is set

`main.py:79-83` imports a content pool on every startup when `SEED_POOL_DIR` points at a directory. A reset performed while that is set is undone by the next container restart — and the operator would reasonably conclude the reset "didn't work" rather than that it was reverted. The script detects the setting and aborts with an explanation.

### D5: Single transaction, dependency order

The whole delete runs in one transaction. A reset that fails halfway leaves a curriculum with dangling halves — worse than either outcome. Deletion is ordered leaf-to-root anyway rather than relying solely on cascade, so the row counts the script reports are the row counts it actually deleted.

### D6: `taxonomy_entries` is preserved

It lives in `models/content.py` but is not content: it is a curated classification lookup, seeded from `seed_data/taxonomy.json` on every startup (`main.py:73-74`), with a self-referential parent hierarchy deliberately decoupled from the Technology/Framework catalog. Deleting it is both pointless (it returns on restart) and wrong in intent.

### D7: User-side state that survives the cascade must be reconciled, not left dangling

"Preserve the user, delete the content" is not clean on the user side either. Two things hang off `users` with no FK to content at all, so they survive a reset in a state that contradicts reality:

- **`user_achievements`** (`achievement.py:20`) references only `users.id`. Badges earned from activity — `sharp_shooter` requires ≥80% accuracy over ≥5 attempts — survive while the attempts that earned them are destroyed. A learner would see a badge for work the system no longer believes happened.
- **`users.roadmap_data`** (`user.py:28`) is a JSON blob containing `lesson_id` references (`roadmap.py:203`). Every learner's roadmap would point at deleted lessons.

Both must be handled explicitly by the reset:

- Clear `roadmap_data`, so it is regenerated against the v2 curriculum on next visit rather than rendering dead links.
- Delete activity-derived achievements and re-run `sync_achievements`, so badges reflect the post-reset truth. Achievements not derived from content (if any) stay.

Doing neither produces a reset that reports success and leaves users with a visibly broken profile — the worst outcome, because it looks like a bug rather than a decision.

### D9: The milestone and the operation get different names, deliberately

Calling this a "V2 Baseline Migration" rather than a "reset" was considered and **partially** adopted.

"Reset" overstates it: no database is destroyed, no account is removed, nothing is reinstalled. But "migration" understates it in the opposite direction — a migration implies data is carried across, and learner progress is precisely what is *not* carried across. Each name is misleading about a different half of the truth.

Since this entire change exists to make destruction impossible to perform accidentally or in ignorance, the operation keeps language that stays honest about what it does. The split:

- **Product / milestone framing → "V2 Baseline."** Roadmap, changelog, docs, the message to beta testers. This is what the work is *for*, and it is accurate.
- **Operation, tool, and runbook → destructive language.** `reset_content.py`, the `RESET_PRODUCTION_CONTENT` token, and a runbook that says outright that learner progress is destroyed by design.

The person reading a roadmap should see a milestone. The person typing the command at 3 a.m. should see exactly what it costs. Both audiences get an accurate name; neither gets the other's.

### D8: Reset is permitted before public launch and forbidden after

Written down as policy, not left to judgement in the moment:

- **Before public launch:** a destructive content reset is permitted, once, with notice to existing testers.
- **After public launch:** forbidden. Curriculum change happens through revisions, versioning and migration.

The value of this decision is entirely in it being written *before* someone wants to reset for the second time.

## Risks / Trade-offs

- **The premise may be wrong.** If any of the 22 accounts are organic signups, this destroys a real person's progress without consent. → Task 1.1 gates execution on identifying every account in writing. If even one is unidentified, fall back to D1(b) unpublish.
- **Notice given but not received.** An email to beta testers is not consent, and inactive users will not see it. → Notify, then wait a defined period, and accept that some will return to an empty profile. If that is unacceptable, use D1(b).
- **Reset before the generation model is final.** Running this before Stage 2/3 means generating a v2 curriculum under a model that is about to change. → Execution is gated on those stages; the tool can be built now.
- **The script becomes routine.** The single most likely long-term failure is that this becomes a normal way to clean up. → D7 policy, and the script logs every invocation with operator and timestamp so a second run is visible.
- **Dry-run drifts from real run.** If they take different code paths, the report stops predicting the outcome. → Both must execute the identical counting and ordering logic, differing only in whether the transaction commits.
- **A backup exists but is unrestorable.** → Restore-test is a mandatory checklist item with an explicit operator attestation, recorded in the log.

## Migration Plan

There is no schema migration. The operational sequence:

1. Identify all 22 production accounts in writing. **If any cannot be identified, stop and use the unpublish fallback.**
2. Complete Stages 2 and 3 of `preserve-exercise-attempts-on-regeneration`.
3. Build and test the script against a restored copy of production, never against production first.
4. Take a full production backup. Restore it somewhere and verify it opens.
5. Notify beta testers; wait the agreed period.
6. Run the dry-run against production. Read the learner-data counts out loud.
7. Execute. Capture the log.
8. Generate the v2 curriculum. QA before publishing.
9. Record the reset date in `CLAUDE.md` as the v2 baseline, and the policy as in force from that date.

**Rollback:** restore the backup from step 4. There is no partial rollback and no undo — which is why steps 1 and 4 are not optional.

## Open Questions

- **Who are the 22 accounts?** Everything else is downstream of this. It is a product question, not an engineering one.
- **Should the reset preserve `content_issue_reports`?** They are learner-authored feedback about content that is about to cease existing. Arguably worth exporting before deletion as input to v2 authoring, rather than simply destroyed.
- **Should v2 generation be seeded from a content pool export of the best current lessons?** If any of the 150 are genuinely good, exporting them and re-importing after the reset turns "delete everything" into "keep the good 10%". Needs an editorial judgement nobody has made yet.
- **Do we disable new registrations during the window?** The proposal mentions it as optional; it becomes important if signups really are organic, because a user who signs up mid-reset gets a broken first experience.
