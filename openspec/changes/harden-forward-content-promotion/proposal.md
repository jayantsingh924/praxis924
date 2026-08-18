## Why

The content-generation module closed its own testing pass 2026-08-14 (35 P0 + 24 P1 + 3 P2, all
green, one real bug fixed) with a specific caution attached: **do not bulk-regenerate existing
lessons with research yet**, because the path that gets locally-generated content into
production — `Local Admin → Generate/Research+Generate → Local DB → Push → content_pool/*.json →
Git → CI → Deploy → Pull → Production DB` — has never been verified end-to-end against the
properties an admin actually needs from it.

That path is **not new code to invent**. CCSS ([ADR 0015](../../../docs/decisions/0015-content-pool-is-the-canonical-faithful-curriculum-store.md),
[ADR 0016](../../../docs/decisions/0016-canonical-content-synchronization-system.md)) already
implements upsert-by-business-key push/pull, mandatory inline Verify, Sync History, and a
frozen response contract, and `test_content_sync.py` already proves the core directional states
(`in_sync`/`pool_ahead`/`db_ahead`/`unmanaged`/`diverged`) and single-lesson push/pull
selectivity. What has never been exercised is the SPECIFIC combination this initiative's owner
needs proven before trusting it with real regeneration work:

1. **Multiple lessons pushed together in one call** — every existing push test selects exactly
   one lesson (`test_apply_push_selected_merges_only_selection` pushes `l5` alone, leaving `l6`
   untouched by *not selecting it* — it never asserts what happens when `l5` AND `l6` are pushed
   in the same call).
2. **Research-generated content through THIS path specifically** — content_generation's own P1
   pass (`test_import_export_p1.py`) proved the round-trip using `export_content_pool.py`/
   `import_content_pool.py` directly; nothing has run a research-grounded lesson through
   `apply_push`/`apply_pull` (the actual admin-facing mechanism) even once.
3. **Repeated-push idempotency** — asserted nowhere; assumed from `serialize_db_lesson` being
   deterministic, never checked.
4. **Malformed pool content's failure mode** — `import_content_pool` and `ci_content_gate.py`
   both index the JSON with plain dict access (`manifest["technology"]`, `lesson["slug"]`, …) and
   neither wraps the read in a try/except. A malformed file crashes with a raw `KeyError`/
   `json.JSONDecodeError` rather than a clean, actionable message — CI still correctly fails the
   PR (a crash is a non-zero exit), but with a worse error than a real reader could act on.
5. **One genuine end-to-end acceptance run** — generate locally → push → read the actual `git
   diff` → run the CI content gate → import into a **fresh** database → confirm the result — has
   never been done as a single, deliberate exercise the way the owner describes the pipeline.

Doing this now, before any bulk regeneration, means a defect surfaces on ONE test lesson instead
of on the fiftieth locally-regenerated lesson with nowhere safe to send it.

## What Changes

This is a **verification and targeted-hardening pass**, not a redesign — most of the 12 required
properties are already true by construction and already tested; this change closes the specific
gaps above and turns "already true by construction" into "asserted by a test", plus two small,
safe production-code changes:

1. **New regression tests proving properties 1–3 above** against the real `content_sync.py`
   functions (`apply_push`, `apply_pull`, `verify_scope`) — no new push/pull mechanism, just
   coverage of combinations the existing mechanism was never asked to do before.
2. **Clean failure handling for malformed pool content.** `import_content_pool` gains a single
   wrapping try/except that re-raises a coded, readable error (what file, what key was missing)
   instead of a bare traceback; `ci_content_gate.py` catches it and prints the same message before
   exiting non-zero. **No behavior change for well-formed pools** — this only changes what a
   malformed one reports.
3. **One real end-to-end acceptance script** (`app/scripts/verify_promotion_path.py` or an
   integration test, decided in design D9) that performs the owner's literal pipeline against a
   throwaway technology: generate → push → read the git-diff-equivalent (the pool files actually
   changed, byte-for-byte) → run `ci_content_gate.py` against the result → import into a fresh
   database → assert content matches. Zero-cost: uses `DISABLE_LLM=True`, no research pack build.
4. **Documentation of behaviors that are already correct by design**, so nobody re-derives or
   "fixes" them: a renamed lesson (slug changed) is a new business identity, not an update — by
   design, since slug is identity (CLAUDE.md); sync never deletes a pool-side lesson automatically
   even if its DB row is gone (matches "sync never publishes"/"never deletes" patterns used
   everywhere else in this codebase); the mandatory inline Verify step is the existing mitigation
   for a concurrent edit landing between apply and verify (it re-diffs and reports `ok: false` if
   anything is still unresolved) — not a new mechanism to build.
5. **The forward workflow itself is documented as ten named steps** (design, "Required product
   workflow") mapping directly onto the UI/CLI surfaces that already exist — Generate → Review →
   Sync Status → see DB-ahead/unmanaged/diverged → select → Push → `git diff` → CI gate → Deploy →
   Pull. No new UI is proposed; `SyncPanel.tsx` already implements steps 3–6 and 10.

**Explicitly NOT changed, and NOT re-proposed here** — each already has its own answer elsewhere:

- **Research provenance surviving the pool round-trip** — F2 / `ccss-v3-research-provenance`
  (created 2026-08-13, unarchived, sections 0–7). Deferred by owner decision, 2026-08-14
  (`docs/project-plan.md`). This change's tests assert the CURRENT documented behavior (content
  survives, provenance does not — matching `test_import_export_p1.py`'s existing assertion) and
  do not touch `canonical_lesson_hash`, the serializer's field set, or invent a provenance format.
- **Production-authored content promotion (the reverse direction)** — F4
  (`docs/plans/f4-production-authoring-rollout.md`) and `ccss-v3-research-provenance` §8/D6, which
  already recommends "promotion as a downloadable artefact, not a pool-file write" — the same
  conclusion F4's own rollout plan reached independently. Not implemented here; this change is
  forward-only (authoring → production).
- **The legacy Markdown pool** — `ccss-v3-research-provenance` §9 proposed quarantining it via
  removing the admin buttons/gating `SEED_POOL_DIR`. **F3 already shipped a different, stricter
  version of the same outcome** on 2026-08-14: all four `/admin/pool/*` routes now unconditionally
  return `410 LEGACY_POOL_ROUTE_DEPRECATED`, the admin UI buttons are removed, and
  `SEED_POOL_DIR`'s behavior was deliberately preserved (not "fixed" to read v2 pools — see
  `docs/plans/f3-legacy-pool-routes-investigation.md`). **§9 of `ccss-v3-research-provenance` is
  superseded by F3 and should not be re-implemented** — flagged here and in that change's own
  follow-up so nobody redoes it differently later.
- **Any new research-generation functionality, or a Content Pool format redesign.** Canonical JSON
  (schema v2) remains the only pool format; nothing here touches its shape beyond what
  `ccss-v3-research-provenance` already scoped (and that work stays deferred).

## Capabilities

### New Capabilities
- `content-promotion-verification`: the properties the forward promotion path
  (local generate → push → Git → CI → deploy → pull → production) must hold for both new and
  regenerated lessons, standard and research-generated alike — multi-lesson push correctness,
  idempotency, malformed-content failure behavior, and the end-to-end acceptance contract. CCSS's
  underlying mechanism (ADR 0015/0016) is unchanged; this specifies what must be TRUE of it before
  it is trusted for bulk use.

### Modified Capabilities
None. `content-sync-reporting` (from `sync-cover-db-only-content`) specifies what the diff/status
endpoints report; this change does not alter that contract. `content-provenance-sync` (from
`ccss-v3-research-provenance`) specifies the provenance round-trip; this change explicitly defers
to it rather than modifying it.

## Impact

- **Backend:** `app/scripts/import_content_pool.py` (wrap the read in a coded error), `app/scripts/
  ci_content_gate.py` (catch and print that error before a clean non-zero exit), a new
  `app/scripts/verify_promotion_path.py` (or equivalent test) for the end-to-end acceptance run.
  `content_sync.py` itself is **not modified** — the gaps are in test coverage and error framing,
  not in the sync mechanism.
- **Tests:** new file(s) under `backend/app/tests/` for multi-lesson push, repeated-push
  idempotency, research-lesson-through-apply_push/pull, and malformed-pool-content handling. All
  zero-cost (SQLite, `DISABLE_LLM=True`, no research pack build).
- **CI:** `ci_content_gate.py`'s exit-code behavior on malformed input is unchanged (still
  non-zero); only the printed message improves.
- **Frontend:** none. `SyncPanel.tsx` already implements every UI-facing step this change verifies.
- **Docs:** `docs/project-plan.md` (new tracked initiative, cross-referenced to F2/F3/F4), this
  change's own `design.md` records the ten-step workflow and the "already correct by design"
  findings so they are not re-derived later, and a short addendum to
  `docs/architecture/ccss-developer-contract.md` noting the verified multi-lesson/idempotency/
  research-content guarantees once implemented.
- **Operationally:** none — no behavior visible to an admin changes except a clearer error message
  on a malformed pool file, which only appears in an already-broken state.
