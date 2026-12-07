# F3 investigation — legacy `/pool/*` Markdown routes vs the canonical JSON pool

Status: **investigation/design only — no code changed.** Scope per
[`docs/project-plan.md`](../project-plan.md) line 172 (F3, part of the agreed **F3 → F2 → F4**
follow-up sequence to F1) and
[`docs/architecture/content-lifecycle-audit.md`](../architecture/content-lifecycle-audit.md) §2 (F3
finding) and §6 item 2.

## 1. What `/pool/*` actually does today

Four admin routes, all backed by `backend/app/services/pool_service.py`:

| Route | Function | What it reads/writes |
|---|---|---|
| `GET /admin/pool/export` | `export_pool` | Zips **Markdown + quiz YAML** built from the DB |
| `POST /admin/pool/import` | `import_pool` | Reads an uploaded zip, expects `technology.json` / `framework.json` / `*.md` files |
| `POST /admin/pool/import-dir` | `import_pool` | Same reader, pointed at `default_pool_dir()` = `content_pool/` |
| `GET /admin/pool/scan` | `scan_pool_dir` | Same directory traversal, filtered to `*.md`, drives the admin "pending content" badge |

`import_pool` skips every file that isn't `*.md`
(`pool_service.py:380`), and `scan_pool_dir` applies the identical filter (`pool_service.py:482`).

This is a **second, older content-pool mechanism** (the original DevPedia-style export), separate
from the canonical JSON pool (schema v2) that `export_content_pool.py` / `import_content_pool.py` /
`content_sync.py` (CCSS) actually use.

## 2. Why it mismatches the canonical JSON pool

The real `content_pool/` directory today holds **30 JSON files and exactly one `.md`**
(`content_pool/README.md`) — `manifest.json`, `lessons.json`, `sections.json`, `exercises.json`,
`learning-paths.json` per scope, no `technology.json` / `framework.json` anywhere. `pool_service.py`
was written for the old Markdown+YAML shape and was never updated when the canonical serializer
(`content_serialization.py`) and CCSS sync (`content_sync.py`) replaced it as the real source of
truth ([ADR 0015](../decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md)).

Both mechanisms share the same on-disk directory name (`content_pool/`) and the same admin UI
concept ("content pool"), which is why they read as one system when they are two incompatible
formats.

## 3. Where "silent 0" comes from

`scan_pool_dir` walks `content_pool/` looking for `*.md` files to report as pending imports. Since
the directory has none (bar the README), every scan returns `total_new: 0, frameworks: 0` —
indistinguishable from "nothing pending" even though the same directory holds 152 lessons in the
canonical format that CCSS (`/admin/sync/status`) correctly reports as `147 in_sync · 5 diverged`.
Live proof already captured in the audit:

```
GET /admin/pool/scan   → root: /app/content_pool | exists: true | total_new: 0 | frameworks: 0
GET /admin/sync/status → in_sync: 147 · diverged: 5   (same directory, 152 lessons)
```

`import_pool` / `import-dir` fail the same way: they silently import nothing and return an
all-zero stats object rather than erroring, so both the scan-driven "pending content" notification
and a manual "Import from pool" click report success on a no-op.

## 4. Re-point, deprecate, or remove/quarantine?

**Recommendation: deprecate with an explicit, typed refusal — do not silently re-point, and do not
delete outright yet.**

- **Re-pointing is wrong.** The legacy routes read/write a fundamentally different shape
  (Markdown + quiz YAML, no `slot_key`, no exclusions, no section score/rounds — see ADR 0010/0013).
  Making them transparently read canonical JSON would mean either (a) silently changing their
  contract underneath existing callers, which is worse than the current silent-zero because it
  looks like the same feature doing something different, or (b) writing a second export/import
  serializer to keep Markdown as an interchange format nobody asks for anymore.
- **Outright removal now is premature.** `export_pool`/`import_pool` are still reachable via
  documented CLIs (`app/scripts/{export,import,validate}_pool`) and `SEED_POOL_DIR` (see §6) —
  removing the service functions would break those without a design decision on what replaces
  them.
- **Deprecate the routes/UI, keep the functions for now, make failure loud.** Concretely:
  1. `GET /admin/pool/scan` and `POST /admin/pool/import-dir`/`import` should return a **coded
     4xx** ("this pool is canonical JSON v2; use `/sync/pull` / `/sync/status`") instead of a
     silent all-zero success, exactly as the audit's own recommendation states
     (§6 item 2: "a silent zero is worse than a 400").
  2. Remove the Export/Import buttons and the pending-content badge from the admin Technologies
     page (`frontend/src/app/admin/page.tsx`) in favor of the existing `SyncPanel` (CCSS), which
     already reads the real pool correctly.
  3. Leave `export_pool`/`import_pool`/`pool_service.py` themselves in place as a legacy
     Markdown+YAML interchange utility (their CLI form may still be useful for one-off
     DevPedia-style exports), but undocument them from the "content pool" admin flow so they stop
     being discoverable as *the* pool mechanism.

This is a design recommendation, not a decision — flagging for confirmation before any
implementation ticket is opened.

## 5. UI/API callers depending on these routes today

- **Frontend, live and user-facing:** `frontend/src/app/admin/page.tsx` (admin → Technologies
  page) calls all four via `adminService` (`admin-service.ts:710-723`):
  - `exportPool()` → Export button (downloads `content_pool.zip`)
  - `importPool(file)` → file-picker Import button
  - `importPoolDir()` → "Import from pool" button (pointed at `content_pool/` in the container)
  - `scanPool()` → drives the "pending content" notification/badge shown on page load
  These are **not dead code** — they're active buttons and a badge on a page admins visit.
- **Backend CLIs:** `app/scripts/export_pool.py`, `app/scripts/import_pool.py`,
  `app/scripts/validate_pool.py` — documented entry points in CLAUDE.md's content-pool section,
  independent of the admin UI.
- **Startup seeding:** see §6 — `SEED_POOL_DIR` at app boot.
- **Not affected:** CCSS (`/admin/sync/*`), CI's content gate
  (`app/scripts/ci_content_gate.py`), and `export_content_pool.py`/`import_content_pool.py` — all
  of these already use the canonical JSON path and are unrelated to `pool_service.py`.

## 6. Is `SEED_POOL_DIR` tied to the same legacy mechanism?

**Yes — directly.** `backend/app/main.py:105-109`, on startup:

```python
if settings.SEED_POOL_DIR and os.path.isdir(settings.SEED_POOL_DIR):
    from app.domains.curriculum.services.pool_service import import_pool
    stats = import_pool(db, settings.SEED_POOL_DIR)
```

This calls the **exact same** `pool_service.import_pool` (the `*.md`-only Markdown+YAML reader) as
`POST /admin/pool/import-dir`. It is opt-in (empty string by default in `core/config.py:247`) and
currently unused in this repo's own `content_pool/` (which is canonical JSON), but any deployment
that sets `SEED_POOL_DIR` to a Markdown-shaped directory relies on this same legacy path — so any
F3 change that touches `pool_service.import_pool`'s behavior or signature must account for this
startup caller too, not just the four HTTP routes.

## 7. Files/code paths implementation would touch

- `backend/app/services/pool_service.py` — `export_pool`, `import_pool`, `scan_pool_dir` (behavior
  to gate/deprecate; kept as a utility per §4)
- `backend/app/api/v1/admin.py` — the four `/pool/*` route handlers (add coded-4xx deprecation
  response)
- `backend/app/main.py:105-109` — `SEED_POOL_DIR` startup seeding call site (decide whether it
  keeps using the legacy importer or is also deprecated/documented as legacy-only)
- `frontend/src/domains/curriculum/api/admin-service.ts:710-723` — `exportPool`/`importPool`/`scanPool`/
  `importPoolDir` client methods
- `frontend/src/app/admin/page.tsx` — Export/Import buttons, scan-driven pending-content state
  (`scan`, `refreshScan`, `handleImportDir`, `handleImportPool`, `handleExportPool`) and their UI
  (Download/Upload/Inbox icons, lines ~30-100 and their render block)
- `backend/app/scripts/{export_pool,import_pool,validate_pool}.py` — CLI wrappers around the same
  service functions; update docs/CLI help if the service is formally marked legacy
- `docs/features/content-pool.md` — likely needs a note distinguishing "legacy Markdown export/CLI
  utility" from "canonical JSON pool + CCSS sync" if it doesn't already
- **Not to touch for F3:** `content_serialization.py`, `content_sync.py`,
  `export_content_pool.py`/`import_content_pool.py`, `ci_content_gate.py` — these are the correct,
  unaffected canonical path

## Separate finding (not part of F3) — record only

**200 `javascript/core` duplicate draft/pending lessons.** Surfaced by F1, created in 20-lesson
bursts on 2026-08-13 06:51→08:35 UTC (duplicate slugs `-4`, `-10`), from repeated syllabus
generation on one path. This needs its own cleanup task and is **not** to be mixed into F3's
scope — F3 only made it visible.

---

**Summary for decision:**
- **Current behaviour:** `/pool/*` is a second, obsolete Markdown+YAML pool mechanism that
  silently no-ops against the real (canonical JSON) `content_pool/` directory, both for
  import/import-dir (silent no-op success) and scan (silent zero, breaking the pending-content
  notification). It has live frontend callers (admin Technologies page) and a startup seeding
  path (`SEED_POOL_DIR`) sharing the same importer.
- **Recommended F3 design:** deprecate the routes with a coded 4xx pointing at `/sync/*`, remove
  their UI surface in favor of the existing `SyncPanel`, keep `pool_service.py` itself as an
  undocumented-from-the-main-flow legacy CLI utility, and flag `SEED_POOL_DIR` as depending on
  that same legacy utility so it isn't broken as a side effect.
- **Files to touch when implementing:** listed in §7 above.
