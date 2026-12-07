# Subsystem: Canonical Content Synchronization System (CCSS)

**Version:** v1.0 (Stable) · **ADR:** [0016](../../decisions/0016-canonical-content-synchronization-system.md) ·
**Rules:** [Developer Contract](../ccss-developer-contract.md)

A one-page orientation. Read this to understand *what CCSS is and who owns what*; read the ADR only when you
need the *why*, and the Developer Contract before you change any of it.

## What it does

Keeps the Git-versioned **`content_pool/`** (the canonical source of truth) and the working **database** (a
runtime projection) in sync — like `git status` for curriculum. An admin sees what differs, previews it, and
applies only what they select; every apply is verified, and every apply is recorded.

## The governance boundary (memorize this)

| Actor | Role |
|-------|------|
| **Git** | canonical record of the curriculum |
| **Authoring env** | *creates/updates* canonical artifacts (may push DB → pool; a human commits to Git) |
| **Production env** | *consumes* canonical artifacts only (pull Git → DB; **push is 403**) |
| **Database** | runtime projection, rebuilt from the pool |
| **CCSS** | the synchronization *mechanism* — never a version-control system itself |

## The pipeline (each stage single-responsibility)

```
Canonical Serializer   domains/curriculum/services/content_serialization.py   one faithful form of a lesson (the ONLY serializer)
        │
Hash                   domains/curriculum/services/content_hash.py            derived, computed on demand — never persisted
        │
Scope enumeration      domains/curriculum/services/content_sync.py            list_pool_scopes = pool only (the CI gate's meaning)
        │                                                  list_all_scopes  = pool ∪ DB (what REPORTING uses)
Diff Engine            domains/curriculum/services/content_sync.py            pool-hash vs db-hash → in_sync/pool_ahead/db_ahead/
        │                                                  unmanaged/diverged, + backend-decided selectable
        │                                                  + recommended_action
Status                 GET /admin/sync/status              directional drift summary (the badge)
        │
Preview                GET /admin/sync/diff  +  SyncPanel   pure-renderer diff; UI decides nothing
        │
Apply                  POST /admin/sync/pull | /sync/push   selected only; push is authoring-only (403 in prod)
        │
Verify                 (inline, mandatory)                  counts→hashes→re-diff must converge, else 409
        │
History                sync_runs + GET /admin/sync/history  observational, append-only; NEVER on the apply path
```

## Non-negotiables (full list in the Developer Contract)

- One serializer; the frontend never computes sync state; hashes are derived not stored.
- **Reporting enumerates pool ∪ DB** (`list_all_scopes`), so DB-only content is reported as
  `unmanaged` rather than omitted. `list_pool_scopes` keeps meaning "the scopes the pool ships" —
  `ci_content_gate` depends on that, do not unify them. (Audit finding F1: enumerating the pool alone
  hid 200 of 352 live lessons while the badge reported a partial count with nothing saying so.)
- Every apply returns a **verification result** (200 verified / 409 not-converged) — never a bare 200.
- **Only authoring envs write the pool**, enforced in the backend (`CONTENT_AUTHORING_ENV`), never just the UI.
- Push **never runs git** — it writes local files; a human commits.
- History **observes, never controls**; it is **append-only**; a history-write failure never fails a sync.
- Sync **never publishes** (`draft ↔ published` is a separate concern) and **never deletes**.

## Where things live

- Backend: `domains/curriculum/services/content_serialization.py`, `content_hash.py`,
  `content_sync.py`; routes in `domains/curriculum/api/admin.py` (`/admin/sync/*`);
  model `SyncRun` in `domains/curriculum/models/content.py`; flag `CONTENT_AUTHORING_ENV`.
- Frontend: `domains/curriculum/components/admin/SyncPanel.tsx` (pure renderer) + `domains/curriculum/api/admin-service.ts` (`sync*`).
- Tests: `app/tests/test_content_sync.py` (states, schema-freeze, selective apply, verify, authoring guard, history).

## v2 (future ADR, not patches to v1)

True 3-way conflict detection (`synced_hash` baseline), rollback *execution* (v1 stores rollback metadata
only), per-section/exercise granularity, distributed authoring, dry-run applies.
