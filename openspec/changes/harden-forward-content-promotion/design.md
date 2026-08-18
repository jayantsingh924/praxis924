## Context

The full pipeline the owner needs proven:

```text
Local / Authoring Admin
       ↓
Generate / Research + Generate
       ↓
Local DB
       ↓
Push / Export
       ↓
canonical content_pool/*.json
       ↓
git diff / review / commit
       ↓
deployment
       ↓
Production
       ↓
Sync / Pull
       ↓
Production DB
```

Every stage already has a real implementation:

| Stage | Implementation | Evidence read for this change |
|---|---|---|
| Generate / Research + Generate | `generation_workflow.py` (`generate_lesson_workflow`) | Verified exhaustively by the content-generation P0/P1/P2 pass, 2026-08-14 (62/62 tests, 1 bug fixed) |
| Local DB | `ContentItem`/`LessonSection`/`Exercise`/`LessonCitation` | Same pass |
| Push / Export | `content_sync.apply_push` → `_merge_into_pool` | `content_sync.py:267-341` |
| canonical JSON | `content_pool/<tech>/<domain>/{manifest,learning-paths,lessons,sections,exercises}.json` | ADR 0015 |
| git diff / review | Human, outside the app — `apply_push` "writes local files; never runs git" | `content_sync.py:269` docstring |
| deployment | `.github/workflows/deploy.yml`, `git reset --hard origin/main` on the box | CLAUDE.md |
| Sync / Pull | `content_sync.apply_pull` → `import_content_pool` | `content_sync.py:251-264`, `import_content_pool.py` |
| Production DB | Same models, same tables | — |

**What is genuinely missing is not a stage — it's proof that the existing stages compose
correctly** for the specific combinations bulk regeneration will produce: many lessons at once,
research-generated lessons, repeated runs, and one real end-to-end walk of the whole chain.

Two sibling OpenSpec changes already exist and must not be duplicated or contradicted:

- **`ccss-v3-research-provenance`** (created 2026-08-13, unarchived) — owns provenance
  serialization (§0-7, deferred as F2), the production-authored-content policy (§8, D6:
  "promotion as a downloadable artefact"), and originally proposed quarantining the Markdown pool
  (§9).
- **F3 (this repo's own prior work, 2026-08-14)** already shipped a stricter version of §9:
  the four `/admin/pool/*` routes return `410 LEGACY_POOL_ROUTE_DEPRECATED` unconditionally,
  `SEED_POOL_DIR`'s behavior was deliberately preserved rather than "fixed", and `pool_service.py`
  itself is untouched (still backs the CLI scripts). **§9 of `ccss-v3-research-provenance` is
  superseded** — its own follow-up should note this rather than re-implementing it differently.

This change's scope is drawn to be everything else the owner's 12 points require, MINUS those two
already-owned pieces.

## Goals / Non-Goals

**Goals:**
- Prove, with tests against the real implementation, that pushing/pulling multiple lessons (any
  mix of new, existing-regenerated, standard, and research-generated) in one call behaves exactly
  like the single-lesson case already proven — no cross-lesson interference, no partial writes.
- Prove repeated push/pull is a true no-op on unchanged content (idempotency), not merely assumed.
- Turn a malformed pool file's failure from an unhandled crash into a clean, coded error — without
  changing what happens for a well-formed pool.
- Produce one real, deliberate, end-to-end walk of the entire pipeline (not a unit-test simulation
  of it) so the owner's literal workflow has actually been executed once before being trusted at
  scale.
- Leave every other already-correct behavior exactly as it is, documented rather than touched.

**Non-Goals:**
- Redesigning CCSS, its response contract, or its file formats. `content_sync.py`'s public
  functions keep their exact signatures and return shapes.
- Research provenance serialization (F2) — deferred, untouched.
- The reverse (production → pool) promotion path (F4) — deferred, untouched.
- Any change to the Markdown pool beyond what F3 already shipped.
- A rich in-app content diff viewer. The existing two-stage review (SyncPanel shows WHICH lessons
  and WHICH direction; `git diff` after push shows WHAT changed inside them) is treated as the
  correct, already-intended design — see D7.
- Concurrency control / locking for simultaneous admin edits during a sync. See D8 for why the
  existing mandatory Verify step is treated as sufficient mitigation, not a gap to close.

## Decisions

### D1 — Canonical JSON (schema v2) remains the single pool format

No alternative considered seriously. ADR 0015 already establishes this; F3 just finished removing
the last admin-facing path to the competing Markdown format. This change writes zero new pool
files and reads the existing five-file-per-scope shape unchanged.

### D2 — Business-key identity: slug is identity, not the UUID

Already the system's own stated rule (CLAUDE.md: "Business identity is the slug path, never the
UUID"), implemented today in `import_content_pool.py:108-113` (lesson lookup by `(framework_id,
slug)`) and `_merge_into_pool`'s array-replace-by-slug (`content_sync.py:318-320`). This change
does not introduce a second identity scheme. Consequence, stated explicitly because the owner's
requirement list asks about it directly: **a renamed lesson (slug changed) is a NEW business
identity, not an update to the old one.** The old slug's pool entry becomes `pool_ahead` (nothing
in the DB matches it anymore) and the new slug becomes `db_ahead`/`unmanaged` (nothing in the pool
matches it yet) — this reads as a delete+create pair, which is the correct and only meaning
"identity is the slug" can have. Detecting renames as a single operation would require a second,
UUID-based identity channel that ADR 0010/0015 deliberately avoided for exercises and lessons
alike. **Not a defect; not fixed here.**

### D3 — New vs. existing lesson: the exact acceptance rule

```text
Existing lesson:  DB lesson --same slug within framework--> existing pool entry REPLACED in place
New lesson:       DB lesson --new slug within framework---> new pool entry APPENDED
```

Verified as already correct by reading `_merge_into_pool` (`content_sync.py:318-320`):

```python
merged = [x for x in lessons.get(path_slug, []) if x["slug"] != lesson_slug]  # drop any existing entry
merged.append(ld)                                                             # add the current one
lessons[path_slug] = sorted(merged, key=lambda x: x.get("order_index", 0))
```

This is an idempotent replace-by-slug, not an append-only log — pushing the same lesson twice
never produces two entries. **No code change needed here; D9's tests assert this for the
multi-lesson case, which was never previously exercised.**

### D4 — Draft/live handling: push and pull both operate on LIVE content only

- **Push** (`_merge_into_pool` → `serialize_db_lesson`) reads live `LessonSection`/`Exercise`
  rows. A lesson with an open, unpublished `LessonRevision` draft (e.g. a research-grounded
  regeneration awaiting review) pushes its **live** content, not the draft — exactly the
  publish-then-push rule `ccss-v3-research-provenance` §5 already documents. This change does not
  alter that; it adds a test asserting a lesson with an open draft still pushes only its live
  content (protects against the F2 change accidentally changing this later).
- **Pull** (`import_content_pool`) snapshots the existing lesson via `snapshot_lesson` before
  overwriting its sections (`import_content_pool.py:133-135`) — a pull is already undoable. New
  lessons have nothing to snapshot (`snapshot_lesson` no-ops on an empty lesson).
- **Publication status survives pull unconditionally**: `is_new` decides whether `status` is set
  at all (`import_content_pool.py:119-123`) — an existing published lesson pulled with
  `status="draft"` stays published. Already tested
  (`test_pull_preserves_existing_publication_status`); this change adds no new behavior here, only
  confirms it holds when research-generated content is the thing being pulled.

### D5 — Sync conflict behavior: `diverged` requires a human, always

Unchanged. A lesson whose content differs on both sides is `diverged`, `selectable: false`,
`recommended_action: manual_review` — already implemented and tested
(`test_diverged_is_not_bulk_selectable`). This change does not add automatic conflict resolution;
bulk-regenerating a lesson that a production admin has since hand-edited is exactly the scenario
this state exists to stop from being swept.

### D6 — Push safety: selection-scoped, never a full-scope overwrite

`apply_push`/`_merge_into_pool` only touch the lessons named in `selected` — every other lesson in
`lessons.json` (and the other four files) is loaded, left untouched, and rewritten byte-identical.
Already tested for one lesson (`test_apply_push_selected_merges_only_selection`, which explicitly
asserts a NOT-selected `db_ahead` lesson stays `db_ahead` after the push). **Gap closed by this
change:** the same assertion has never been made when TWO OR MORE lessons are selected together —
D9's tests add it.

### D7 — Production pull behavior, and the Git/deployment boundary

Pull is intentionally the **only** production-facing write path (`capabilities()`:
`can_pull: True` unconditionally, `can_push` gated on `CONTENT_AUTHORING_ENV`). The boundary
between "a DB change" and "a Git change" is the human running `git commit` after inspecting
`apply_push`'s file diff — `apply_push` "writes local files; never runs git"
(`content_sync.py:269`). This change does not shrink or automate that boundary; automating it was
explicitly rejected by the owner in this same conversation ("the implementation must not silently
turn a DB change into a Git change"). The two-stage review this implies —
1. `SyncPanel` shows WHICH lessons changed and in WHICH direction (already built), then
2. `git diff` shows WHAT changed inside them, reviewed by a human before commit (already the
   documented workflow) —
is treated as the correct design, not a gap. Building a third, in-app rich content-diff viewer
would duplicate `git diff` for no safety gain and is explicitly out of scope (see Non-Goals).

### D8 — Concurrent edits: the mandatory inline Verify is the existing mitigation

Every `apply_push`/`apply_pull` call ends with `verify_scope`, which re-diffs from scratch after
the write. If something changed between the read and the write (a concurrent edit, or an admin
racing two tabs), the re-diff will find lessons still unresolved and return `ok: false` /
`verified: false` — already proven by `test_verify_fails_when_apply_cannot_converge`. This is a
detection mechanism, not a lock: it cannot prevent a race, but it makes one impossible to miss
(the endpoint returns 409, never a bare 200 that looks successful). Building actual locking
(row-level or scope-level) is judged disproportionate to the actual risk here — a single admin (or
a small admin team) pushing from one authoring environment, sequentially, is the documented usage
model (CLAUDE.md's "one initiative → one session" pattern applies to authoring the same way it
applies to code). **Documented as an accepted, mitigated risk, not built here.**

### D9 — Idempotency and the tests that prove it

**Repeated push**: pushing an unchanged, already-`in_sync` lesson again must produce byte-identical
JSON output (same content, same key order via `json.dump`'s consistent dict ordering) — not
merely "does not error." Test: push once, capture file bytes; push again with no DB change;
assert byte-for-byte equality. **Repeated pull**: pulling an already-`in_sync` lesson twice must
leave the DB in the same state, including NOT creating a second `LessonRevision` snapshot the
second time if nothing changed (verified against `import_content_pool.py`'s snapshot-before-write:
`snapshot_lesson` is called unconditionally for an existing lesson on every pull — this change
adds a test making that repeated-snapshot behavior explicit rather than surprising, since
"repeated pull creates repeated revision history entries even with no content change" is true
today and worth stating plainly rather than silently accepting).

**Multi-lesson push/pull**: select 3 lessons (mix of new + existing-regenerated, mix of standard +
research-generated) in one `apply_push` call; assert all 3 land correctly, in the same JSON write,
with every OTHER lesson in the scope untouched.

**The end-to-end acceptance run** (proposal item 3): a script or integration test performing, in
order: generate a lesson locally (`DISABLE_LLM=True`, zero cost) → `apply_push` → read the
resulting `lessons.json`/`sections.json`/`exercises.json` bytes directly (this environment's
substitute for "look at `git diff`" — the assertion is the same: exactly the pushed lesson's
entries changed, nothing else did) → run `ci_content_gate.py` against the resulting pool directory
→ `import_content_pool` into a **fresh, separate** SQLite database → assert the imported lesson
matches. This is the same shape as `ccss-v3-research-provenance` task 7's acceptance test, reused
here for the GENERAL (non-provenance) case since that infrastructure (fresh-DB import, byte
comparison) is exactly what's needed and should not be built twice.

### D10 — Research provenance limitation: restated, not solved

Per F2 (deferred): a research-generated lesson pushed then pulled will have its **prose survive
byte-identical**; its citations, `use_research` flag, and pack metadata will **not** survive — a
freshly-pulled copy of a research-grounded lesson reports `mode: standard` on
`/admin/content/{id}/provenance` even though the authoring environment's copy reports `research`.
This change's tests assert this CURRENT state explicitly (mirroring
`test_import_export_p1.py`'s existing assertion, now exercised through `apply_push`/`apply_pull`
instead of the raw export/import functions) specifically so that **if `ccss-v3-research-provenance`
is later implemented, this test starts failing on purpose** — a signal that this change's
provenance-loss assumption needs updating, not a silent regression. The test's failure message
says so explicitly (pattern already used in `test_import_export_p1.py`).

### D11 — Deletion behavior: sync never deletes, in either direction, ever

Confirmed by reading `_merge_into_pool` (only appends/replaces, never removes an entry from
`lessons.json`) and `import_content_pool` (only creates/updates, never issues a `DELETE`). A
lesson soft-deleted in the DB after being pushed remains in the pool forever until a human edits
the JSON directly; a lesson removed from the pool JSON by hand is never deleted from the DB by a
pull. This matches the "sync never publishes" / "no deletion path" pattern `sync-cover-db-only-
content`'s own proposal already states as a hard boundary for this subsystem. **Confirmed
unchanged, not extended** — no delete-propagation mechanism is added by this change. This is the
direct answer to the owner's requirement #8 ("no accidental deletion/overwrite of unrelated
lessons"): it is not merely "no accident" — deletion propagation does not exist as a capability at
all, in either direction.

### D12 — Failure / rollback behavior

`import_content_pool` commits ONCE, at the end of the entire call (`import_content_pool.py:164`),
after a loop of `db.flush()` calls with no intermediate commits. An exception raised anywhere in
the loop (a malformed lesson entry, a bad enum value) propagates up without a `db.commit()` ever
having run for that call; the calling session's `close()` performs an implicit rollback of any
still-open transaction (standard SQLAlchemy behavior since 1.4). **This gives natural
all-or-nothing atomicity per `import_content_pool` call already**, without an explicit
try/except — verified by reading, not previously asserted by a test. **Gap closed by this
change:** (a) a test that deliberately corrupts one lesson entry mid-pool and asserts ZERO rows
from that call were committed, not a partial set; (b) the coded-error wrapping from proposal item
2, so the crash a malformed file causes is at least legible, even though the atomicity itself
needed no code change.

## Required product workflow (ten steps, all pre-existing surfaces)

1. **Generate locally** — `POST /admin/content/{id}/generate` or `generate-batch`, optionally
   `use_research=true`. (Content-generation module, verified 2026-08-14.)
2. **Review the generated lesson** — admin lesson page, `LessonHealth`/`RunHistory`/`GroundingPanel`.
3. **Open Sync Status** — `SyncPanel` on `/admin`, backed by `GET /admin/sync/status`.
4. **See exactly which lessons are `db_ahead`/`unmanaged`/`diverged`** — already rendered per-scope
   with state badges and a "select all changed" control.
5. **Select/confirm what should be promoted** — checkbox selection in `SyncPanel`, `diverged`
   lessons excluded from bulk-select by design (D5).
6. **Push to the canonical JSON pool** — `POST /admin/sync/push`, `apply_push`, mandatory inline
   Verify (D6, D8).
7. **Review the resulting Git diff** — outside the app, by design (D7): `apply_push` never runs
   git; a human runs `git diff` on the repo checkout.
8. **Run/require the CI content gate** — `ci_content_gate.py`, wired into `ci.yml`; this change
   improves its error message on malformed input (does not change its pass/fail contract).
9. **Deploy** — existing CD (`deploy.yml`), unrelated to this change.
10. **Pull/sync into production** — `POST /admin/sync/pull`, `apply_pull`, same mandatory Verify.

No new UI, no new endpoint, no new CLI is introduced by this workflow list — it names the surfaces
that already implement each step so an admin (and this change's acceptance test) can walk it
literally.

## Risks / Trade-offs

- **The end-to-end acceptance script touches real files under `content_pool/` if pointed at the
  real directory.** Mitigated: the script/test MUST default to a `tmp_path`-style throwaway pool
  directory, mirroring every existing CCSS test (`test_content_sync.py` never touches the real
  `content_pool/`). Task list makes this an explicit, checked requirement.
- **Improving `import_content_pool`'s error message touches a script also used by `apply_pull`
  and the CLI.** Mitigated: the wrapping is additive (catch, re-raise with more context) — the
  well-formed-input path is provably unchanged because every existing `test_content_sync.py` /
  `test_import_export_p1.py` test that exercises successful imports must keep passing unmodified.
- **Documenting D2/D8/D11 as "accepted, not fixed" could be read later as "nobody thought about
  it."** Mitigated by writing the reasoning out in full here rather than as a one-line dismissal,
  so a future reader gets the actual trade-off, not just the conclusion.

## Migration Plan

None. No schema change, no data migration, no new table. This is tests plus two small,
backward-compatible error-handling additions in Python scripts already invoked the same way.
Rollback, if ever needed, is reverting the two script diffs — no data-shape change to undo.

## Open Questions

None left open. Every question the owner's brief raised (A–F in the instruction) is answered
above by decision number, resolved from the existing code rather than deferred:

- **A (local generation):** answered by the content-generation module's own P0/P1/P2 pass — this
  change does not re-derive it, only confirms its outputs (standard and research-generated
  lessons alike) push/pull correctly (D9).
- **B (serialization):** D2, D3, D11.
- **C (push):** D6, D8, D9.
- **D (Git/deployment):** D7.
- **E (research):** D4, D10.
- **F (safety matrix — new/existing/regenerated/multiple/deleted/renamed/changed-slug/changed-
  slot_key/changed-order/duplicate/concurrent/stale-pool/db-ahead/pool-ahead/diverged/unmanaged/
  repeated-push/repeated-pull/failed-push/failed-import):** every item in this list maps onto a
  decision above (D2 renamed/changed-slug, D3 new/existing/duplicate, D5 diverged, D6 push safety,
  D8 concurrent/stale, D9 repeated-push/pull, D11 deleted, D12 failed-import) or an already-passing
  existing test named in that decision's text — `changed-slot_key`/`changed order` map to the
  exercise-identity contract (ADR 0010, unaffected by this change since it does not touch exercise
  persistence) and section ordering (`order_index`, preserved by `serialize_db_lesson`/
  `import_content_pool` verbatim, already covered by `test_pool_format.py`'s round-trip
  assertions).
