# 0016. Canonical Content Synchronization System (CCSS)

**Status:** ACCEPTED · **Version: CCSS v1.0 (Stable)** — design frozen 2026-07-24. Slices 1–3B implemented; see Versioning below.
**Date:** 2026-07-24
**Builds on:** [ADR 0015](0015-content-pool-is-the-canonical-faithful-curriculum-store.md) (faithful JSON pool),
[ADR 0012](0012-approved-curriculum-is-source-of-truth-regeneration-is-exploratory.md),
[ADR 0014](0014-local-generates-production-receives-frozen-layers.md)
**Supersedes the sync role of:** [ADR 0005](0005-content-pool-portable-export.md) (Markdown pool → demoted to "share externally")

## Context

Two parallel pool systems have drifted apart: the **Markdown pool** (`pool_service`) has the working sync UI
(Import/Export buttons, `scan` on admin load, "N new lessons" banner) but is **lossy**; the **canonical JSON
pool** (ADR 0015) is faithful but has **no UI** (CLI only), and its `scan` (`scan_pool_dir`) detects
**NEW-only**. Blind CLI imports (as just run to prod) are the anti-pattern this replaces.

**Import and export are *actions*, not the system.** The system is a **Canonical Content Synchronization
System**: keep the Git-versioned `content_pool` (**source of truth**) and the working **database**
(**working copy**) in sync, with the admin as **sync controller** — like `git status` / VS Code "N changes."

## Decision

1. **Everything is framed as SYNCHRONIZATION, not import/export.** The two operations are **Sync Pool →
   Database** and **Sync Database → Pool**. UI labels may read "Sync to Database" / "Sync to Pool"; the
   internal model, API, and history are *sync*, directional. (`import`/`export` survive only as the low-level
   apply functions the sync layer calls.)
2. **Build CCSS on the canonical JSON pool.** **Retire the Markdown sync** (`scan_pool_dir`, `import_pool`
   from the sync flow). **Keep** `pool_service`'s Markdown *export* as a clearly-separate **"Export for
   sharing (DevPedia)"** action (ADR 0015 §3) — never part of the canonical round-trip.
3. **One Diff Engine is the single foundation**, and it is **hash-based** (see Module 1). Notification,
   Preview, and both Sync directions are thin consumers of one diff.
4. **Never sync blindly.** Every apply follows **Detect → Preview → Apply (selected only) → Verify.**
5. **Reuse, don't rewrite.** Repoint the existing admin UI + notification slot onto the new API; the apply
   layer is the existing `export_content_pool`/`import_content_pool`.
6. **Publishing is OUT OF SCOPE.** Synchronization (`Git ↔ DB`) and publishing (`draft → published`,
   learner-visibility) are separate concerns. CCSS never changes `status`.

## Module 1 — Diff Engine (hash-based)

**`content_hash` is DERIVED data, never authoritative** — always recomputable from the content. The diff
compares a per-lesson canonical hash on each side and only deep-compares on mismatch.

**v1 COMPUTES the hash on demand; it does NOT persist it.** No `content_hash` column, no migration, no
backfill, no write-path coupling. At the current scale (hundreds of lessons) computing both sides at diff
time is milliseconds, and computed-fresh can never go stale. **Persistence is a deferred optimization, added
only if a measured need appears** (e.g. the status badge is slow at ~5,000 lessons). If it is ever added it
stays strictly derived: **auto-regenerated on every content mutation, never set by hand, never a source of
truth** — the content is. (Per-section/exercise hashes are also deferred; the lesson roll-up hash is enough
for lesson-grain sync.)

**Hash algorithm (locked for cross-version compatibility):** SHA-256, over a canonical JSON serialization
(`sort_keys`, UTF-8, compact separators) of the faithful fields only — lesson (`slug, title, topic, level,
objective, exclusions, order_index`), sections (`section_type, order_index, content, score, rounds`),
exercises (`slot_key, exercise_type, order_index, question, options, answer, solution`); sections/exercises
order-normalised. **Explicitly EXCLUDED:** DB UUIDs, `created_at`/`updated_at`, `created_by`, and any audit
field — so the hash tracks *content*, not row identity or bookkeeping. Implemented once in
`services/content_hash.py` and called from both sides.

**Input:** a scope (`tech/domain`, or all scopes in `content_pool/`) + the DB.
**Compare by business identity** (slug / slot_key), never UUID.

**Per-artifact state is DIRECTIONAL** (there is no first-class `deleted` state — see §Deletion):
- **in_sync** — present both sides, hashes equal.
- **pool_ahead** — in the pool but not the DB (would Sync→DB as new), OR in both with the pool being the
  changed side.
- **db_ahead** — in the DB but not the pool (would Sync→Pool), OR in both with the DB being the changed side.

*(v1 decides direction from which side differs from the artifact's last-synced hash baseline when available;
absent a baseline it presents the difference and the human chooses the direction. True 3-way conflict
detection — both sides changed since a common baseline — is v2, gated on a stored `synced_hash`.)*

**Output:**
```json
{
  "scope": "javascript/react",
  "summary": {"in_sync": 10, "pool_ahead": 2, "db_ahead": 0},
  "artifacts": [
    {"kind": "lesson", "path": "components-and-rendering", "slug": "your-first-component",
     "state": "pool_ahead", "reason": "hash_mismatch"},
    {"kind": "path", "slug": "state-forms-and-lifting-state", "state": "pool_ahead",
     "reason": "absent_in_db", "lessons": 6}
  ]
}
```

## Module 2 — Notification (directional drift badge)

On every admin page load, `GET /admin/sync/status` → a badge with **direction visible**:
- 🟢 **Synced**, or
- 🔴 **Out of sync — Pool → DB: 2 · DB → Pool: 1** → "Review" opens the Preview.

Reuses the current banner slot in `admin/page.tsx`; replaces the NEW-only "N lessons waiting."

`GET /admin/sync/status` returns more than counts, for the future UI:
```json
{
  "synced": false,
  "counts": {"in_sync": 10, "pool_ahead": 2, "db_ahead": 1},
  "last_sync_at": "2026-07-24T13:33:00Z",
  "pool_revision": "<git short-sha or aggregate pool hash>",
  "db_revision": "<aggregate hash of all lesson hashes, or last content-mutation time>"
}
```

## Module 3 — Preview

`GET /admin/sync/diff` → grouped by path, each lesson tagged `POOL-AHEAD / DB-AHEAD / IN-SYNC`, per-item
**checkboxes** (in-sync rows disabled). Admin only; never learner-facing.

## Module 4 — Apply (selected only)

`POST /admin/sync/pull` (Pool → DB) or `POST /admin/sync/push` (DB → Pool) with the **selected** artifact
keys + a `status` for pulls (`draft` default). Applies *only* the selection via
`import_content_pool` / `export_content_pool`, idempotent upsert by slug/slot_key (ADR 0015). Recompacts the
`content_hash` of every touched artifact. **Records a Sync History row** (Module 6).

## Module 5 — Verify (counts → hashes → diff)

After apply, in order:
1. **Verify counts** — expected vs actual rows written.
2. **Verify hashes** — recompute `content_hash` of each touched artifact; must equal the source's hash
   (catches silent corruption a count check misses).
3. **Re-diff** the affected scope — must be `in_sync` for the applied items.

```
Synced 2 frameworks / 18 lessons — counts ✓ hashes ✓ re-diff clean → SYNCED ✅
```
Any failure is surfaced, and the Sync History row is marked FAILED, not hidden.

## Module 6 — Sync History (audit; Slice 3B)

A `sync_runs` table records every apply: **run id, actor (admin), direction (pull/push), scope, started,
finished, duration_ms, artifacts (selected + verified + remaining), from/to revision, verification, result**.

**History OBSERVES, never controls (Contract §10).** Order is **Apply → Verify → record**. A history-write
failure **never fails a verified sync** — it is logged; the sync still returns `200`. History is written in a
`try/except` off the critical path, never awaited or branched on. (Chosen deliberately: a verified sync is
done; an audit-log blip must not turn it into a false failure or a DB-changed-but-"failed" state.)

**Rollback is METADATA, not implementation.** History records enough to *describe* an undo (from/to revision,
direction, artifacts, verify result); the *ability* to undo is a **future feature**, not implied by recording it.

## Deletion is NOT a sync state

An artifact "in the DB but not in the pool" is `db_ahead`, not "deleted." **CCSS never auto-deletes DB
content** — learner progress (`LessonProgress`, `ExerciseAttempt`) attaches to it. Removing curriculum is a
deliberate, guarded **separate maintenance workflow** (soft-delete, explicit confirmation), out of the sync
loop. This keeps the everyday sync path incapable of destroying data.

## API contract

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/admin/sync/status` | badge summary — see below |
| `GET` | `/admin/sync/diff?scope=` | full per-artifact directional diff (Preview) |
| `POST` | `/admin/sync/pull` | apply selected Pool→DB `{scope, selected[], status}` → Verify + History |
| `POST` | `/admin/sync/push` | apply selected DB→Pool `{scope, selected[]}` → Verify + History |
| `GET` | `/admin/sync/capabilities` | `{can_pull, can_push, environment}` — so the UI never assumes the env |
| `GET` | `/admin/sync/history` | recent sync runs (Slice 3B) |
| `GET` | `/admin/pool/export-markdown` | *(kept, relabeled)* lossy DevPedia zip — "share externally", NOT sync |

### Frozen response contract (Slice 1 — additive-only from here)

These shapes are **frozen**; future changes may only ADD keys, never rename/remove (so a future
mobile admin can rely on them). `test_content_sync.test_response_schema_is_frozen` fails the build if
they drift.

```jsonc
// GET /admin/sync/diff?scope=<tech>/<domain>
{ "scope": "javascript/react",
  "summary": {"in_sync": 10, "pool_ahead": 2, "db_ahead": 0, "diverged": 0},
  "pool_revision": "<12-hex>", "db_revision": "<12-hex>",
  "artifacts": [{"kind": "lesson", "path": "<path-slug>", "slug": "<lesson-slug>", "state": "pool_ahead",
                 "selectable": true, "recommended_action": "sync_to_db"}] }
  // backend decides selectable + recommended_action so the frontend never re-derives them.
  // pool_ahead -> sync_to_db (selectable) · db_ahead -> sync_to_pool (selectable)
  // diverged   -> manual_review (NOT bulk-selectable; needs a human direction)

// GET /admin/sync/status
{ "synced": false,
  "counts": {"in_sync": 10, "pool_ahead": 2, "db_ahead": 1, "diverged": 0},
  "last_sync_at": null,                                   // Slice 3: from sync_runs
  "scopes": [{"scope": "javascript/react", "summary": {…}}] }
```
`state` ∈ `in_sync | pool_ahead | db_ahead | diverged`. Only non-`in_sync` lessons appear in `artifacts`.

## State transitions

```
        edit content in DB (generate/patch)
   SYNCED ───────────────────────────────► DB-AHEAD ──[Sync → Pool]──► SYNCED
      ▲                                                                   │
      │                                          git pull new pool        │
      └──[Sync → DB]◄──── POOL-AHEAD ◄──────────────────────────────────────┘

   (v2) both sides changed vs baseline → CONFLICT → human picks direction per artifact → SYNCED
```

## Reuse vs. retire

- **Reuse/repoint:** `admin/page.tsx` buttons + notification slot; `export_content_pool`/`import_content_pool`
  as the apply layer.
- **Upgrade:** `scan_pool_dir` (NEW-only, Markdown) → the hash-based JSON Diff Engine.
- **Retire from sync:** `pool_service.import_pool` + Markdown `scan`. **Keep** `build_pool_zip` relabeled as
  "share externally".
- **New:** `services/content_hash.py` (shared hash), the Diff Engine service (computes hashes on demand),
  the `sync_runs` history table (authoritative, so it *is* persisted), the `/admin/sync/*` routes, the
  Preview UI. **No `content_hash` column** — it is derived and computed (see Module 1).

## Non-goals / out of scope

- **Publishing / learner-visibility** (`draft → published`) — separate concern; CCSS never flips `status`.
- **Automated prod sync** (deferred, owner's decision) — CCSS is admin-triggered; CI/cron trigger is later.
- **True 3-way conflict detection** — v2 (needs a stored `synced_hash` baseline). v1 = directional + human choice.
- **Per-section/exercise hashes** — v2; v1 uses the lesson roll-up hash.
- The **flat `<tech>/<domain>/` pool layout** and the **python/python-2 duplication** — pre-existing ADR 0015
  follow-ups, tracked separately.

## Rollout slices (in this order; Notification is late by design)

1. **Diff Engine** — ✅ DONE. shared serializer + hash-based diff computed on demand; `GET /sync/status`,
   `GET /sync/diff`. Backend-only, tested, **no migration** (hashes derived/computed).
2. **Preview UI** — ✅ DONE. Pure-renderer diff panel; backend supplies `selectable` + `recommended_action`.
3A. **Apply + Verify** — `POST /sync/pull` + `/sync/push` (**selected only**). Verify (counts → hashes →
   re-diff) runs **inline and is mandatory** (Developer Contract §8): the endpoint returns `200` (verified),
   `409` (conflict / diverged / not converged), or `500` (verify failed), never a bare `200`. End-to-end
   synchronization, production-ready. **NO history yet.**
3B. **Sync History** — the `sync_runs` table + audit timeline (run id, actor, direction, started/finished,
   duration, artifacts, verification, result) + future rollback hooks. History is **infrastructure**, kept
   **decoupled** from the apply path (do not couple it into 3A).
4. **Notification** — repoint the admin badge to `/sync/status` (directional).
5. **Background status refresh** — keep the badge fresh without blocking page load.

**Future (not scheduled):** dry-run applies (`POST /sync/pull?dry_run=true`) — run Apply+Verify against a
transactional/throwaway copy and return the would-be result without committing. Valuable for enterprise deploys.

## Versioning (CCSS is a versioned subsystem)

**CCSS v1.0 — Stable.** The pipeline (Serializer → Hash → Diff → Status → Preview → Apply → Verify → History)
is complete and **frozen**. After the remaining rollout *cleanup* (repoint the legacy pool badge to
`/sync/status`, background status refresh, retire the Markdown-sync wiring) and a one-time visual-verification
pass, v1 is closed. Ongoing changes to v1 are **bug fixes only** — no new behavior, and the response contracts
stay additive-only (a schema-freeze test enforces this).

**Breaking or fundamentally new capability ships as CCSS v2**, as its own ADR — never as incremental patches
to this "living" design. v2 candidates already identified: **true 3-way conflict detection** (a stored
`synced_hash` baseline), **rollback execution** (v1 records rollback *metadata* only), **per-section/exercise
granularity**, and **distributed authoring**. Treating those as v2 keeps v1 predictable for the clients
(web/mobile/CLI) that depend on it.
