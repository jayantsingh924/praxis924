# CCSS Test Plan (v1.0)

The invariant scenarios that must ALWAYS pass. Run this suite before touching CCSS and as the regression
checklist when CCSS v2 work starts. Subsystem: [content-synchronization](../subsystems/content-synchronization.md) ·
Rules: [Developer Contract](../ccss-developer-contract.md).

## Automated — `app/tests/test_content_sync.py` (13 tests, sqlite, no live stack)

Run: `cd backend && uv run python -m pytest app/tests/test_content_sync.py -q`

| # | Invariant scenario | Test |
|---|--------------------|------|
| 1 | **In Sync** — DB built from the pool → every lesson `in_sync` | `test_in_sync` |
| 2 | **Pool Ahead** — in pool, not DB | `test_pool_ahead` |
| 3 | **DB Ahead** — in DB, not pool | `test_db_ahead` |
| 4 | **Diverged** — both sides differ | `test_diverged` |
| 5 | **Diverged is not bulk-selectable** — `selectable:false`, `manual_review` | `test_diverged_is_not_bulk_selectable` |
| 6 | **API contract frozen** — `/sync/diff` + `/sync/status` shapes, incl. `selectable`/`recommended_action` | `test_response_schema_is_frozen` |
| 7 | **Selective pull + verify** — only the selected lesson syncs; others untouched | `test_apply_pull_selected_and_verified` |
| 8 | **Selective push + merge** — only the selected lesson written to the pool | `test_apply_push_selected_merges_only_selection` |
| 9 | **Verify failure (forced)** — an apply that can't converge → `verified:false` (drives 409) | `test_verify_fails_when_apply_cannot_converge` |
| 10 | **Authoring default is safe** — `CONTENT_AUTHORING_ENV` defaults false | `test_authoring_env_defaults_false` |
| 11 | **Production Push = 403** — push rejected when not authoring | `test_push_forbidden_in_production` |
| 12 | **Capabilities reflect env** — `{can_pull, can_push, environment}` | `test_capabilities_reflect_environment` |
| 13 | **History recorded + listed** — one `sync_run` per apply, correct fields | `test_sync_run_recorded_and_listed` |

**History append-only** (Contract §11) is enforced by *design*, not a test: only `record_sync_run` (insert) and
`list_sync_runs` (read) exist — there is no update/delete path, and none may be added. A PR that adds one fails review.

## Manual — CCSS v1 Release Checklist (needs the running app)

**UI integration**
- [ ] Repoint legacy "N new lessons" badge → `/sync/status`
- [ ] Remove old Markdown-sync wiring (keep Markdown export as "share externally")
- [ ] Background status refresh

**Visual — authoring env**
- [ ] In Sync · Pool Ahead · DB Ahead · Diverged render distinctly
- [ ] Selective sync (checkboxes only on selectable) · Pull · Push
- [ ] Verify success · Verify failure (forced)

**Visual — production env**
- [ ] Push disabled/hidden · Pull works · capability endpoint reflected · environment chip correct

**Responsive:** [ ] Desktop [ ] Tablet [ ] Mobile   **Theme:** [ ] Dark [ ] Light (if applicable)

**Docs cross-links verified:** [ ] ADR 0016 [ ] Developer Contract [ ] Subsystem overview [ ] this test plan

## Final freeze

When every box above is checked: **CCSS v1.0 — Stable · Architecture: Frozen · Implementation: Complete ·
Release: Verified.** After that, v1 changes are bug-fixes only; new capability = a CCSS v2 ADR.
