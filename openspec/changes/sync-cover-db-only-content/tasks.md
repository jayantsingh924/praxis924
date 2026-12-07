## 1. Baseline (do this first — it is the before/after evidence)

- [x] 1.1 Record the current `/admin/sync/status` output (counts + scope list) and the per-scope DB
      lesson counts from the audit query, so the reveal can be checked against a known number.
      **Done 2026-08-13:** reported 147 `in_sync` + 5 `diverged` = **152**, `synced: false`, 6 scopes,
      scope keys `{scope, summary}`. Live DB: **352** lessons, of which `javascript/core` holds
      **200** with no pool manifest → 200 outside every sync surface.
      ⚠️ **The absolute number is volatile** — all 200 `javascript/core` lessons were created
      06:51→08:35 UTC that same morning, in bursts of 20, all `draft`/`pending`, duplicate slugs
      (`-4`, `-10`), i.e. repeated syllabus generation on one path. The audit measured 120 at ~07:0x.
      **Acceptance therefore uses the RATIO (reported vs live), not the absolute count.**
      Full capture: scratchpad `f1-baseline.txt`.
- [x] 1.2 Time `/admin/sync/status` — **773 / 805 / 822 ms** (3 runs) over 152 lessons, before.
- [x] 1.3 Confirm `test_content_sync.py` is green before touching it — **14 passed**.
      NB the canonical invocation is `uv run python -m pytest` (CI's form); plain
      `uv run pytest` fails at `conftest.py` with `ModuleNotFoundError: No module named 'app'`
      because it does not put the backend dir on `sys.path`.

## 2. Backend — scope enumeration

- [x] 2.1 Add `list_all_scopes(db, pool_dir=None) -> list[tuple[str, str]]` to
      `app/services/content_sync.py`: sorted union of `list_pool_scopes(pool_dir)` and DB scopes.
      DB side = `Technology ⋈ Domain` where some live `Framework` holds ≥1 live `ContentItem`, with
      `deleted_at IS NULL` on technology, domain, framework and lesson (mirror `_db_hashes`'s filters
      exactly, or the two disagree about what exists).
- [x] 2.2 Leave `list_pool_scopes` completely untouched — same name, same docstring, same behaviour
      (D1). Do not add a flag to it.
- [x] 2.3 Point `status()` at `list_all_scopes`; leave `diff_scope`'s signature alone (it already
      tolerates an empty pool side and an empty DB side).

## 3. Backend — the `unmanaged` state

- [x] 3.1 In `diff_scope`, compute `managed` **once** as "does `<scope>/manifest.json` exist"
      (D2 — not "is the pool hash dict empty", which would mislabel a broken pool scope).
- [x] 3.2 Classify a DB-only lesson as `unmanaged` when `managed` is false and `db_ahead` when it is
      true; add `unmanaged` to the `counts` dict initialisation in both `diff_scope` and `status`.
- [x] 3.3 Add `_STATE_POLICY["unmanaged"] = {"recommended_action": "sync_to_pool", "selectable": False}`
      (D3). Verify the artifact loop still emits every non-`in_sync` state — including the new one.
- [x] 3.4 Include `unmanaged` in the `synced` verdict (D4) and add `managed: bool` to each scope entry
      returned by `status()`.
- [x] 3.5 Re-read `diff_scope`/`status` for any other place that enumerates the four state names
      (dict literals, comprehensions, `for k in total`) and make sure none silently drops the fifth.

## 4. Backend — tests

- [x] 4.1 Update `test_response_digest`-style freeze test `test_response_schema_is_frozen`
      deliberately (D5): expected `summary`/`counts` key sets gain `unmanaged`, the scope-entry key
      set gains `managed`. **Keep it exact-equality** — do not relax it to a superset check.
- [x] 4.2 New test: a DB-only scope (no manifest anywhere) is enumerated and its lessons come back as
      `unmanaged`, counted in `counts.unmanaged`.
- [x] 4.3 New test: a pool-known scope missing one lesson still reports that lesson as `db_ahead`
      (guards against the two states collapsing).
- [x] 4.4 New test: a scope whose `manifest.json` exists but whose `lessons.json` is empty reports
      `db_ahead`, **not** `unmanaged` (the D2 distinction — this is the test that pins the rule).
- [x] 4.5 New test: `unmanaged` artifacts are `selectable: false` with
      `recommended_action: "sync_to_pool"`.
- [x] 4.6 New test: `synced` is false when the only outstanding thing is unmanaged content; and true
      when everything is in both sides.
- [x] 4.7 New test: `list_pool_scopes` still returns pool-only scopes even when the DB holds extra
      ones (protects the CI gate's contract from a future "tidy-up").
- [x] 4.8 Run the slice: `uv run pytest app/tests/test_content_sync.py -q` (L1 — not the full suite).

## 5. CI content gate

- [x] 5.1 Read `app/scripts/ci_content_gate.py` and confirm it still imports and calls
      `list_pool_scopes` (not `list_all_scopes`) — a fresh pool-built DB must not report unmanaged
      content, and the gate's meaning is "the artifact this PR ships is complete".
- [x] 5.2 Add a short comment at that call site stating why it must stay pool-only, so the next
      reader does not "unify" it.
- [x] 5.3 Run the gate locally against the real pool with a scratch DB
      (`DATABASE_URL=sqlite:///./ci_gate.db python -m app.scripts.ci_content_gate ../content_pool`)
      and confirm the verdict is unchanged from before this change.

## 6. Frontend

- [x] 6.1 Add `"unmanaged"` to `SyncState` and `unmanaged: number` to `SyncCounts` in
      `src/domains/curriculum/api/admin-service.ts`; add `managed: boolean` to the scope-entry type. Let `tsc`
      point at every consumer that needs updating.
- [x] 6.2 Add an `unmanaged` entry to `STATE_META` in `SyncPanel.tsx` — a neutral/attention tone,
      **not** the red conflict styling (it is not a conflict), with a label that reads as "outside
      the pool" rather than as an error.
- [x] 6.3 Add a fallback for an unrecognised state so a future backend-added state renders a plain
      label instead of crashing on `undefined.label` (D6 — this renders, it does not derive).
- [x] 6.4 Include `unmanaged` in `changedCount` and both pending sums (`onPending` and the local
      `pending`) so the badge and the panel cannot disagree with `synced`.
- [x] 6.5 Show the count somewhere legible — a stat tile or a line reading "outside the pool" —
      and make sure the panel's copy never suggests deletion as the remedy.
- [x] 6.6 `npx tsc --noEmit` clean; walk the panel at 375px width for the extra tile/row
      (dense-toolbar and no-fixed-height conventions in CLAUDE.md).

## 7. Docs

- [x] 7.1 `docs/architecture/ccss-developer-contract.md`: document the five-state vocabulary and that
      `unmanaged` is reported-but-not-bulk-selectable; note that §6's additive rule was exercised
      here and how the freeze test participates.
- [x] 7.2 `docs/architecture/subsystems/content-synchronization.md`: update the enumeration
      description (pool ∪ DB) and name both functions.
- [x] 7.3 `docs/architecture/content-lifecycle-audit.md`: mark F1's status and record the
      before/after numbers from task 1.1 — the audit is the reason this exists; leave the evidence
      trail intact.
- [x] 7.4 `docs/project-plan.md`: flip this item's checkbox and bump "Last reconciled" (the CLAUDE.md
      maintenance rule) — and add F2/F3/F4 + the research fill-gaps gap as the follow-on sequence.

## 8. Verify and hand over

- [x] 8.1 Compare the new `/admin/sync/status` against task 1.1's baseline: the previously-reported
      152 must be unchanged in their own states, and the 120 must now appear as `unmanaged`. Any other
      movement means something beyond reporting changed — stop and find out why.
- [x] 8.2 Re-time the endpoint against 1.2 and note the delta in the change summary; if it is
      unpleasant, cache per request only — never persist a hash (contract §3).
- [x] 8.3 Confirm nothing was written: no new pool files (`git status` on `content_pool/` is clean),
      and no lesson row changed.
- [x] 8.4 L2 freeze **once**: full `uv run pytest`, frontend build, Docker rebuild as separate
      build/start steps, and prove the code shipped by grepping the running container and the served
      bundle — a started, healthy container is not proof.
- [x] 8.5 State plainly in the summary that the admin badge now reports a large pending count on any
      environment with DB-only content, and that this is the reveal, not a regression.

---

## Results (2026-08-13)

**Reveal, against the task-1.1 baseline:**

| | before | after |
|---|---|---|
| lessons reported | 152 | **352** (whole live catalogue) |
| the previously-reported 152 | 147 `in_sync` · 5 `diverged` | **unchanged** |
| `javascript/core` | absent from the report | **200 `unmanaged`**, `managed: false`, all non-selectable |
| `synced` | false | false (`unmanaged` now blocks it too) |
| `/sync/status` latency | 773 / 805 / 822 ms | 850 / 931 / 944 ms — **+~15% for 2.3× the lessons** |

**Evidence:**
- `test_content_sync.py`: **14 → 20 passed**. Freeze test updated deliberately, still exact-equality.
- CI content gate against the real pool: **PASSED, 0 findings**, 6 scopes / 152 lessons — unchanged.
- `tsc --noEmit` clean; `npm run build` clean; backend + frontend images rebuilt and code presence
  proved inside the running containers (`list_all_scopes` ×3 / `unmanaged` ×11 in the backend;
  `OUTSIDE POOL` in the served admin chunk).
- **Nothing written:** `git status content_pool/` clean; newest DB write (08:35:10) predates the
  deploy — the "20 rows in the last 20 min" seen mid-check was that pre-existing burst inside a
  rolling window, not a write by this change.
- UI at 1440px and 375px: four tiles (`205 PENDING · 147 SYNCED · 200 OUTSIDE POOL · 5 CONFLICTS`),
  violet `OUTSIDE POOL` chips, unmanaged checkboxes disabled, `Select all (0)`, no horizontal
  overflow, no page/console errors.

**Full-suite caveat (task 8.4).** `uv run python -m pytest` = **1088 passed, 5 failed**. All five are
**pre-existing in this working tree and unrelated to this change** — nothing touching `content_sync`:
- `test_research_admin::test_trigger_refuses_loudly_when_the_feature_flag_is_off` and
  `test_research_opt_out_contract::test_pack_resolution_is_gated_on_both_conditions` — stale
  **source-text** assertions looking for `settings.RESEARCH_ENABLED` where the research-control
  refactor deliberately removed it (the single-reader AST guard now forbids it there). These are
  exactly item **R3** in `research-grounding-admin-ui/tasks.md`, already open.
- `test_generation_research_grounding::test_per_consumer_source_is_capped_at_the_same_ceiling` — same
  class: asserts `[:MAX_SOURCE_CHARS]` appears in a function whose source has since changed.
- `test_no_framework_technology_id_references` — the regex guard matches the string
  `Framework.technology_id` inside a **docstring at `admin.py:1476` that exists to say "don't use
  it"**. Not in `HEAD`, so it arrived with other uncommitted work in this tree; the code itself joins
  correctly via `framework.domain.technology`.
- `test_velocity_service::test_weekend_rhythm_is_detected_and_a_stray_day_does_not_join_it` —
  weekday-rhythm expectation, no relation to sync.

⚠️ These five **will fail CI on merge** regardless of this change. They need their own pass; three of
them are the known-stale research assertions, one is a guard false-positive on prose.
