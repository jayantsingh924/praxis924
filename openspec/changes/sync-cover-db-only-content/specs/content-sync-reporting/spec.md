## ADDED Requirements

### Requirement: Sync reporting covers every scope in the pool OR the database

CCSS reporting SHALL compare the union of scopes present in the canonical pool and scopes present in
the database. A scope that exists only in the database MUST appear in reporting; it MUST NOT be
silently omitted because the pool has no `manifest.json` for it.

The existing pool-only enumeration MUST remain available unchanged for callers that legitimately
mean "the scopes the pool ships" (the CI content gate), so this requirement adds an enumeration; it
does not redefine the old one.

#### Scenario: A database-only scope is reported
- **WHEN** the database holds lessons under a technology/domain for which the pool has no `manifest.json`
- **THEN** `/admin/sync/status` includes that scope in its `scopes` list and counts its lessons

#### Scenario: A pool-only scope is still reported
- **WHEN** the pool ships a scope with no corresponding rows in the database
- **THEN** that scope is reported exactly as before, with its lessons counted as `pool_ahead`

#### Scenario: The pool-only enumeration is unchanged for the CI gate
- **WHEN** the CI content gate enumerates scopes to validate the pool artifact
- **THEN** it receives only scopes that have a pool `manifest.json`, and its result is unaffected by database-only content

### Requirement: `unmanaged` is a distinct state from `db_ahead`

A lesson whose scope has no pool manifest SHALL be reported with state `unmanaged`. A lesson that is
missing from a pool scope the pool *does* know SHALL keep state `db_ahead`. The two MUST NOT be
merged, because "the pool has never heard of this domain" and "this one lesson is newer than the
pool" call for different operator decisions.

`unmanaged` is a reporting distinction, not a capability limit: pushing an unmanaged scope is
technically supported, since the push path creates the scope directory and writes a full manifest.

#### Scenario: Lesson in a pool-known scope but absent from the pool
- **WHEN** a scope has a pool manifest and the database holds a lesson the pool lacks
- **THEN** that lesson's state is `db_ahead` with `recommended_action: sync_to_pool`

#### Scenario: Lesson in a scope the pool has never seen
- **WHEN** the database holds a lesson in a scope with no pool manifest
- **THEN** that lesson's state is `unmanaged`, distinct from `db_ahead`, and it is counted under `counts.unmanaged`

#### Scenario: Each reported scope states whether the pool manages it
- **WHEN** a client reads `/admin/sync/status`
- **THEN** every scope entry carries `managed: true` when a pool manifest exists for it and `managed: false` when it does not

### Requirement: Unmanaged content prevents a "synced" verdict

The `synced` verdict SHALL be true only when `pool_ahead`, `db_ahead`, `diverged` **and**
`unmanaged` are all zero. Content that exists outside the canonical pool MUST NOT be reportable as
synchronised.

#### Scenario: Unmanaged content forces synced false
- **WHEN** all pool-known scopes are `in_sync` but the database holds unmanaged lessons
- **THEN** `synced` is `false`

#### Scenario: A fully canonical environment still reports synced
- **WHEN** every scope is present in both the pool and the database and every lesson hashes equal
- **THEN** `synced` is `true` and `counts.unmanaged` is `0`

### Requirement: Unmanaged content is not bulk-selectable in this version

`unmanaged` artifacts SHALL be reported with `recommended_action: sync_to_pool` and
`selectable: false`. First-time canonicalisation of a whole domain is a deliberate human act, and
the everyday bulk-select path MUST NOT be able to sweep an entire never-canonicalised domain into
the pool in one action.

#### Scenario: Unmanaged artifacts refuse bulk selection
- **WHEN** a client reads a diff containing an `unmanaged` artifact
- **THEN** that artifact reports `selectable: false` while still reporting `recommended_action: sync_to_pool`

#### Scenario: Explicit push of an unmanaged scope remains possible
- **WHEN** an authoring environment pushes explicitly named lessons from a scope with no pool manifest
- **THEN** the push proceeds, creating the scope's pool files, because selectability governs bulk UI selection only — not the apply API

### Requirement: The backend decides every reporting field

Clients SHALL render `state`, `selectable`, `recommended_action`, `managed` and all counts exactly
as returned. No client may infer a state, decide selectability, or compute the `synced` verdict.
Adding a state MUST therefore be accompanied by client rendering for it, so an unrecognised state
can never reach a client's state lookup.

#### Scenario: Client renders a state it did not compute
- **WHEN** the backend reports an artifact with state `unmanaged`
- **THEN** the admin sync panel renders a label and styling for it without deriving the state or its action

#### Scenario: No client-side state derivation
- **WHEN** reviewing client code for sync
- **THEN** it contains no logic that decides what is `unmanaged`, `db_ahead`, `pool_ahead` or `diverged`

### Requirement: Reporting response shapes change additively

`/admin/sync/status` and `/admin/sync/diff` responses SHALL only gain keys; existing keys MUST keep
their names and meanings. When a key is added, the frozen-schema test MUST be updated in the same
change so the addition is reviewed rather than absorbed silently.

#### Scenario: Existing keys survive
- **WHEN** a client pinned to the previous response shape reads status or diff
- **THEN** every key it already depended on is present with unchanged meaning

#### Scenario: Added keys are reviewed
- **WHEN** `counts.unmanaged` and per-scope `managed` are introduced
- **THEN** the frozen-schema test's expected key sets are updated in the same change, and the test passes

### Requirement: Reporting never mutates content or sync state

This capability is read-only. Reporting SHALL NOT import, export, publish, delete, or write pool
files, and MUST NOT alter `apply_pull` / `apply_push` behaviour or the conditions under which they
are permitted.

#### Scenario: Reading status changes nothing
- **WHEN** `/admin/sync/status` or `/admin/sync/diff` is called any number of times
- **THEN** no database row and no pool file is created, modified or deleted

#### Scenario: Discovering unmanaged content triggers no export
- **WHEN** reporting newly reveals unmanaged lessons
- **THEN** no pool file is written for them until a human explicitly pushes
