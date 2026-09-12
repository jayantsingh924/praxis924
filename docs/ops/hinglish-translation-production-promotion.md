# Runbook — promoting Hinglish translations to production (Path A)

**Status:** prepared and locally rehearsed 2026-08-25 · **NOT YET EXECUTED against production.**
**Owner gate:** do not connect to production until the production operator/environment is
explicitly available. Nothing here may be run speculatively.

> **Path A is a tactical, one-time promotion — not the final content architecture.** The
> canonical fix (translations travelling with `content_pool`) is backlog **0g**, which must NOT
> block this rollout and must NOT be attempted during it.

## What this promotes

**146 lessons** (Python 110, JavaScript Fundamentals 12, React 18, .NET 6) →
**584 section translations + 1433 exercise translations**, all `language='hi'`, `status='published'`.

The 147th published lesson in scope (`RAG Evaluation basics`) has **zero sections/exercises** and
is untranslatable — a pre-existing content gap, not a promotion failure.

## Why the obvious approach is wrong (do not "improve" this)

| Tempting | Why it breaks |
|---|---|
| Match rows by UUID | `import_content_pool` upserts by business key and **mints fresh UUIDs per environment**. Prod's `LessonSection.id` / `Exercise.id` differ from local's. Matching by UUID either FK-fails or silently attaches a translation to the **wrong row**. |
| Compare `source_version` to prod's `ContentItem.version` | `version` is an **environment-local counter** — it increments on every local regeneration. Local v8 and prod v3 can hold byte-identical English. Version comparison reports false "stale" for nearly everything. |
| `pg_restore` / copy the local DB | Would overwrite production users, progress, mastery, attempts and content. **Never.** |

**The correct cross-environment identity is: business key + English content hash.** Every entry
carries `english_sha256`; any drift is skipped and reported, never written.

## Procedure

### 0. Confirm the deployed version (on the box)

```bash
cd "$DEPLOY_PATH"
git rev-parse --short HEAD          # record this in the report
docker compose exec -T backend python -m app.scripts.preflight_translation_promotion
```

Six read-only checks: both translation tables + `source_version`, `users.preferred_language`,
`content_localization` resolution, `correct_option_index` (localized MCQ grading),
promotion scripts importable, Alembic at head. **Any FAIL ⇒ stop.**

### 1. Back up production

`pg_dump` per the existing deployment procedure. **This is the only full backup that exists**
(CLAUDE.md: no scheduled backups). Record its path/size in the report.

### 2. Transfer only the artifact

```bash
scp translations_hi.json <box>:<DEPLOY_PATH>/translations_hi.json
docker compose cp translations_hi.json backend:/tmp/translations_hi.json
```

~2.65 MB. Deliberately **not committed to git** — a second copy of content in the repo is the
drift hazard ADR 0015 forbids (see backlog 0g).

### 3. DRY RUN against production

```bash
docker compose exec -T -w /tmp backend python -m app.scripts.promote_translations \
    /tmp/translations_hi.json
```

Expected on a production whose English matches local:

```
lessons_matched            146
section_insert             584      (or *_already_current on a re-run)
exercise_insert           1433
BLOCKING PROBLEMS            0
```

**STOP if `BLOCKING PROBLEMS` > 0.** Blocking = lesson missing / not published / section or
exercise missing / English drift / answer or question drift. Each is listed with its business
key. Drifted rows are content that must be **re-translated**, never force-published.

### 4. Execute (only after 0–3 are clean)

```bash
docker compose exec -T -w /tmp backend python -m app.scripts.promote_translations \
    /tmp/translations_hi.json --execute
```

One transaction. Aborts and commits nothing if any blocking problem appears, or if the rollback
manifest cannot be written. On success it prints the manifest path and row count.

### 5. Verify production behaviour

1. Count published `hi` rows — expect 584 sections / 1433 exercises.
2. Confirm **zero stale** (`source_version < ContentItem.version`).
3. `GET /content/items/{id}` (Hindi) for one lesson from **each** of Python, JavaScript, React,
   .NET → Hinglish prose returned, code blocks unchanged.
4. `answer` identical EN vs HI; `correct_option_index` present.
5. Submit one quiz answer → grading correct.
6. EN → हिंदी → EN → attempts/progress unchanged.
7. A non-translated lesson still serves English (fallback).
8. Language preference persists across refresh/login.

## Rollback — row-level, no full restore

`--execute` writes `rollback_hi.json` naming **exactly** the rows it touched (insert → delete,
update → prior values). Reverse with:

```bash
docker compose exec -T -w /tmp backend python -m app.scripts.promote_translations \
    --rollback rollback_hi.json            # dry run first
docker compose exec -T -w /tmp backend python -m app.scripts.promote_translations \
    --rollback rollback_hi.json --execute
```

It references only those rows, so unrelated production data cannot be disturbed. The `pg_dump`
remains the last resort, not the first.

**Rehearsed locally 2026-08-25:** deleted one row → dry run showed exactly `section_insert 1` →
executed → manifest named that one row → rollback deleted exactly it → re-promoted → idempotent
re-run reported 0 changes.

## Report template

```
deployed commit          :
preflight                : 6/6 pass
pg_dump                  : <path> <size>
dry run                  : lessons_matched / inserts / updates / blocking
executed                 : rows written
rollback manifest        : <path> <rows>
verification             : 1-8 above, pass/fail each
```
