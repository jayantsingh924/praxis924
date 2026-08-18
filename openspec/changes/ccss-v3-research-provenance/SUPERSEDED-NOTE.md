# Note: §9 (Markdown pool quarantine) is superseded — do not re-implement

Added 2026-08-14 by `harden-forward-content-promotion` during its investigation phase. This does
not edit `tasks.md`'s checkboxes (that file represents a decision already made) — it's a pointer
for whoever eventually applies this change.

**§9 of this change's `tasks.md` ("Quarantine the Markdown pool") is superseded by F3**, applied
2026-08-14 (see `docs/plans/f3-legacy-pool-routes-investigation.md` and
`docs/project-plan.md`'s F3 entry), which shipped a different, stricter version of the same
outcome:

| §9 task | What §9 proposed | What F3 actually shipped instead |
|---|---|---|
| 9.2 | Remove the admin Export/Import-pool actions and their endpoints (or gate behind a legacy flag) | The four `/admin/pool/*` routes now unconditionally return `410 LEGACY_POOL_ROUTE_DEPRECATED`; the admin UI's Export/Import buttons and pending-content banner were removed entirely |
| 9.3 | Fix `SEED_POOL_DIR` to point at `import_content_pool` (the canonical JSON importer), or refuse the configuration | **Deliberately preserved as-is** — still calls the legacy `pool_service.import_pool` — so a deployment already relying on `SEED_POOL_DIR` pointed at a Markdown-shaped directory keeps working unchanged. Explicitly documented as a decision, not an oversight |
| 9.1, 9.4, 9.5 | Prove no dependants, assert `slot_key=NULL` can't be created through any routine path, mark `openspec/specs/content-pool/` + ADR 0005 historical | Not directly touched by F3 (F3 focused on the HTTP surface); still open if this change is ever applied for the parts F3 didn't cover |

**If this change (`ccss-v3-research-provenance`) is applied:** skip 9.2/9.3 as written — they
describe a design F3 already superseded with a stricter, already-shipped mechanism. Re-doing them
differently (e.g., actually removing `pool_service.py` or changing `SEED_POOL_DIR`'s behavior)
would contradict a decision already made and documented. 9.1/9.4/9.5 may still be worth doing as
originally scoped, since F3 didn't address them.

Sections 0-8 (provenance serialization and production-authoring policy) are **unaffected** by
this note and remain exactly as scoped in this change's own `proposal.md`/`design.md`/`tasks.md`.
