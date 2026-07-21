# Postmortem — V2 Baseline Migration

**Date:** 2026-07-21
**Author:** Jayant Singh (operator), with Claude
**Severity:** Low — no data lost, no rollback, recovered in place
**Status:** Resolved

## Summary

The one-time destructive reset to a clean v2 curriculum baseline ran successfully — 154
learner-owned rows and 1,220 curriculum rows deleted, 22 accounts preserved. Post-reset
verification then found that the **founding-tester badges were never granted**, contradicting a
notification email that had told two testers a badge was waiting. Execution stopped on the failure,
the gap was fixed properly (catalog entry + real grant + self-check + tests), deployed, and the two
badges were granted and verified through both the database and the frontend's own API. Nothing was
lost; no rollback was needed.

## Timeline (UTC, 2026-07-21)

| Time | Event |
| --- | --- |
| ~03:00 | Notification emails sent to 19 human recipients (3 system/test accounts skipped). 19/19 delivered. |
| 03:49 | Fresh pre-reset backup taken, restore-verified, copied off-box, checksum matched. |
| ~03:52 | Fresh dry run: 154 learner-owned + 1,220 curriculum rows. App confirmed idle (0 activity since the notice). Reply round-trip verified. |
| 03:56 | Reset executed with explicit operator GO. Committed in a single transaction. |
| ~03:57 | Post-reset verification: deletion ✅, accounts preserved ✅, **`user_achievements` empty → badge grant FAILED**. Stopped. |
| ~04:14 | Fix committed: catalog entry, real grant, self-check, `--grant-founding-testers` recovery mode, 10 tests. Suite 369 green. |
| ~04:25 | Deployed. |
| 04:32 | Badges granted to the 2 testers. Verified in DB (2 rows) and via `list_achievements` (both `unlocked: True`). |

## Root cause

Tasks 2.11 (add `founding_tester` to the achievement catalog) and 2.13 (grant the badge into
`user_achievements` as part of the reset transaction) were **never implemented**. The reset script
deleted all achievements and then *printed* a reconciliation line — "the founding-tester badge
granted directly" — while the code granted nothing. The comment described intended behaviour the
code did not perform.

This is the same failure class the surrounding project repeatedly caught elsewhere (the
silently-dead scheduled job; the `create_all`/Alembic divergence): **an aspirational statement
standing in for an action that was never wired.** The irony is not lost — the guardrails built for
everyone else's code were exactly what this needed and did not have until after it shipped.

## Why it was caught, not shipped silently

Post-reset verification was treated as mandatory and adversarial, not a formality, and the operator's
standing instruction was "if any verification fails, stop immediately and report before any further
step." So the empty `user_achievements` was surfaced and execution halted, rather than a "success"
being declared over a false state. The lesson generalises: **the value was in verifying the claim
against the database, not in trusting the script's own success message.**

## Recovery (not rollback)

No data was lost — only a grant was missing — so the fix was forward, not a restore:

1. `founding_tester` added to `ACHIEVEMENT_CATALOG`; a test pins that `evaluate_thresholds` never
   emits it (granted, never earned, and un-derivable post-reset since the progress is gone).
2. The reset now performs the real grant inside its transaction, and **self-verifies**: if the
   founding-tester row count ≠ the eligible count, the entire reset raises and rolls back rather
   than committing a half-done state. This specific failure can no longer complete silently.
3. `--grant-founding-testers EMAIL...`: idempotent, self-verifying, grant-only. Needed because the
   reset had already run and post-reset the eligible set cannot be re-derived — the recorded emails
   are passed explicitly.
4. Verified two ways: DB has exactly 2 `founding_tester` rows; the frontend's `list_achievements`
   API (which runs `sync_achievements` first) shows both as `unlocked: True`, which also proves the
   badge survives sync.

## What went well

- Backup was restore-verified and copied off-box before the destructive step — the rollback path
  was real, not assumed.
- The dry run and impact counts were re-measured on the day, not reused from two days earlier.
- The reset itself was correct: right rows deleted, accounts preserved, explicit leaf-to-root
  deletion (attempts no longer cascade after Stage 1/3, so cascade-reliance would have orphaned 154
  rows and reported success).
- The failure was contained, diagnosed, and fixed with tests inside ~35 minutes, with production in
  a safe (empty-content, accounts-intact) state throughout.

## Preventive changes

- **Self-verifying grant in the reset** — the count check that would have caught this before commit.
- **Tests** for the catalog/threshold invariant, the grant, maintainer exclusion, rollback on
  mismatch, dry-run rollback of the grant, and recovery idempotency.
- **`SMTP_FROM_EMAIL` aligned** to the verified sender earlier in the migration, so config matches
  what Gmail actually delivers.

## Lessons

1. **A print is not a grant.** Any reconciliation/verification line must assert against state, not
   narrate an intention. Prefer code that fails when the claimed thing didn't happen.
2. **Verify post-op claims against the source of truth**, and against the *same read path the
   product uses* (here, `list_achievements`) — not just a raw row count.
3. **Destructive scripts need self-checks that abort on a wrong post-state**, so a half-done
   operation rolls back instead of committing.

## Open follow-up

`reset_content.py` remains in the tree and its destructive path is still runnable. It is not an
accident risk today (four explicit flags, and there is no content to delete), but **it becomes a
loaded gun once the v2 curriculum is generated** — a re-run would delete the new content. The spec
already says a destructive reset is permitted "at most once, pre-launch only." Recommended
follow-up: add a permanent kill-switch to the destructive path (the grant-recovery utility and the
audit value are worth keeping) before or alongside curriculum generation. Tracked in the backlog.
