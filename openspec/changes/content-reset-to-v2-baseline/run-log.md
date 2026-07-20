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
| 4 | Dry-run matches expectation | ⬜ **blocked** — the reset script does not exist yet (tasks 2.1–2.2) |
| 5 | Rollback plan documented | ⚠️ partial — see "Rollback" below; the gap is off-box durability |
| 6 | Maintenance window confirmed | ⬜ not scheduled |
| 7 | Beta testers notified | ⬜ email drafted but not sent (task 2.14) |

**Not Go.** Four gates are open. Gates 1–3 are done and are the ones that had to happen first.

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
