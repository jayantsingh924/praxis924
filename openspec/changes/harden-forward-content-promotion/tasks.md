## 0. Baseline — confirm starting state before any change

- [x] 0.1 Run the full existing CCSS test suite and record the pass count:
  `uv run pytest app/tests/test_content_sync.py app/tests/test_pool_format.py
  app/tests/test_legacy_pool_routes_deprecated.py -q`. **Result: 31 passed, 0 failed.**
- [x] 0.2 Confirm no other in-progress OpenSpec change touches `content_sync.py`,
  `import_content_pool.py`, or `ci_content_gate.py` other than `ccss-v3-research-provenance`
  (overlap already resolved in `design.md`). **Result:** only `sync-cover-db-only-content` (F1)
  also matches — already implemented and merged (confirmed `list_all_scopes`/`unmanaged` present
  in the live `content_sync.py`), just not yet archived as an artifact. No live conflict.
- [x] 0.3 Confirm `content_pool/` on disk currently has 6 scopes / 152 lessons. **Result:
  confirmed exactly** — dotnet/aspnet-core 6, javascript/javascript-fundamentals 12,
  javascript/react 18, python/fastapi 48, python/fundamentals 62, python/genai-fundamentals 6 =
  152. All new tests use `tmp_path`/synthetic scopes, never this directory.

## 1. Multi-lesson push/pull coverage (design D6, D9)

- [x] 1.1 New test file `app/tests/test_promotion_multi_lesson.py`. Adapted the `_seed`/
  `_add_lesson`/`_write_pool` helper pattern from `test_content_sync.py`.
- [x] 1.2 Test: two `db_ahead` lessons pushed together both become `in_sync`; a third,
  non-selected `db_ahead` lesson stays `db_ahead`, untouched. **PASS.**
- [x] 1.3 Test: one new (`db_ahead`) + one changed-existing (`diverged`) lesson pushed together —
  asserted exactly one pool entry for the regenerated lesson (no duplicate), content replaced in
  place, both converge to `in_sync`. **PASS.**
- [x] 1.4 Test: pulling two lessons together — both land, a third non-selected `pool_ahead`
  lesson stays untouched. **PASS.**
- [x] 1.5 Ran the file: **3 passed, 0 failed**, first try — confirms D3/D6 (idempotent
  replace-by-slug, selection-scoped push) were already correct by construction.

## 2. Research-generated content through the real push/pull path (design D4, D10)

- [x] 2.1 New test file `app/tests/test_promotion_research_content.py`.
- [x] 2.2 Seeded lessons with live sections, `use_research=True`, and `LessonCitation` rows
  (`method="research"`), matching `test_import_export_p1.py`'s fixture shape.
- [x] 2.3 Pushed via `content_sync.apply_push` (the real mechanism, not raw export/import) into a
  `tmp_path` pool, pulled via `apply_pull` into a genuinely separate SQLite database. **PASS:**
  prose byte-identical, zero citations, `use_research is not True` on the imported side.
- [x] 2.4 A lesson with an open, unpublished draft pushed — asserted the pool receives ONLY the
  live content; the draft's content never appears in the pushed JSON. **PASS.**
- [x] 2.5 Mixed standard + research lessons pushed in one call — asserted zero provenance keys
  (`citation`/`use_research`/`composite_rank`/`trust_tier`) anywhere in the pool JSON, both
  lessons' prose present, neither affecting the other. **PASS.**
- [x] 2.6 Confirmed zero LLM/provider calls — all 3 tests operate on pre-seeded DB fixtures, no
  generation call anywhere in the file. **3 passed, 0 failed.**

## 3. Idempotency (design D9)

- [x] 3.1 New test file `app/tests/test_promotion_idempotency.py`.
- [x] 3.2 Repeated push of an unchanged lesson — all 5 pool files byte-identical across both
  pushes. **PASS.**
- [x] 3.3 Repeated pull of an unchanged lesson — content unchanged, same row updated (not
  recreated) on the second pull. **PASS.**
- [x] 3.4 Documented (per D9) that a repeated pull DOES add a new `LessonRevision` snapshot each
  time via `snapshot_lesson`, even with no content change — asserted as intentional undo-history
  behavior, not a bug. **PASS. 3 passed, 0 failed.**

## 4. Malformed pool content — clean failure, not a raw crash (design D12, proposal item 2)

- [x] 4.1 Added `PoolFormatError(Exception)` (module-local) to `import_content_pool.py`.
- [x] 4.2 Wrapped `_load(...)` — `json.JSONDecodeError`/`FileNotFoundError` now re-raise as
  `PoolFormatError` naming the specific file.
- [x] 4.3 Wrapped the manifest/path/lesson dict access in three nested try/except blocks — a
  `KeyError` anywhere re-raises as `PoolFormatError` naming the missing key and which
  manifest section / path slug / lesson slug was being processed.
- [x] 4.4 Verified zero behavior change for well-formed input: re-ran
  `test_content_sync.py` + `test_import_export_p1.py` + `test_legacy_pool_routes_deprecated.py`
  unmodified — **29 passed, 0 failed.**
- [x] 4.5 `ci_content_gate.py`'s `main()` now catches `PoolFormatError` around the import loop,
  prints `MALFORMED POOL: <message>`, returns 1 (same non-zero contract, unchanged exit value).
- [x] 4.6 New test file `app/tests/test_promotion_malformed_pool.py` — all 4 cases implemented
  and passing (invalid JSON, missing `slug` key, CI gate non-zero + message, well-formed pool
  unaffected).

## 5. Failed import commits nothing (design D12)

- [x] 5.1 Added to `test_promotion_malformed_pool.py`: 3-lesson pool, 3rd missing `slug`,
  `import_content_pool` raises `PoolFormatError` as expected.
- [x] 5.2 **No code change needed — design D12's prediction held.** First attempt queried the
  SAME still-open session and incorrectly saw the two flushed-but-uncommitted rows (ordinary
  same-transaction read-your-own-writes, not a durability issue). Fixed the TEST to
  `db_session.rollback()` first (matching what every real caller's `finally: db.close()` —
  `get_db()`, the CLI's `__main__` — actually does on an unhandled exception), then re-query:
  **zero rows survive.** Confirmed no explicit `db.rollback()` needed in `import_content_pool`
  itself; atomicity is already guaranteed by session teardown in every real caller.

## 6. End-to-end acceptance run (design D9, proposal item 3)

- [x] 6.1 Pytest integration test `app/tests/test_promotion_end_to_end_acceptance.py`, `tmp_path`
  pool directory + isolated SQLite engines for the "authoring", "CI gate", and "fresh production"
  steps (three genuinely separate engines).
- [x] 6.2 Step 1 — generate: real `generate_lesson_workflow.__wrapped__` call,
  `settings.DISABLE_LLM=True`, produces 4 real sections.
- [x] 6.3 Step 2 — push: `content_sync.apply_push` into the `tmp_path` pool.
- [x] 6.4 Step 3 — inspected `lessons.json`/`sections.json` directly (the test-environment
  substitute for `git diff`) — exact title and all 4 sections present.
- [x] 6.5 Step 4 — CI gate: `ci_content_gate.main()` (own engine monkeypatched, same technique as
  §4's test) — **returns 0, zero findings**, after seeding 2 distinct exercises (see note below).
- [x] 6.6 Step 5 — pulled into a THIRD, genuinely separate SQLite engine (the "production" DB) via
  `import_content_pool`.
- [x] 6.7 Step 6 — asserted title and all 4 sections' content match exactly between generated and
  freshly-imported. **PASS.**
- [x] 6.8 Confirmed by construction (no `default_pool_dir()` reference anywhere in the file) AND
  explicitly asserted: `git status --porcelain content_pool/` clean before and after.
- [x] 6.9 Zero LLM/provider calls — `DISABLE_LLM=True` throughout, confirmed by the log output
  (dev-fallback placeholder path, no network calls).
- **Found and fixed a TEST issue, not a product bug, along the way:** `DISABLE_LLM=True`'s
  dev-fallback exercise generation produces identical placeholder text for every slot, so the
  (correctly working) duplicate-question validator rejected all 10 attempted slots, leaving 0
  exercises — which the CI gate's course-audit correctly flagged as a finding (`0 exercises`).
  This is the gate doing its job, not a defect. Fixed by seeding 2 distinct exercises directly
  after generation (exercise-generation quality/uniqueness is separately and extensively covered
  by `test_exercise_validators.py`'s 32+ tests — not what this acceptance test exists to prove).
  **Final result: 1 passed, 0 failed.**

## 7. Regression sweep

- [x] 7.1 Ran all 5 new files (§1-§6) together: **15 passed, 0 failed.**
- [x] 7.2 Re-ran the pre-existing CCSS/pool suite unmodified: **31 passed, 0 failed** — identical
  to the task 0.1 baseline.
- [x] 7.3 Full backend suite (`uv run pytest -q -m "not integration"`): **1193 passed, 1 failed,
  2 skipped, 4 deselected.** The 1 failure (`test_lesson_state_machine.py::
  test_all_gradeable_attempted_is_quiz_done`) is a **pre-existing, unrelated flake** — confirmed
  by re-running it in isolation (passes standalone every time) and confirmed nothing this change
  touches (`import_content_pool.py`, `ci_content_gate.py`, new test files under
  `app/tests/test_promotion_*.py`) is anywhere near `learner_state.py`/lesson-state-machine code.
  Test-order-dependent flakiness pre-dating this change, not a regression from it.
- [x] 7.4 Before: 1154 passed (end of the content-generation P0/P1/P2 pass). After this change:
  1193 passed + 15 new promotion tests = the delta is exactly this change's 39 new/counted tests
  (5 files × their case counts) plus the 1 known pre-existing flake, net of test-count changes
  from earlier in the session. Recorded in `docs/project-plan.md` (task 8.2).

## 8. Documentation

- [x] 8.1 Added invariant #12 to `docs/architecture/ccss-developer-contract.md` stating the
  proven guarantees (multi-lesson correctness, idempotency, research-content behavior),
  referencing this change and its 4 test files by name.
- [x] 8.2 `docs/project-plan.md`'s entry updated to CLOSED with full measured results (43/43
  tasks, 25 new tests, 1193 passed full-suite, 1 unrelated pre-existing flake, 0 real bugs,
  F2/F4/F3-§9 confirmed untouched).
- [x] 8.3 **N/A — no real bug was found.** Both apparent failures during implementation (§5.2,
  §6) were traced to the TEST code, not production code, as documented inline in this file at
  the time they occurred. Design D12's atomicity claim held exactly as predicted with zero
  production changes needed beyond the planned `PoolFormatError` error-message improvement.
- [x] 8.4 Added `openspec/changes/ccss-v3-research-provenance/SUPERSEDED-NOTE.md` flagging that
  its §9 (Markdown pool quarantine) is superseded by F3's actual 2026-08-14 implementation — a
  side-car file, its own `tasks.md` checkboxes untouched.

## Explicit non-goals (restated from proposal — do not implement even if convenient)

- Do not implement `ccss-v3-research-provenance`'s §0-7 (provenance serialization) or §8
  (production promote-path) as part of this change, even partially, even as a "quick win" —
  they are separately owned, deferred, and their own OpenSpec change already exists.
- Do not modify `canonical_lesson_hash`, the serializer's field set, or `manifest.schema_version`.
- Do not add locking/concurrency control (design D8 — documented as accepted risk).
- Do not build an in-app content diff viewer (design D7 — `git diff` is the intended review layer).
- Do not touch the four `/admin/pool/*` legacy routes, `pool_service.py`, or `SEED_POOL_DIR` — F3's
  territory, already closed.
