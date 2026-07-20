## 1. Gate — premise (PASSED 2026-07-18)

- [x] 1.1 Identify every one of the 22 production accounts in writing. **Answered by the maintainer, 2026-07-18:** they are friends invited to test the platform and give feedback — students expected to keep using it. Progress loss accepted on the basis that the replacement curriculum is materially better. Confirmed after being shown that a named account with 18 attempts and a live review schedule returns to zero.
- [x] 1.2 If any account could not be positively identified, stop and switch to the unpublish fallback (design D1 option b). **Not triggered** — the fallback stands documented in case this change is ever revisited with a different user population.
- [ ] 1.3 Decide whether new registrations are paused during the reset window. This matters more if signups turn out to be organic — a user who registers mid-reset gets a broken first experience.
- [ ] 1.4 Decide whether `content_issue_reports` are exported before deletion. They are learner-authored feedback about the content being replaced, and are arguably input to v2 authoring rather than garbage.
- [ ] 1.5 Decide whether any of the 150 lessons are worth keeping. A content-pool export before the reset, re-imported after, turns "delete everything" into "keep the good ones" — an editorial call nobody has made.

## 2. Build the script (safe to do before the gate resolves)

- [ ] 2.1 Create `backend/app/scripts/reset_content.py` with dry-run as the no-argument default.
- [ ] 2.2 Implement the impact report: learner-owned counts first (progress, attempts, review schedules, time-spent, notes, likes, bookmarks, discussion comments, challenge attempts), then curriculum counts. Include the number of distinct accounts affected, not only row counts — "12 people" lands differently than "52 rows".
- [ ] 2.3 Implement the two-key gate: destructive flag **and** exact `RESET_PRODUCTION_CONTENT` token. No interactive prompt.
- [ ] 2.4 Implement the backup precondition: refuse unless a backup exists within the freshness window; record the backup identifier and the operator's restore-test attestation in the log.
- [ ] 2.5 Implement the `SEED_POOL_DIR` abort — a reset undone by the next restart is worse than no reset, because it reads as the tool being broken.
- [ ] 2.6 Implement deletion: single transaction, explicit leaf-to-root ordering, per-table counts captured as it goes.
- [ ] 2.7 Implement the preserve list as an explicit allowlist check, not an omission: `users`, `user_sessions`, `taxonomy_entries`.
- [ ] 2.8 Clear `users.roadmap_data` for all users so roadmaps regenerate against v2 rather than rendering dead lesson links.
- [ ] 2.9 Delete activity-derived achievements and re-run `sync_achievements`, so no learner holds a badge unsupported by any surviving record.
- [ ] 2.10 Write the run log: operator, timestamp, per-table counts, backup id, attestation.

## 2b. Tester goodwill — notification + commemorative badge

The maintainer's decision (2026-07-18): every registered user gets an email before the
reset; testers who completed more than 2 lessons get a commemorative "founding tester"
achievement so the reset reads as a thank-you, not a rug-pull.

- [ ] 2.11 Add a `founding_tester` entry to `ACHIEVEMENT_CATALOG` (label/description/icon), documented as manually granted — `evaluate_thresholds` must NOT emit it, because post-reset stats can never re-derive it.
- [x] 2.12 Snapshot eligibility **before any deletion**: distinct users with >2 completed lessons, taken from live pre-reset data, **excluding the maintainer's own/admin accounts** (decided 2026-07-18: Founding Tester is community recognition — internal accounts holding it would pollute both analytics and perception). Store the emails in the run log. (Prod 2026-07-18 snapshot: eligible → `khushirai8110@` 5 lessons, `raibhumika9415@` 4; excluded → maintainer's `jayantsingh924@` 3, `jayantsingh9242@` 3.)
- [ ] 2.13 Grant the badge directly into `user_achievements` for the snapshot set, as part of the reset transaction, and verify the reset's achievement reconciliation (task 2.9) does not strip it.
- [x] 2.14 Draft the notification email: progress will be cleared, accounts/logins unaffected, what v2 brings, and — for badge recipients — that the badge is waiting for them. Send to **all** registered accounts before the waiting period starts (spec: notice precedes destruction).

## 3. Tests

- [ ] 3.1 Dry-run modifies nothing — assert every table count is identical before and after.
- [ ] 3.2 Dry-run predicts the real run — same counts reported and then deleted.
- [ ] 3.3 Flag without token, token without flag, and mistyped token all refuse and delete nothing.
- [ ] 3.4 Missing or stale backup aborts.
- [ ] 3.5 `SEED_POOL_DIR` set aborts.
- [ ] 3.6 Mid-run failure rolls back completely — seed, force a failure, assert the database is unchanged.
- [ ] 3.7 Users survive: seed accounts, reset, assert login works and profile fields are byte-identical.
- [ ] 3.8 `taxonomy_entries` count is unchanged.
- [ ] 3.9 `roadmap_data` is cleared and no deleted lesson id is reachable from any user record.
- [ ] 3.10 A learner holding `sharp_shooter` from destroyed attempts no longer holds it after sync.
- [ ] 3.11 A learner in the eligibility snapshot holds `founding_tester` after the reset, and reconciliation does not remove it.
- [ ] 3.12 `evaluate_thresholds` never emits `founding_tester` regardless of stats.

## 4. Docs and policy

- [ ] 4.1 Write `docs/ops/content-reset-runbook.md`: the full operational sequence, the pre-flight checklist, and the exact commands.
- [ ] 4.2 Link the runbook from `docs/ops/production-deployment.md`.
- [ ] 4.3 Add the Production Content Reset Policy to `CLAUDE.md`'s destructive-operations section — permitted once before public launch, forbidden after.
- [ ] 4.4 State plainly in the runbook that learner progress is destroyed by design, with the reason: the schema cascades from `content_items` and the alternative (orphaned progress rows) is noise, not preservation.

## 5. Execution (gated — do not start until Stages 2 and 3 land)

- [ ] 5.1 Confirm `preserve-exercise-attempts-on-regeneration` Stages 2 and 3 are deployed and observed stable. Generating a v2 curriculum before slot identity and revisions exist means generating under a model about to change.
- [ ] 5.2 Confirm the GROQ model fix has landed — generating a full curriculum against a dead model wastes the entire run.
- [ ] 5.3 Restore a production backup into a scratch environment and run the full reset there first. Never let production be the first real execution.
- [ ] 5.4 Take a fresh production backup. Restore it somewhere and confirm it opens.
- [ ] 5.5 Notify beta testers, stating plainly that testing progress will be reset and accounts will not. Wait the agreed period.
- [ ] 5.6 Run the dry-run against production. Read the learner-impact numbers aloud before proceeding.
- [ ] 5.7 Execute. Capture the log.
- [ ] 5.8 Generate the v2 curriculum. QA each path before publishing.
- [ ] 5.9 Record the reset date in `CLAUDE.md` as the v2 baseline, and note the policy is in force from that date.
- [ ] 5.10 Re-invite beta testers.
