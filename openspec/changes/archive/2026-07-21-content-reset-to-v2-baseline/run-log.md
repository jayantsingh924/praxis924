# V2 Baseline Migration — run log

Written as preparation happens, not afterwards. The reset itself is **not executed**;
everything below is pre-flight. Nothing in this document has deleted anything.

---

## Go / No-Go checklist

| # | Gate | Status |
|---|---|---|
| 1 | Backup created | ✅ `praxis924-pre-v2-20260720T050800Z.dump` (451 KB, custom format) |
| 2 | Backup restore **verified** | ✅ restored into a scratch DB; all 9 checked tables identical |
| 3 | Eligibility snapshot saved | ✅ below — taken **before** any deletion, which is the only time it can be taken |
| 4 | Dry-run matches expectation | ✅ clean pass 2026-07-20 05:40 UTC, after `SEED_POOL_DIR` was unset — see the report below |
| 5 | Rollback plan documented | ✅ backup now off-box, checksum-matched **and restored from the off-box copy** |
| 6 | Maintenance window confirmed | ⬜ not scheduled — this is now the only thing blocking the email, which needs a date in it |
| 7 | Beta testers notified | ⬜ email drafted and reviewed; **48-hour notice period decided**; not sent — waiting on the date |

**Still Not Go — but only two gates remain, and both are scheduling/communication, not technical.** Gates 1–5 are closed.

---

## Dry-run attempt #1, 2026-07-20 05:31 UTC — blocked by preflight (correctly)

The script is written, tested (13 safety tests) and deployed. Running it against production
refused before counting anything:

```
REFUSING TO RUN:
  - SEED_POOL_DIR points at an existing directory (/app/content_pool). The app
    re-imports that pool on every startup, so the reset would be silently undone
    the next time the backend restarts. Unset it first.
```

**This is a real production setting, not a test artifact.** `SEED_POOL_DIR=/app/content_pool` is
in the server's `.env`, and `main.py:80` calls `import_pool()` on every startup when that
directory exists. A reset followed by any backend restart — a deploy, a reboot, an OOM kill —
would repopulate the curriculum, and the operator would see a successful reset followed by a
mysteriously full database.

**Today the practical risk happens to be zero**, because the directory contains exactly one file
(`README.md`) and no lesson content, so the import is a no-op. That is luck, not design: anyone
running the pool export into that path — which is what the path is *for* — arms the trap.

**Resolved 2026-07-20 05:38 UTC** (approved): `.env` backed up to `.env.bak-seedpool-20260720`,
`SEED_POOL_DIR` set to empty, backend recreated. Verified two ways — `printenv SEED_POOL_DIR` is
now empty in the container, and startup logs contain no pool-seeding line at all.

---

## Off-box backup — gate 5 closed

The dump now exists off the instance it protects:

```
local: .../praxis924-backups/praxis924-pre-v2-20260720T050800Z.dump   461,205 bytes
sha256: 49e3280d2195abbab96405c247c2b675715cd7b18ad41bd4c238efe379b56d80   (matches the server byte for byte)
```

**Checksum-matched and restore-verified.** A checksum only proves the transfer; the off-box copy
was additionally restored into a local scratch database and its row counts compared — all 9
tables identical to production. Scratch database dropped afterwards.

Stored **outside the git repository** on purpose: it contains every user's email address and
password hash, and a backup inside a working tree is one `git add -A` away from being published.

---

## Dry-run #2, 2026-07-20 05:40 UTC — clean pass

Full report below. **Production was re-checked immediately afterwards and is unchanged**
(53 attempts, 541 exercises, 150 lessons, 22 users, 29 achievements, 18 roadmaps) — the counts
are real because the same DELETEs ran inside a transaction that was then rolled back.

| | Rows |
|---|---|
| Learner-owned destroyed | **150** across 10 tables |
| Curriculum destroyed | **1,198** across 12 tables |
| Accounts preserved | **22** (plus 93 sessions, 30 taxonomy entries) |
| `users.roadmap_data` cleared | 18 |
| `user_achievements` removed | 29 |

Founding-tester snapshot resolved exactly as intended: **2 eligible** (khushirai8110@ 5 lessons,
raibhumika9415@ 4), **2 excluded** as maintainer accounts — including `jayantsingh924@gmail.com`,
whose role is `user`, which is the case a role-based filter would have got wrong.

Three tables surfaced here that the first hand-written impact report missed entirely:
`lesson_time_spent` (29 learner-owned rows), `discussion_comments` (6), `generation_runs` (98).
That is the argument for the script reporting counts rather than a human enumerating tables.

---

## 1–2. Backup and restore verification

Taken 2026-07-20 05:08 UTC from the live database, before any reset work.

```
/home/ubuntu/backups/praxis924-pre-v2-20260720T050800Z.dump    451 KB
```

Restore-verified rather than assumed — restored into a throwaway `praxis_restore_test`
database on the same server and compared row counts against production:

| Table | Production | Restored |
|---|---|---|
| users | 22 | 22 |
| exercise_attempts | 53 | 53 |
| exercises | 541 | 541 |
| exercise_revisions | 1 | 1 |
| lesson_progress | 15 | 15 |
| content_items | 150 | 150 |
| lesson_sections | 320 | 320 |
| user_achievements | 29 | 29 |
| review_schedules | 15 | 15 |

`diff` of the two count sets: **identical**. Scratch database dropped afterwards.

### ⚠️ The backup is not yet durable

It sits on `/home/ubuntu/backups`, which is on the **same root volume as the database**
(`ec2-server-inventory.md` §4 — there is no separate data EBS). Losing the instance or the
volume loses the database *and* its backup together, which is not a backup.

It is 451 KB, so moving it off-box is trivial — but the dump contains **every user's email
address and password hash**, so where it goes is a data-handling decision, not a convenience
one. It has deliberately not been copied anywhere. **Decide before the reset**, because a
backup that cannot survive the failure it exists for is gate 1 in name only.

---

## 3. Eligibility snapshot (founding-tester badge)

Taken 2026-07-20, **before any deletion** — after the reset these numbers cannot be
reconstructed, which is why this ordering is not negotiable.

Users with **more than 2 completed lessons**:

| Email | Role | Completed | Attempts | Badge |
|---|---|---|---|---|
| khushirai8110@gmail.com | user | 5 | 18 | ✅ grant |
| raibhumika9415@gmail.com | user | 4 | 18 | ✅ grant |
| jayantsingh9242@gmail.com | admin | 3 | 5 | ❌ maintainer |
| jayantsingh924@gmail.com | **user** | 3 | 11 | ❌ maintainer |

**Eligible: 2 people.**

> ⚠️ **Do not implement the maintainer exclusion by role.** `jayantsingh924@gmail.com` has
> role `user`, not `admin` — only the `…9242@` account is an admin. A `WHERE role <> 'admin'`
> filter therefore grants the maintainer a community badge while looking correct. Exclude by
> explicit email list.

---

## Impact report

### Learner-owned data — destroyed

| Data | Rows | People affected |
|---|---|---|
| exercise_attempts | 53 | 5 |
| user_achievements | 29 | **22** |
| review_schedules | 15 | 4 |
| lesson_progress | 15 | 4 |
| lesson_notes | 2 | 2 |
| lesson_likes | 0 | 0 |
| lesson_bookmarks | 0 | 0 |
| challenge_attempts | 0 | 0 |

**Every one of the 22 registered accounts loses something** — achievements reach all of them,
even accounts that never completed a lesson. Framing this as "the 4 active testers" understates
it, and the notification email should go to all 22 (which task 2.14 already says).

### Curriculum — destroyed

| Data | Rows |
|---|---|
| exercises | 541 |
| lesson_sections | 320 |
| content_items | 150 |
| frameworks | 20 |
| technologies | 4 |
| exercise_revisions | 1 |

### Preserved

| Data | Rows |
|---|---|
| users | 22 |
| user_sessions | 93 |

Accounts and logins are untouched. Nobody has to re-register.

### Deletion order matters — attempts no longer cascade

Stage 1 changed `exercise_attempts.exercise_id` from `CASCADE` to `SET NULL`, and Stage 3 did
the same for `exercise_revision_id`. **Deleting exercises will no longer delete attempts** — it
will orphan them. A reset that relies on cascade would leave 53 orphaned attempt rows behind and
report success. `specs/content-reset/spec.md` already requires explicit leaf-to-root deletion
inside one transaction; this is the concrete reason that requirement exists.

---

## Rollback

If the reset goes wrong: restore `praxis924-pre-v2-20260720T050800Z.dump` into a fresh database
and repoint the app. That path is proven — it is exactly what gate 2 exercised.

The open gap is durability, not procedure: see the warning under gate 1. Until the dump exists
somewhere other than the instance being reset, the rollback plan depends on the instance
surviving, which is the one thing a rollback should not assume.

---

## Maintenance window — proposed 2026-07-20

Email sent **2026-07-20** → 48-hour notice → reset **2026-07-22, ~06:00 UTC (11:30 IST)**.

Early-morning UTC is chosen over the 11:16 UTC equivalent for one reason: it is roughly 11:30 in
the morning IST for the maintainer running it, and the middle of the night for nobody in
particular — all 22 accounts are in one timezone, so there is no genuinely quiet hour, and
"operator is awake and unhurried" beats "fewest theoretical users online" when the operator is
about to run something irreversible.

### ⚠️ The backup must be re-taken immediately before the reset

The current dump is from **2026-07-20 05:08 UTC**. By the proposed window it will be **~54 hours
old**, and production has already moved since it was taken (3 attempts and a lesson regeneration
on 2026-07-20 09:56). Restoring it would roll back to Monday morning, not to the moment before
the reset — which is not what "rollback" promises.

**Gate 1 and 2 must therefore be re-run on the day**, not treated as already satisfied:
take a fresh dump, restore-verify it, copy it off-box, checksum it. The evidence recorded below
proves the *procedure* works; it does not stay true about the *data*.

### Numbers as of 2026-07-20 11:16 UTC (these move — re-run the dry run on the day)

| | Rows |
|---|---|
| Learner-owned destroyed | **154** across 10 tables |
| Curriculum destroyed | **1,220** across 12 tables |
| Accounts preserved | 22 (+ 95 sessions, 30 taxonomy entries) |

Up from 150 / 1,198 at the first dry run, because the app was used in between. This is exactly
why the impact an operator approves must be measured on the day, not quoted from a document.

Founding-tester snapshot unchanged: 2 eligible, 2 maintainer accounts excluded by email.

---

## Email deliverability — verified 2026-07-21

Production test send to `singh.ashish146@gmail.com`, variant B, through the real
`send_v2_reset_notification` path (not a simplified template). Received and inspected:

| Check | Result |
|---|---|
| Sender display name | ✅ Praxis924 |
| From address | ✅ `jayantsingh@praxis924.com` |
| Reply-To | ✅ `jayantsingh@praxis924.com` |
| Inbox vs spam | ✅ Inbox |
| DKIM (signed-by) | ✅ praxis924.com |
| SPF (mailed-by) | ✅ praxis924.com |
| TLS | ✅ |
| Subject / HTML | ✅ |

**Gmail rewrites the From header** when it is not a verified send-as alias. The first test
was sent with `SMTP_FROM_EMAIL=no-reply@praxis924.com` and arrived *as*
`jayantsingh@praxis924.com` — Gmail silently substituted the verified alias. That is harmless
here (both are praxis924.com, DKIM/SPF still align) but leaves config and reality disagreeing.

**Resolved:** `SMTP_FROM_EMAIL` changed to `jayantsingh@praxis924.com` in the production `.env`
(backup `.env.bak-fromemail-20260721`), backend recreated, re-tested. Config now matches what is
delivered, so no one later has to reconcile "the code says no-reply but the email says jayant".

The reset script's own SMTP-not-configured guard remains the backstop: if this value is ever
blanked, the sender refuses rather than logging-and-claiming-success.

---

## Notification sent — 2026-07-21 (gate 7 closed)

Bulk notice sent via `app.scripts.send_v2_notification --execute`. **19/19 delivered, 0 failed.**

| | |
|---|---|
| Total accounts | 22 |
| Human recipients | 19 |
| Skipped system/test | 3 (`admin@practiceai.com`, `ws-e2e-*@example.com`) |
| Variant A | 17 |
| Variant B | 2 (`khushirai8110@`, `raibhumika9415@`) |
| Successful | 19 |
| Failed | 0 |
| Ledger | `/app/uploads/v2_notification_sent.json` — 19 recorded; a re-run reports `pending: 0` |

Deliverability was verified before the send (inbox landing, DKIM/SPF aligned to praxis924.com,
TLS, correct From/Reply-To, and a completed reply round-trip proving `jayantsingh@praxis924.com`
is a real receiving mailbox, not just a send-as alias).

**48-hour notice runs to 2026-07-22 ~06:00 UTC / 11:30 IST** — the proposed maintenance window.

### Every gate 1-7 is now closed — EXCEPT the numbers are stale on purpose

Backup, restore, eligibility snapshot, dry run and impact counts were all measured on 2026-07-20.
Production has been used since (the notification test sends alone touched nothing, but the app is
live). **None of that evidence may be reused on the day.** The maintenance-day sequence re-runs
all of it from scratch:

1. Fresh `pg_dump`, restore-verified, copied off-box, checksummed.
2. Fresh eligibility snapshot (before any deletion).
3. Fresh dry run — the impact counts an operator approves must be measured that day.
4. Final Go/No-Go.
5. Reset — only on explicit approval.

A backup or a row count from two days earlier is evidence about a database that no longer exists.

---

## Reset executed — 2026-07-21 03:56 UTC

Operator: Jayant Singh. Explicit GO after: fresh backup (restore-verified, off-box,
checksummed), fresh dry run, app confirmed idle (0 activity since the notice), reply
round-trip verified. Single transaction, committed.

| | |
|---|---|
| Learner-owned rows deleted | 154 |
| Curriculum rows deleted | 1,220 |
| Accounts preserved | 22 users + 95 sessions + 30 taxonomy |
| Content after | 0 lessons / 0 exercises / 0 attempts / 0 progress |
| App health after | ✅ containers healthy, schema head `c9f6a3b5d8e2`, public surfaces 200 |
| Rollback source | `pre-reset-20260721T034911Z.dump` (off-box, sha256 `796429a5…`) |

## ⚠️ Post-reset verification FAILED, then recovered

**The reset ran with a real defect: the founding-tester badge was never granted.** The script
deleted `user_achievements` and printed "the founding-tester badge granted directly" — but that
line was a `print`, not a grant. Post-reset `user_achievements` was empty, so the two testers had
no badge, contradicting the email that told them one was waiting. Caught by post-reset
verification (this is why the verification is not optional); execution stopped before any further
step, per the operator's standing instruction.

Root cause: tasks 2.11 (catalog entry) and 2.13 (the actual grant) were never implemented — the
reconciliation text described behaviour the code did not perform. Exactly the aspirational-comment
failure class this change repeatedly guarded against elsewhere.

**Recovery (not a rollback — no data was lost, only a grant was missing):**

1. Added `founding_tester` to `ACHIEVEMENT_CATALOG`; pinned by test that `evaluate_thresholds`
   never emits it (granted, never earned).
2. Implemented the real grant in the reset flow, inside the transaction, with a self-check that
   rolls back the entire reset if the grant count ≠ eligible count. So this specific failure can
   no longer complete silently.
3. Added `--grant-founding-testers EMAIL...`: idempotent, self-verifying, grant-only. Needed
   because the reset already ran and post-reset the eligible set cannot be re-derived
   (`lesson_progress` is gone) — the recorded emails are passed explicitly.
4. 10 new tests; full suite 369 green. Deployed.
5. Granted to `khushirai8110@` and `raibhumika9415@`.

**Verified two ways:**
- DB: exactly 2 `founding_tester` rows, timestamped 2026-07-21 04:32 UTC.
- The API the frontend reads (`list_achievements`, which runs `sync_achievements` first): both
  users show **Founding Tester → unlocked: True**. This also proves the badge survives sync — it
  is add-only for keys not in `evaluate_thresholds`, so a manual grant is never stripped.

**Status: RECOVERED.** Reset succeeded, no data lost, both promised badges now held and visible.
