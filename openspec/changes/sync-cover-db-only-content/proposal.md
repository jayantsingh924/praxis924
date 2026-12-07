## Why

CCSS enumerates what to compare from the **pool directory** (`list_pool_scopes` looks for
`manifest.json`), so a technology/domain that exists only in the database is never diffed at all —
it is not reported as `db_ahead`, it is *omitted*. Measured on the live local stack
([content-lifecycle-audit](../../../docs/architecture/content-lifecycle-audit.md), finding F1):
**120 of 272 live lessons (44%) are outside every sync surface**, while `/sync/status` cheerfully
reports "147 in_sync · 5 diverged" — a number a reader has no way to know is a partial count.

This is the foundational gap of that audit: while the comparison itself is incomplete, the effects
of F2 (provenance loss), F3 (legacy pool routes) and F4 (production authoring) cannot be measured
honestly, because the denominator is wrong. Combined with "the DB is on the root volume and there
are no scheduled backups" (CLAUDE.md), those 120 lessons exist in exactly one place and no surface
says so.

## What Changes

- **Scope enumeration becomes the union of pool scopes and DB scopes.** A new
  `list_all_scopes()` returns pool ∪ DB; `list_pool_scopes()` keeps its exact current meaning and
  callers (the CI content gate depends on "scopes the pool ships").
- **New lesson/scope state `unmanaged`** — content in the DB whose scope has no pool manifest, i.e.
  the pool has never heard of it. Deliberately *not* folded into `db_ahead`: `db_ahead` means "the
  pool knows this scope and this one lesson is newer", and collapsing the two hides exactly the
  signal this change exists to surface. (Capability is not the distinction —
  `apply_push`/`_merge_into_pool` already `makedirs` the scope and writes a full manifest, so an
  unmanaged scope *is* pushable.)
- **`unmanaged` blocks the `synced` badge and counts as pending.** `synced` becomes
  `pool_ahead + db_ahead + diverged + unmanaged == 0`. A badge reading "synced" while 120 lessons
  sit outside the pool is false, and reporting truthfully is the whole point of the change.
- **`unmanaged` is reported but NOT bulk-selectable in v1** (`recommended_action: sync_to_pool`,
  `selectable: false`). Pushing a whole never-canonicalised domain is a first-canonicalisation
  decision — a human picks the moment; the everyday bulk-select path must not sweep 120 lessons
  into Git in one click.
- **Response shapes gain keys additively** (contract §6): `counts.unmanaged`, and each scope entry
  gains `managed: bool`. `test_response_schema_is_frozen` asserts exact key-set equality, so it is
  updated deliberately as part of this change — the freeze test is the mechanism for reviewing an
  additive change, not an obstacle to route around.
- **Frontend renders the new state, never derives it** (contract §2): `SyncState` /`SyncCounts`
  types, `STATE_META` and the pending-count helpers gain `unmanaged`. An unknown state currently
  indexes `STATE_META` to `undefined` and crashes the panel, so this is required, not cosmetic.

Explicitly **out of scope** (and not to be smuggled in): no change to `apply_pull` / `apply_push`
behaviour, no auto-export on generation, no publishing changes, no deletion path, no provenance in
the serializer (that is F2's decision, and it re-keys every lesson hash), no gating of generation
by environment (F4). This change only makes the report complete.

**Not breaking:** every existing key keeps its name and meaning. The `synced` boolean can flip
`true → false` on a DB that has unmanaged content — that is the corrected reading, not a contract
break.

## Capabilities

### New Capabilities
- `content-sync-reporting`: what CCSS reports about the pool↔DB relationship — which scopes are
  compared, the lesson/scope state vocabulary (`in_sync` / `pool_ahead` / `db_ahead` / `diverged` /
  `unmanaged`), how `synced` is computed, and the rule that the backend decides every state,
  action and selectability while clients only render them. (CCSS has no spec today; this change
  specifies the reporting half only — apply/verify/history stay unspecified here.)

### Modified Capabilities
<!-- None. `content-pool` covers the legacy DevPedia export/import surface (F3's territory) and
     `admin-content` covers content CRUD; neither states a requirement about pool↔DB sync
     reporting, so no existing requirement changes. -->

## Impact

- **Backend:** `app/services/content_sync.py` (`list_all_scopes`, `_STATE_POLICY`, `diff_scope`,
  `status`), `app/api/v1/admin.py` (`/admin/sync/status`, `/admin/sync/diff` — read-only, no
  signature change).
- **Tests:** `app/tests/test_content_sync.py` — the frozen-schema test is updated; new coverage for
  a DB-only scope, for `unmanaged` not being selectable, and for `synced` going false.
- **CI:** `app/scripts/ci_content_gate.py` calls `list_pool_scopes` and `status()` against a DB
  built *from* the pool, where union == pool. It must stay green and keep using `list_pool_scopes`.
- **Frontend:** `src/domains/curriculum/api/admin-service.ts` (`SyncState`, `SyncCounts`),
  `src/domains/curriculum/components/admin/SyncPanel.tsx` (`STATE_META`, `changedCount`, pending count, stat
  tiles).
- **Docs:** `docs/architecture/ccss-developer-contract.md` (the state vocabulary and what
  "additive-only" permitted here), `docs/architecture/subsystems/content-synchronization.md`,
  and F1's row in `docs/architecture/content-lifecycle-audit.md`.
- **Operationally:** the admin sync badge will start reporting a large pending count on any
  environment with DB-only content. That is the intended outcome; it is a reveal, not a regression.
