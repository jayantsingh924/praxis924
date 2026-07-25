# Review — LX production migration runbook (read-only)

**Reviewed:** [`lx-prod-migration-runbook.md`](lx-prod-migration-runbook.md) +
[`backend/app/scripts/reparent_canonical_hierarchy.py`](../../backend/app/scripts/reparent_canonical_hierarchy.py)
**Date:** 2026-07-26 · **Reviewer:** Architect/Docs session (parallel stream)

> **Scope boundary — nothing was changed.** This is review evidence only. The runbook, the
> migration script, and the LX stream's files were **not edited**; ownership stays with the LX
> session. Findings are advisory; the operator decides what to act on.

## Verdict

The runbook is well-shaped for a production data operation: the backup step proves a **usable
restore** rather than merely a created dump, the invariance query is deterministic and captured to
a file, and the push-freeze note closes a trap this project has actually been bitten by. Three
findings should be resolved before the window opens — one of them is a stated precondition that is
currently false.

## Critical

### C1 — The "code half already deployed (PR #25)" precondition is not true

Runbook lines 6-7 state the code half is deployed. Verified 2026-07-26:

```
PR #25   state=OPEN   merged=no   mergeStateStatus=UNSTABLE
curl https://praxis924.com/api/v1/content/technologies/python/frameworks  ->  200
```

PR #25 is open (and its CI is not green), so the flat-endpoint removal is **not in production**.
Two consequences:

- §6 line 81 expects `404` from that endpoint. It returns **200** today, so the verification step
  fails and reads as "the migration broke something" when nothing is wrong.
- Sequencing: migrating the data while the pre-PR-#25 code is live means the new hierarchy is
  served by code that still exposes the flat endpoint and the old search breadcrumbs.

*Direction:* make "PR #25 merged **and** deployed" an explicit gate at the top, or re-order the
runbook so the data half follows the code half.

### C2 — "`diff` must be empty" is not a valid invariant on a live system

§4 requires `diff /tmp/lx-before.txt /tmp/lx-after.txt` to be empty. The §2 snapshot counts
`exercise_attempts`, `lesson_progress`, `notifications`, and `chat_messages` — all of which change
from **ordinary learner traffic** while production serves requests. Any learner answering one MCQ
during the window makes the diff non-empty for an entirely legitimate reason.

The second-order risk is worse than the false alarm: an operator who learns to wave off a
non-empty diff as "just traffic" will also wave off a real one. An invariant that breaks under
normal operation is not an invariant.

*Direction:* split the snapshot into **must-be-identical** (`content_items`, `exercises`, `users`)
and **may-only-increase** (attempts, progress, notifications, chat) and assert monotonicity on the
second group — or take the app read-only for the window.

Related: line 47's `GET /learner/state` spot-check expects the "same JSON". Streak and resume are
time-derived, and the projection is exactly what this migration changes, so that response may
legitimately differ. As written it is an unfalsifiable check.

### C3 — The documented rollback does not reverse all writes

The script performs up to three writes per item:

| # | Write | Location |
|---|---|---|
| 1 | `INSERT` a new branch domain | [script:65](../../backend/app/scripts/reparent_canonical_hierarchy.py#L65) |
| 2 | *or* `UPDATE … SET deleted_at = NULL` (restore branch) | [script:74](../../backend/app/scripts/reparent_canonical_hierarchy.py#L74) |
| 3 | `UPDATE … SET parent_domain_id` (re-parent leaf) | [script:75](../../backend/app/scripts/reparent_canonical_hierarchy.py#L75) |

The rollback in §3 (`UPDATE domains SET parent_domain_id = NULL …`) reverses only **#3**. After
rolling back, a `web-development` / `frontend-development` branch that did not previously exist (or
was soft-deleted) is left **live** — and the runbook itself documents that a stray branch row
changes what the Learner Projection shows.

*Direction:* document the full inverse per case (created branch → delete; restored branch →
re-set `deleted_at`), or have the script print the complete rollback set it would need.

## High

### H1 — "Verified backup" covers migration error, not disaster recovery

The dump is written to `~/backups/` on the EC2 box. Per `CLAUDE.md`, the database lives in a Docker
volume on the **single root volume — there is no separate data EBS**, and there are no scheduled
backups. A backup stored on the same volume as the database does not survive instance or volume
loss.

For *this* migration that is arguably acceptable — the change is one row and the inverse is a
single `UPDATE`. But §1 is labelled a hard gate, and "verified backup" reads as broader protection
than it provides.

*Direction:* state which risk the backup covers, and consider copying the dump off-box (S3) before
the first write.

### H2 — `dropdb` runs unguarded against the production instance

§1 line 24 runs `dropdb -U postgres verify_restore` on the **production Postgres**. It is the most
destructive command in the document, it sits inside the safety gate, and it has no confirmation or
guard. A typo here is unrecoverable in a way the rest of the runbook is not.

Related: the comparison this step exists to serve is never actually written down. Line 23 says
*"Compare against the live DB (same query on practiceai)"*, but that query appears nowhere — §2's
query is a different shape (12 keys). The verification of a hard gate should not need to be
reconstructed by hand at 2 a.m.

Also: `~/backups/` is never created (`mkdir -p`), so line 16's redirect fails if the directory is
absent.

## Medium

### M1 — Dry-run and `--commit` are adjacent in one copy-pasteable block

§3 lines 52-53 place the dry run and the applying run on consecutive lines of the same fenced
block. Copying the block executes both. For a production write these should be separated by an
explicit STOP / review-the-dry-run-output gate.

More broadly: apart from §1, no per-step owner-approval checkpoints are marked, and §5/§6 define no
pass/fail criteria — *"spot-check output"* is not a gate. What happens if `validate_curriculum`
fails is undefined.

### M2 — Assertions run *after* the commit

`db.commit()` is at [script:77](../../backend/app/scripts/reparent_canonical_hierarchy.py#L77); the
verification assertions are at [script:87-90](../../backend/app/scripts/reparent_canonical_hierarchy.py#L87).
A failing assertion therefore raises **with the write already applied**, and nothing rolls it back.
The runbook does not tell the operator that a crashed script does not imply an untouched database.

Relatedly, the two entries in `ITEMS` commit independently: FastAPI can succeed and React fail,
leaving a half-migrated state. Re-running is safe (the script is idempotent and no-ops on
already-canonical items), but that is not stated anywhere the operator would look.

### M3 — Silent duplicate-slug collapse

[script:39](../../backend/app/scripts/reparent_canonical_hierarchy.py#L39) builds
`by_slug = {r["slug"]: r for r in rows}` from a query with **no `ORDER BY`** and no uniqueness
assertion. If two domain rows share a slug under one technology — one soft-deleted, one live — the
dict silently keeps whichever row the database returned last, and which one that is, is undefined.

This is not hypothetical: the script's own header documents finding exactly such a soft-deleted
leftover on dev. Duplicate-by-slug is a demonstrated condition in this data.

*Direction:* assert one row per slug, or filter/order explicitly so the choice is deliberate.

### M4 — Safety guards depend on `assert`

Every refusal in the script (`leaf not found`, `soft-deleted`, `D9 violated`, `unexpected parent`)
is a bare `assert`, which Python strips under `-O`. Unlikely to bite in the container as invoked
today, but these assertions **are** the script's entire safety model.

## Positive observations

These are worth keeping as they are:

- **§1 proves restore usability, not just dump existence.** Restoring into a scratch database and
  counting the crown-jewel tables is materially stronger than the common "the dump file is
  non-zero, ship it".
- **The invariance query is deterministic and captured.** Fixed key set, `ORDER BY 1`, `tee` to a
  file, machine-comparable with `diff`. The mechanism is right — C2 is about *which* counters
  belong in an equality assertion, not about the approach.
- **The script refuses unexpected states rather than forcing them**, and prints the rollback
  statement for each leaf as it goes.
- **The soft-deleted-branch hazard is documented where it will be read** — in both the script
  header and the runbook — with the dev incident that produced the knowledge.
- **The push freeze is explicit.** *"Do not … push anything to `main` during the window (a docs
  push redeploys prod)"* directly encodes the 2026-07-18 lesson, including the non-obvious part
  that a **docs-only** push is enough to recreate the containers.
- **Migration is re-parent only** — no slug changes, no content or progress rows touched — which is
  what makes the small rollback surface credible.
