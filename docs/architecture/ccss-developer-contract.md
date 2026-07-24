# CCSS — Developer Contract (implementation invariants)

Companion to [ADR 0016](../decisions/0016-canonical-content-synchronization-system.md). The ADR explains
*why the architecture is this way*; this document is the short list of rules a developer must not break
when touching any part of the Canonical Content Synchronization System. If a change would violate one of
these, it is wrong — revisit the design, don't bend the rule.

| # | Invariant | Why | How it's enforced |
|---|-----------|-----|-------------------|
| 1 | **The canonical serializer is the ONLY serializer.** `services/content_serialization.py` is the single place a lesson becomes its faithful form. Export, the Diff Engine, import-validation and future conflict detection all call it. | Two serializers silently drift; then a pool built by one and diffed by the other reports false changes. | `export_content_pool` imports it; regression asserts a re-export is byte-for-byte identical to a committed pool. Never inline a second serializer. |
| 2 | **The frontend NEVER computes sync state.** It renders exactly what `/sync/diff` and `/sync/status` return — including `state`, `selectable`, and `recommended_action`. It never decides what is `pool_ahead`, what is selectable, or what an item's action is. | One backend, many clients (web, mobile, CLI). Logic in the UI means each client drifts. | Backend supplies every decision field; the UI is a pure presentation layer. Code review rejects sync logic in the frontend. |
| 3 | **Hashes are DERIVED, computed on demand — never persisted.** No `content_hash` column. If persistence is ever added for scale it stays derived: auto-regenerated on every write, never authoritative, never hand-set. | A stored hash goes stale the day a write path forgets to update it; content is the only source of truth. | No migration exists. Any future column must regenerate on write and carry a test proving it can't go stale. |
| 4 | **Every apply is followed by Verify.** An apply is not "done" until counts → hashes → re-diff all pass and a `sync_runs` row is written. | Silent partial writes corrupt the pool↔DB relationship invisibly. | Slice 4 (`Verify` module); the apply endpoints return the verification result, and a failure marks the history row FAILED. |
| 5 | **Sync NEVER publishes.** CCSS moves content between Git and the DB; it never flips `status` (`draft ↔ published`). Publishing is a separate, human, milestone-gated decision. | Conflating "in the DB" with "visible to learners" makes an internal sync a public go-live by accident. | Import runs at a caller-chosen `status` (default `draft`) and stops; no CCSS code path sets `published`. |
| 6 | **API contracts are ADDITIVE-ONLY.** `/sync/*` response shapes may gain keys, never rename or remove them. | A mobile/CLI client pinned to today's shape must keep working. | `test_content_sync.test_response_schema_is_frozen` fails the build if a key is renamed/removed. |
| 7 | **Deletion is never part of sync.** "In the DB, not in the pool" is `db_ahead`, not "delete". Removing curriculum is a separate, guarded, soft-delete maintenance flow. | Learner progress attaches to content; the everyday sync path must be incapable of destroying it. | The Diff Engine has no `deleted` state and no delete apply; deletion lives outside CCSS. |

**Rule of thumb:** the Diff Engine decides *everything* about sync state and actions; the frontend paints it;
the apply layer only moves what was selected and then verifies. Keep those three responsibilities separate.
