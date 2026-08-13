## Context

CCSS ([ADR 0016](../../../docs/decisions/0016-canonical-content-synchronization-system.md),
[contract](../../../docs/architecture/ccss-developer-contract.md)) diffs the canonical pool against
the working DB. The comparison set comes from the **pool**:

```python
# backend/app/services/content_sync.py:27
def list_pool_scopes(pool_dir=None) -> list:
    """Every (tech_slug, domain_slug) present in the pool (has a manifest.json)."""
```

and `status()` loops exactly that list (`content_sync.py:139`). `_db_hashes` is only ever called
*for a scope that was already named by the pool*, so DB-only content is never a `db_ahead` artifact —
it is outside the loop. Measured on the live local stack:

| scope | live lessons | pool manifest |
|---|---|---|
| `javascript/core` | **120** | **absent** |
| `python/fundamentals` · `python/fastapi` · `javascript/react` · `javascript/javascript-fundamentals` · `dotnet/aspnet-core` · `python/genai-fundamentals` | 62 · 48 · 18 · 12 · 6 · 6 = 152 | present |

272 live non-`e2e` lessons; `/sync/status` reports 147 `in_sync` + 5 `diverged` = 152. The 120 are
absent from the report, not marked as anything.

Two facts discovered while scoping, both of which shrink the work:

1. **Push already handles a brand-new scope.** `_merge_into_pool` (`content_sync.py:211`) does
   `os.makedirs(base, exist_ok=True)`, defaults `manifest` to `{"schema_version": 2}` when the file
   is missing, appends unknown learning paths to `learning-paths.json`, and then writes a *full*
   manifest including the `technology` and `domain` metadata blocks (`:252-257`). So an unmanaged
   scope is pushable today, and `import_content_pool` will be able to read the result.
2. **The blast radius is six files.** Only `admin.py` (two read endpoints), `ci_content_gate.py` and
   `test_content_sync.py` call the reporting functions; on the client only `admin-service.ts` and
   `SyncPanel.tsx` consume them.

Owner decisions taken before drafting (2026-08-13): a distinct `unmanaged` state (not `db_ahead`
reuse), and `unmanaged` blocks the `synced` badge and counts as pending.

## Goals / Non-Goals

**Goals:**
- Every lesson in the DB is accounted for by `/admin/sync/status` — the report's denominator becomes
  the whole catalogue.
- "The pool has never heard of this domain" is distinguishable at a glance from "this lesson is
  newer than the pool".
- No client re-derives anything (contract §2); no key is renamed or removed (contract §6).
- The CI content gate's verdict is bit-for-bit unaffected.

**Non-Goals:**
- Changing `apply_pull` / `apply_push` behaviour, or what any environment is permitted to do
  (that is F4). Reporting only.
- Auto-exporting generated content to the pool. Explicitly rejected — generate / publish /
  synchronise stay three separate human-gated acts (contract §§5/9).
- Putting research provenance into the serializer (F2 — and it re-keys every lesson hash).
- Retiring the legacy `/pool/*` Markdown routes (F3).
- Deletion, or any "in the DB, not in the pool ⇒ remove it" reading (contract §7 forbids it; that is
  precisely the wrong instinct for `unmanaged`).
- A migration. Nothing is persisted: hashes stay derived (contract §3) and no schema changes.

## Decisions

### D1 — Add `list_all_scopes()`; leave `list_pool_scopes()` alone

`status()` switches to a new `list_all_scopes(db, pool_dir)` returning the sorted union of pool
scopes and DB scopes (`Technology ⋈ Domain` where a live `Framework` holds ≥1 live `ContentItem`,
all with `deleted_at IS NULL`).

*Why not change `list_pool_scopes` in place:* its docstring and its name promise "present in the
pool", and `ci_content_gate.py:46` depends on that meaning — it builds a scratch DB *from* the pool
and asserts a 100% round-trip. Redefining it would make the gate assert something subtly different
from "the artifact this PR ships is importable and complete". Two functions, two honest names.

*Alternative considered:* one function with a `include_db=` flag. Rejected — a boolean parameter that
changes which world you are looking at is exactly the kind of call site that gets copied wrong.

`diff_scope` needs no signature change: it already tolerates a scope with no manifest
(`_pool_hashes` returns `{}` at `:46-47`) and a scope with no DB rows (`_db_hashes` returns `{}`).
The union means it is now *called* for scopes where the pool side is empty.

### D2 — `unmanaged` is derived from manifest presence, not from "pool side is empty"

Inside `diff_scope`, compute `managed = os.path.isfile(<scope>/manifest.json)` **once**, and classify:

| pool hash | db hash | managed | state |
|---|---|---|---|
| — | present | false | **`unmanaged`** |
| — | present | true | `db_ahead` |
| present | — | (true) | `pool_ahead` |
| present | present | true | `in_sync` / `diverged` |

*Why manifest presence rather than "the pool dict is empty":* an empty pool dict also happens when a
scope's manifest exists but `lessons.json` is empty or unreadable — a *broken* pool scope, which must
keep reading as `db_ahead` (the pool knows this domain; its content is missing) rather than as "never
canonicalised". The manifest is the pool's own declaration that it manages a scope, and it is the
same signal `list_pool_scopes` and `_pool_hashes` already key on.

*Alternative considered:* a per-lesson `unmanaged`. Rejected — unmanaged-ness is a property of the
**scope**; every lesson in an unmanaged scope shares it. Deriving it per lesson invites the two from
drifting.

### D3 — `_STATE_POLICY["unmanaged"] = {"recommended_action": "sync_to_pool", "selectable": False}`

The action is honest (push *is* what canonicalises it, and D-context 1 shows push can do it);
`selectable: False` keeps it out of bulk selection. This reuses the existing `diverged` precedent —
a state that is reported with an action but refuses bulk apply — so no new client concept is needed
beyond a label.

*Why not selectable:* the everyday flow is "select all changed → push". With 120 lessons in one
unmanaged scope, one click would author an entire domain into Git. First canonicalisation deserves a
deliberate act. Note the *API* still accepts an explicit push of those lessons — selectability
governs bulk UI selection only, which the spec states outright so a future reader does not "fix" one
side.

*Follow-up (not this change):* a dedicated "Canonicalise this domain" affordance with a count and a
confirmation. Out of scope; `selectable: false` is the conservative interim.

### D4 — `synced` includes `unmanaged`; `counts` gains `unmanaged`; each scope gains `managed`

```python
synced = total["pool_ahead"] == total["db_ahead"] == total["diverged"] == total["unmanaged"] == 0
```

Additive per contract §6. `managed` goes on the scope entry (not only inferable from
`summary.unmanaged > 0`) so a scope the pool manages but which is currently empty on the DB side is
still reported as managed — the UI must not infer "unmanaged" from a zero count.

### D5 — Update `test_response_schema_is_frozen` deliberately, in this change

The freeze test asserts **exact** key-set equality (`set(diff["summary"]) == {...}`,
`set(status["counts"]) == {...}`, `set(status["scopes"][0]) == {"scope","summary"}`), so an additive
change fails it. That is the test working as designed: it forces a human to look at every shape
change. The edit belongs in this change's diff, next to the reason for it — never loosened to a
superset check, which would silently permit *all* future additions and delete the mechanism.

### D6 — Client: render the state, and make an unknown state non-fatal

`STATE_META` in `SyncPanel.tsx:25-27` has no `unmanaged` entry, and the lookup would yield
`undefined` → a crash on `.label`. Two edits: add the entry (a neutral/warning tone — it is not a
conflict), and add a fallback for an unrecognised state so a future backend-added state degrades to
a plain label instead of a blank admin page. The fallback is not state *derivation* (contract §2) —
it decides nothing about sync, it only renders what it was handed.

`changedCount` and the two pending sums (`SyncPanel.tsx:30-31, 74, 96`) add `unmanaged`, matching D4
so the badge and the panel cannot disagree. `SyncState` / `SyncCounts` in `admin-service.ts:653-654`
gain the member — TypeScript then finds every consumer that must handle it.

## Risks / Trade-offs

- **The admin badge suddenly shows a large pending count** (120 locally) → Intended; call it out in
  the change summary and in the audit doc so it is read as a reveal, not a regression. It also means
  the *first* run after deploy is the moment to eyeball the number against the audit's table.
- **`status()` gets slower**: it now diffs DB-only scopes too, and `_db_hashes` serializes + hashes
  every lesson in each. Locally that is 272 lessons instead of 152 → strictly more work on an
  admin-only read path → measure the endpoint before/after; if it becomes unpleasant, cache per
  request (never persist a hash — contract §3).
- **Someone reads `unmanaged` as "orphaned, delete it"** → The spec states the opposite explicitly
  and contract §7 forbids deletion in sync; the action offered is `sync_to_pool` only.
- **The `e2e-learner-*` scopes become visible.** ~46 single-lesson test technologies exist in the dev
  DB (audit F8); the union will report them as unmanaged and inflate the count on dev machines.
  Decision: do **not** add a name filter in the reporting layer — hiding rows by slug pattern is how
  a reporting surface starts lying again. Clean the dev DB instead (F8, separate).
- **CI gate drift** → It keeps calling `list_pool_scopes`; add an explicit assertion-by-inspection
  task so nobody later "tidies" it onto `list_all_scopes`, which would make a fresh-DB gate start
  reporting unmanaged content that cannot exist there.

## Migration Plan

None required — no schema change, no persisted state, no data movement. Deploy is a normal code
release; rollback is a revert (the previous shape is a strict subset of the new one, so a rolled-back
client keeps working against a new backend).

Verification level per [testing-policy](../../../docs/ops/testing-policy.md): **L1** for the slice
(`test_content_sync.py` + `tsc --noEmit`), then **L2 once** at freeze (full pytest + frontend build +
Docker rebuild, proving the served bundle actually shipped).

## Open Questions

- Should an unmanaged scope's lessons be counted in the `in_sync`-style headline at all, or shown as
  a separate "outside the pool" line in the UI? (Counts are settled by D4; this is a *layout* call
  for the panel, resolvable while implementing.)
- Does production actually hold unmanaged content today? Unknown — the audit measured the local DB
  only. Worth running `/admin/sync/status` on prod right after this ships; the answer also feeds F4.
- `pool_ahead` for an *unmanaged* scope is impossible by construction (no manifest ⇒ no pool
  lessons). Left as an unreachable branch rather than an assertion; revisit if a future pool format
  can list lessons without a manifest.
