# Content lifecycle audit — the four entry points

**Date:** 2026-08-13 · **Method:** code read + live query against the running local stack
(`practiceai` DB, backend `:8000`). Every number below is measured, not estimated; the commands
are in [§7](#7-how-to-re-run-this-audit).

**Why this exists:** content can enter Praxis by four different doors, and the governance model
([ADR 0016](../decisions/0016-canonical-content-synchronization-system.md), [CCSS contract](ccss-developer-contract.md))
was designed around one of them. This audit answers the same four questions at each door —
*where is it stored, who is source of truth, does research/citation provenance survive, can it
reach production?* — before any code is written to "fix" anything.

---

## 1. Summary of findings

| # | Finding | Severity | Entry points |
|---|---------|----------|--------------|
| F1 | ~~**Live lessons invisible to CCSS.** `/sync/status` enumerated scopes from the **pool directory**, not the DB, so a DB scope with no `manifest.json` was never diffed — not even reported as `db_ahead`.~~ **FIXED 2026-08-13** — see [§1a](#1a-f1-fixed-2026-08-13). | **High** | 2, 3 |
| F2 | **Research provenance does not survive the pool.** The canonical serializer emits no citation, `use_research`, `composite_rank` or `trust_tier` field; the pool contains **zero** provenance keys. 15 research-grounded lessons exist in the DB and all 15 are in the pool — as plain content. | **High** | 2, 4 |
| F3 | **Two incompatible pool formats share the name `content_pool`.** The legacy `/pool/*` endpoints read Markdown + quiz YAML; the real pool is canonical JSON (`schema_version: 2`). `/pool/scan` therefore reports `total_new: 0, frameworks: 0` against a pool holding 152 lessons — which reads as "nothing pending", not as "wrong format". | **High** | 1 |
| F4 | **Generation is not environment-gated.** `CONTENT_AUTHORING_ENV` gates exactly one thing — `/sync/push`. Every generate route works in production, so production can author content it is then forbidden to canonicalise. | **Medium** | 3 |
| F5 | **`import_content_pool` defaults to `status="published"`.** Contract §5 ("sync never publishes") holds only because `apply_pull` passes `status="draft"`; the function's own default publishes. Any other caller silently go-lives content. | **Medium** | 1, 2 |
| F6 | **5 lessons are currently `diverged`** in `javascript/javascript-fundamentals` — both sides changed, `manual_review`, not bulk-selectable. Unresolved divergence is the state that decays into "nobody knows which side is right". | **Medium** | 2 |
| F2b | **The research output is not even in the live rows yet — it sits in 16 open AI drafts.** Found by the parallel `ccss-v3-research-provenance` proposal and verified here: `lesson_revisions` holds **16 rows, all `is_draft = true`, all `reason = 'ai_draft'`**, on 16 distinct lessons — **15 of them the research-grounded ones**. The serializer reads *live* `LessonSection` rows, so sync correctly reports those lessons `in_sync` with pool copies that contain no research at all. **None of the research work is deployable until those drafts are published**, and an admin can push a scope believing research is included when it is not. This makes F2 sharper, not milder: provenance loss is the *second* gap; the first is that the content itself has not landed. | **High** | 4 |
| G7 | ~~**Citations bypassed the draft-first rule.** `_persist_sections_step` / `_persist_exercises_step` checked `lesson_is_published()`; `_ground_source_step` / `_append_citations_step` did not — so on a published lesson a research run left the prose in a draft but wrote citations **live**. Citations are **learner-facing** (`ContentLearnerOut.citations` via the `ContentItem.citations` relationship), so the Sources list started attributing research documentation to prose the learner could not yet read, and `/provenance` flipped to `RESEARCH GROUNDED`.~~ **FIXED 2026-08-13** — see [§1b](#1b-g7-fixed-2026-08-13). | **High** | 4 |
| G8 | ~~**The research refusal was enforced on one door only.** `generate-batch` resolved `research_state_for_framework()` and refused; single-lesson `POST /admin/content/{id}/generate?use_research=true` did not — it returned **202** on a path with no pack, produced a plain standard lesson (0 citations), and left `use_research = true`, i.e. a lesson claiming a grounding it never had.~~ **FIXED 2026-08-13** — see [§1c](#1c-g8-fixed-2026-08-13). | **High** | 4 |
| F7 | **One lesson has research citations but `use_research` is not `true`** (15 vs 14). The two are written by different paths, so the flag is not a reliable index of grounded lessons. | **Low** | 4 |
| F8 | **~46 `e2e-learner-*` technologies** with one lesson each pollute the dev DB. Harmless to sync (no pool scope) but they inflate every catalogue count. | **Low** | — |

### 1a · F1 fixed (2026-08-13)

Change `sync-cover-db-only-content` (reporting only — no apply/publish/serializer/auto-export
change). Reporting now enumerates **pool ∪ DB** (`list_all_scopes`), and DB content whose scope has
no pool manifest reports a fifth state, **`unmanaged`**, distinct from `db_ahead`.

| | before | after |
|---|---|---|
| lessons reported by `/sync/status` | **152** | **352** (the whole live catalogue) |
| the previously-reported 152 | 147 `in_sync` · 5 `diverged` | **unchanged** (147 · 5) |
| `javascript/core` (no pool manifest) | absent from the report | **200 `unmanaged`**, `managed: false` |
| `synced` | false (5 diverged) | false — `unmanaged` now blocks it too |
| `/sync/status` latency | 773 / 805 / 822 ms | 850 / 931 / 944 ms (+~15% for 2.3× the lessons) |
| pool files written | — | none (`git status content_pool/` clean; last DB write predates the deploy) |

`unmanaged` is reported with `recommended_action: sync_to_pool` but `selectable: false`: pushing it
is supported (`_merge_into_pool` creates the scope and writes a full manifest), but first-time
canonicalisation of a whole domain must not be a byproduct of "select all → push". It never implies
deletion — contract §7 forbids deletion in sync, and the UI copy says so.

⚠️ **The 200 is churn, not a stable figure.** All 200 `javascript/core` lessons were created
06:51→08:35 UTC on 2026-08-13 in bursts of 20, all `draft`/`pending`, with duplicate slugs (`-4`,
`-10`) — repeated syllabus generation on the *Javascript Fundamentals* path. This audit's first pass
measured 120 there ~90 minutes earlier. Use the **ratio** (reported vs live), never the absolute.
Those duplicates are their own cleanup item, unrelated to F1's mechanism.

### 1b · G7 fixed (2026-08-13)

**What was wrong.** Draft-first ("AI can never overwrite published work", owner 2026-08-06) was
enforced for sections and exercises but not for citations. On a published lesson, generation put the
prose in a draft and wrote the citations straight to `lesson_citations`. Because the learner lesson
response serializes `citations` through the ORM relationship, the **learner's Sources list** changed
immediately — pointing at documentation that grounded text the learner could not read — and
`/provenance` reported `RESEARCH GROUNDED` for content that was not live. It asserted something false
about published content, which is the same class of defect as F2.

**The fix.** Citations now travel with the content they describe:

- `_ground_source_step` and `_append_citations_step` honour `lesson_is_published()`. On a published
  lesson they propose onto the open draft (`_draft_citations` merges across steps, de-duplicated by
  chunk) and **never clear or rewrite the live Sources list**. Unpublished lessons still write
  through — both directions are asserted.
- `LessonRevision` gains `citations` / `citation_count`. **Nullable on purpose:** `NULL` = "this
  revision recorded no citations" (every pre-G7 row), so a restore leaves live citations alone;
  `[]` = "explicitly none" and does clear them. A `NOT NULL DEFAULT '[]'` would have made restoring
  any historical snapshot silently erase that lesson's sources.
- `snapshot_lesson` captures live citations and `restore_revision` applies them, so restoring old
  prose no longer leaves it under new sources. `publish_draft` gets this for free — it delegates to
  `restore_revision`.
- `/provenance` gains `draft_pending` / `draft_citation_count` / `draft_research_citation_count`.
  Without them the fix reads as a regression ("I ran research and it still says standard") — which is
  precisely the misreading that made writing citations live look correct.

**Verified:** 8 new tests in `test_citations_draft_first.py` (both directions of the conditional,
publish, carry-across-steps, and the NULL-vs-`[]` restore rule) · full suite **1100 passed** ·
migration `d2f6a41c8b73` applied on the live stack, both columns nullable, re-run a clean no-op, and
`create_all` confirmed **not** to have added them (an ALTER is the only path) · the draft-first guard
test now asserts **per step** instead of counting occurrences — the old `== 2` count fired on this
change, i.e. it could not tell "the branch was deleted" from "the branch spread".

⚠️ **The 15 already-affected lessons are NOT retroactively cleaned.** They are in the buggy state
right now: live research citations, non-research live prose, and an open draft holding the research
text. Measured on one of them after the fix: `mode: research`, `research_citation_count: 6`,
`draft_pending: true`, `draft_citation_count: 0` (the draft predates the column, so it is `NULL`).
Two ways out, and it is a content decision, not a code one: **publish those drafts** (the prose
catches up with the citations that already describe it), or **discard them** (and then the live
citations should be cleared, since nothing they describe is live). Publishing a pre-G7 draft is safe
either way — `citations = NULL` makes the citation step a no-op.

### 1c · G8 fixed (2026-08-13)

**Found by the local research smoke test, not by reading code.** Asking the single-lesson endpoint
for research on a framework with no pack returned `202`; the run completed as `generated` with **0
citations** — a plain standard lesson — while `use_research` stayed `true` on the row. The contract
("refuse loudly, never downgrade silently") existed and was enforced on `generate-batch`; the
single-lesson door had no check at all. One enforced door is not a contract.

**The fix**, symmetric with the batch endpoint, plus two orderings that matter:

- `generate_content` resolves `research_state_for_framework()` and raises
  `ResearchUnavailableError` — **before the atomic `generating` claim**. Refusing after it would pin
  the lesson at `generation_status = generating` with no run to clear it (a lesson was found stuck in
  exactly that state during this investigation) and would land after `_persist_research_choice`,
  recording a choice the run never honoured.
- **Only an explicit `use_research=true` is refused.** An omitted flag means "keep the stored
  preference" and fails open, because a pack since disabled or gone stale must not break a re-run —
  research is an enhancement, never a dependency.
- The code carries the resolver's reason (`RESEARCH_NO_PACK` / `RESEARCH_PACK_DISABLED` /
  `RESEARCH_PACK_NOT_READY` / `RESEARCH_PLATFORM_DISABLED` / `RESEARCH_KILL_SWITCH`), never a flat
  one: a client must branch, since `no_pack` points at building a pack while `kill_switch` cannot be
  fixed from the console.

**Verified:** 8 new tests (`test_research_generate_refusal.py`) — one per refusal reason with its
exact code, plus ready-pack → 202, `use_research=false` → 202, omitted-flag → fails open, and a
structural test asserting **both** handlers consult the resolver (the bug was a missing check on a
second entry point, so the guard is per-door). Full suite **1109 passed**. Live after rebuild: the
same request that previously returned 202 now returns **409 `RESEARCH_NO_PACK`** with an actionable
message, and `use_research=false` still returns 202.

**The one-line conclusion:** the governance model is sound and *is* enforced where it is
implemented — but it is enforced over the **pool's** view of the world, and the DB currently holds
a large amount of content the pool has never heard of. The gap is not "sync is wrong", it is
"sync cannot see what it does not already know about".

---

## 2. Entry point 1 — external AI (Claude etc.) → Praxis

**Verdict: correct as analysed — external content is NOT research-grounded — but the import door
itself is broken.**

| Question | Answer |
|----------|--------|
| Where stored? | Wherever the chosen door puts it: `/pool/import` (zip) → DB directly; hand-placed files → `content_pool/` then `/sync/pull` → DB. |
| Source of truth? | Git, **only if** the files land in `content_pool/` in canonical schema v2. A zip import writes the DB and leaves Git untouched → instantly `db_ahead` (or invisible, per F1). |
| Provenance survives? | Nothing to survive. External content has no Praxis citations, and no import path creates any. `/provenance` correctly reports `standard`. |
| Reaches production? | Only via the pool + a human Git commit. A zip import cannot reach production at all. |

**F3 in detail.** These four routes are the legacy DevPedia path and all go through
`services/pool_service.py`:

- `GET /admin/pool/export` — zips **Markdown + quiz YAML**
- `POST /admin/pool/import` — reads a zip, expects `technology.json` / `framework.json` / `*.md`
- `POST /admin/pool/import-dir` — same reader, pointed at `default_pool_dir()` = `content_pool/`
- `GET /admin/pool/scan` — same traversal, drives the admin "pending content" notification

`import_pool` skips every file that is not `*.md`
([pool_service.py:380](../../backend/app/services/pool_service.py#L380)), and `scan_pool_dir` has the
identical filter ([:482](../../backend/app/services/pool_service.py#L482)). The real pool has **30
JSON files and exactly one `.md`** (`content_pool/README.md`), and no `technology.json` /
`framework.json` anywhere. Live proof:

```
GET /admin/pool/scan  →  root: /app/content_pool | exists: true | total_new: 0 | frameworks: 0
GET /admin/sync/status →  in_sync: 147 · diverged: 5   (same directory, 152 lessons)
```

So `/pool/import-dir` against the current pool imports **nothing** and returns all-zero counts, and
the pending-content notification is permanently silent. Both failures look like success.

**For external Claude content, the only correct door today** is: emit canonical schema v2
(`manifest.json` + `lessons.json` + `sections.json` + `exercises.json` + `learning-paths.json`,
lesson keys exactly `slug, title, topic, level, objective, exclusions, order_index`), place it under
`content_pool/<tech>/<domain>/`, then `POST /admin/sync/pull`. CI's content gate
(`app/scripts/ci_content_gate.py`, wired at [ci.yml:62](../../.github/workflows/ci.yml#L62)) will
then validate it: pool import → CCSS round-trip → integrity → course audit.

---

## 3. Entry point 2 — local admin → DB → pool → production

**Verdict: works as designed, and is the only fully-governed path. Two caveats.**

| Question | Answer |
|----------|--------|
| Where stored? | DB first (generation writes the DB), then `content_pool/` files on `/sync/push`. |
| Source of truth? | Git, after a human commits. Push writes **local files only** and never shells out to git (contract §9). |
| Provenance survives? | **No — F2.** Sections and exercises round-trip byte-identically; citations, `use_research`, `composite_rank`, `trust_tier`, `pinned_version` are dropped. |
| Reaches production? | Yes: commit → CI → CD → prod `/sync/pull`. |

`serialize_db_lesson` ([content_serialization.py:44](../../backend/app/services/content_serialization.py#L44))
is the single serializer (contract §1), and its output is exactly:

```
lesson    : slug, title, topic, level, objective, exclusions, order_index
sections  : section_type, order_index, content, score, rounds
exercises : slot_key, exercise_type, order_index, question, options, answer, solution
```

Verified against the on-disk pool — `content_pool/python/fastapi/lessons.json` lesson keys are that
list exactly. And a provenance grep over the whole pool returns **nothing**:

```
grep -roE '"(citation|citations|use_research|composite_rank|trust_tier|pinned_version|method|data_source_id|evidence_type)"' content_pool/   →  0 matches
```

**Caveat 1 — F6.** `javascript/javascript-fundamentals` has 5 `diverged` lessons right now
(`recommended_action: manual_review`, `selectable: false`). They are correctly refused by bulk sync;
they still need a human direction.

**Caveat 2 — F5.** `import_content_pool(db, dir, *, status="published")`
([import_content_pool.py:41](../../backend/app/scripts/import_content_pool.py#L41)) publishes by
default. `apply_pull` overrides it to `draft`, so CCSS is compliant — but the safe default lives in
the caller, not the function, which is exactly the shape that breaks the next time someone adds a
second caller. The importer also sets `generation_status = generated`
([:124](../../backend/app/scripts/import_content_pool.py#L124)).

---

## 4. Entry point 3 — production admin generates directly

**Verdict: the analysed guard is real, but it is narrower than assumed — and the consequence is
worse than "not canonical".**

| Question | Answer |
|----------|--------|
| Where stored? | Production DB only. |
| Source of truth? | Nothing. It is not in Git, and production cannot put it there. |
| Provenance survives? | Citations are written normally in the prod DB — and stay there. |
| Reaches production? | It is *already* there; it can never leave. |

The 403 is real and server-side, at exactly one place:

```python
# backend/app/api/v1/admin.py:230
if not settings.CONTENT_AUTHORING_ENV:
    raise HTTPException(403, "Push (DB → canonical pool) is disabled: this is not an authoring environment.")
```

`CONTENT_AUTHORING_ENV` appears in the whole backend only there and in `content_sync.capabilities`.
**Nothing gates generation.** So on production an admin can run syllabus generation, per-lesson
generation, `generate-batch`, fill-gaps and Research & Generate — all of which write the prod DB —
and then hit a 403 on the one action that would make the result canonical.

Where that content ends up depends on whether its scope exists in the pool:

- **Scope exists in the pool** → `db_ahead`, `recommended_action: sync_to_pool`, which production
  may not perform. Visible, stuck.
- **Scope does not exist in the pool** → **invisible (F1)**. `list_pool_scopes`
  ([content_sync.py:27](../../backend/app/services/content_sync.py#L27)) walks the pool directory
  for `manifest.json`; a DB-only technology/domain is in no scope, so no diff ever runs over it.

F1 is not hypothetical — it is the current state of this DB:

| scope | live lessons | in the pool? |
|---|---|---|
| `javascript/core` | **120** | **no manifest → never diffed** |
| `python/fundamentals` | 62 | yes |
| `python/fastapi` | 48 | yes |
| `javascript/react` | 18 | yes |
| `javascript/javascript-fundamentals` | 12 | yes (5 diverged) |
| `dotnet/aspnet-core` | 6 | yes |
| `python/genai-fundamentals` | 6 | yes |

272 live non-`e2e` lessons; 152 of them are covered by a pool scope, which matches
`/sync/status` exactly (147 `in_sync` + 5 `diverged`). **The other 120 are unaccounted for by every
sync surface** — the status badge says "152 lessons, 147 in sync", and a reader has no way to learn
that 44% of the catalogue was never in the comparison. Combined with "the DB is on the root volume
and there are no scheduled backups" (CLAUDE.md), those 120 lessons exist in exactly one place.

---

## 5. Entry point 4 — research-generated content → DB → pool → production

**Verdict: the content survives; the evidence that it was grounded does not.**

| Question | Answer |
|----------|--------|
| Where stored? | Prose/exercises in `content_items` / `lesson_sections` / `exercises`; provenance in `lesson_citations` → `data_sources` (`kind='research'`) → `research_runs`; the choice in `content_items.use_research`. |
| Source of truth? | Git for the *content*. **Nothing** for the provenance — it exists only in the DB that generated it. |
| Provenance survives? | **No.** |
| Reaches production? | The content does. The provenance cannot. |

Measured in this DB:

```
lessons_total                    353   (272 live non-e2e)
lessons_with_any_citations        15
lessons_with_research_citations   15
use_research = true               14        ← F7: off by one
research packs (ready / total)   3 / 3
```

All **15 of 15** research-grounded lessons are present in the canonical pool — as plain content.
Neither `export_content_pool` nor `import_content_pool` mentions `use_research` or `LessonCitation`
at all (greps return nothing).

**The user-visible consequence.** `/admin/content/{id}/provenance` decides `mode` from *this
lesson's own* `lesson_citations`, deliberately never from the global flag or from the framework
owning a pack. That is the right design — and it means a lesson research-grounded in the authoring
environment, pushed to the pool, committed, and pulled into production, reports **`standard`** in
production, with no `🧠 RESEARCH GROUNDED` badge and an empty Grounding panel. Not a bug in the
endpoint: the rows it reads were never in the artifact that crossed the boundary.

Two consequences worth stating plainly, because they point in opposite directions:

- Provenance is currently **environment-local metadata**, not a property of the content. Any claim
  like "this lesson is research-grounded" is only answerable on the machine that generated it.
- Nothing today *misreports* grounding in production — it under-reports. A false negative is the
  safe direction, which is why this has been invisible.

---

## 6. What I would not build yet

Agreed on the instinct: **do not make generation auto-export to the pool.** Contract §§5/9 keep
generate / publish / synchronise as three separate human-gated acts, and an automatic DB → pool
side-effect would make every generation a Git-affecting event — including on production, where the
whole point is that it cannot be.

Ranked by "damage if left alone", the questions this audit says to answer *before* writing code:

1. ~~**F1**~~ — **done** (§1a): reporting enumerates pool ∪ DB and DB-only content reports as
   `unmanaged`. It was first because it hid the others; the denominator is now the whole catalogue.
2. **F3** — retire or re-point the legacy `/pool/*` routes. A silent zero is worse than a 400
   "this pool is canonical JSON; use /sync/pull".
3. **F2** — decide whether provenance is *content* (→ into the canonical artifact and the hash) or
   *runtime metadata* (→ stays local, and every provenance surface must say "as generated here").
   Both are defensible; leaving it undecided means the badge quietly means different things in
   different environments. Note this touches the hash: adding fields to the serializer re-keys every
   lesson (contract §1's byte-for-byte regression is the guard that will catch it).
4. **F4** — gate generation on `CONTENT_AUTHORING_ENV` too, or accept prod authoring explicitly and
   give it a documented reconciliation path.
5. **F5 / F6 / F7 / F8** — small, local fixes.

I have **not** edited [`docs/project-plan.md`](../project-plan.md): these are newly-found gaps, not
tracked items I started or finished. Say the word and I will add F1–F4 to the plan's §4/§5 trackers
with owners and sequence.

---

## 7. How to re-run this audit

```bash
# Sync's view of the world (authoritative for pool-covered scopes)
curl -s -H "Authorization: Bearer $TOK" localhost:8000/api/v1/admin/sync/status
curl -s -H "Authorization: Bearer $TOK" localhost:8000/api/v1/admin/sync/capabilities
curl -s -H "Authorization: Bearer $TOK" localhost:8000/api/v1/admin/pool/scan     # F3: expect zeros

# The DB's view (the difference is F1)
docker exec praxis924_db_app psql -U postgres -d practiceai -c "
select t.slug||'/'||d.slug, count(*) from content_items ci
 join frameworks f on f.id=ci.framework_id join domains d on d.id=f.domain_id
 join technologies t on t.id=d.technology_id
 where ci.deleted_at is null and f.deleted_at is null and d.deleted_at is null
   and t.deleted_at is null and t.slug not like 'e2e-learner-%'
 group by 1 order by 2 desc;"

# Research provenance (F2/F7)
docker exec praxis924_db_app psql -U postgres -d practiceai -c "
select count(distinct lesson_id) from lesson_citations where method='research';
select count(*) from content_items where use_research is true;"
grep -roE '"(citations|use_research|composite_rank|trust_tier|method)"' content_pool/ | wc -l   # expect 0
```

**Related:** [ADR 0015](../decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md) ·
[ADR 0016](../decisions/0016-canonical-content-synchronization-system.md) ·
[ADR 0017](../decisions/0017-content-integrity-validation.md) ·
[CCSS contract](ccss-developer-contract.md) ·
[content-synchronization subsystem](subsystems/content-synchronization.md) ·
[authoring lifecycle](../curriculum/authoring-lifecycle.md)
