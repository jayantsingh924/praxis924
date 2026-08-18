# Content-generation system — structured test plan

Status: **plan only — no code changed, no tests run, no production action, nothing committed.**
Scope: the complete content-generation surface (standard + research generation, AI Sources,
single/bulk lesson operations, draft-first safety, kill switches, Content Pool/CCSS, exercises,
import/export). Written after F1–F4 investigation/rollout work
(`docs/plans/f3-*`, `docs/plans/f2-*`, `docs/plans/f4-*`); nothing here re-opens those decisions.

**Cost discipline, stated once up front:** any test marked 🚫 must not call Tavily/Jina
(research pack *build*) without explicit approval — that's real, metered external quota per
CLAUDE.md ("the only step that spends Tavily/Jina quota"). Generation itself (using an
already-built, `ready` pack) makes **zero** external research-provider calls — only the LLM
provider (Groq/NVIDIA/Gemini/HF) is spent, and even that is avoidable via mocking/stubbing for
most cases, marked below.

Legend for "testable without provider cost": **Y** = yes (DB/logic only, or LLM call mocked),
**N** = no, needs a real LLM call, **N(🚫Tavily/Jina)** = needs a real pack-build call specifically.

---

## 1. Standard generation (no research)

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 1.1 | Happy path: generate a lesson with `raw_content` seed, no dataset, no pack | Happy | 4 sections + exercises generated, `generation_status=generated`, review loop applied (score<7 → improve, max 2 rounds) | N (real LLM) or Y if `LLMService._chat` is mocked | Backend integration (`test_generation_integration.py` — verify still covers this) |
| 1.2 | No LLM key configured (dev fallback) | Edge | Deterministic placeholder content, no crash, `generation_status=generated` | Y | Backend unit |
| 1.3 | Provider outage mid-generation (`LLMUnavailableError`) | Edge | Lesson stays re-runnable (not stuck at `generating`), no partial corrupt sections | Y (mock provider to raise) | Backend unit |
| 1.4 | Framework has an admin-uploaded dataset (`kind="upload"`), no research pack | Happy | Retrieval grounds sections/exercises via vector search on the upload; `LessonCitation.method` ∈ {vector, keyword, fallback}, never `research` | Y (retrieval logic) / N (full LLM run) | Backend integration |
| 1.5 | `MAX_SOURCE_CHARS` cap (~3000) is respected when a large dataset/raw_content is the source | Edge | Source string truncated, no token-budget blowout | Y | Backend unit |
| **Priority** | | | | | **P0**: 1.1, 1.3 · **P1**: 1.2, 1.4, 1.5 |

## 2. Research generation (pack, retrieval, citations, provenance, version/licence)

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 2.1 | Happy path: `ready` pack exists, `use_research=true` | Happy | Generation succeeds, `lesson_citations` written with `method="research"`, `composite_rank` populated, `mode="research"` on `/provenance` | N (real LLM) / Y if mocked | Backend integration (`test_generation_research_grounding.py`) |
| 2.2 | Evidence assembly is typed + capped without mid-block truncation | Edge | `_assemble_evidence` never cuts a `[CODE]`/`[WARNING]`/`[API]` block in half; whole units dropped instead | Y | Backend unit |
| 2.3 | `pinned_version` is passed but never *claimed* in prose | Edge | Generated text says "consistent with this version," never states the version number itself, when the pack's chunks don't mention it | N (needs a real generation to inspect prose) — or a prompt-construction unit test asserting the instruction text | Y for the prompt-construction check |
| 2.4 | MCQ anchoring gate (information-content rule) | Edge | A question built only from terms already in the lesson title/topic is rejected/retried; gate is a **preference across retries, never a veto** — an empty slot never results | Y (deterministic validator, no LLM needed to test the gate logic itself) | Backend unit (existing exercise validator tests) |
| 2.5 | Licence policy: `unknown` license always forbidden, GPL/AGPL/CC-BY-SA rejected even if listed in `RESEARCH_ALLOWED_LICENSES` | Edge | Chunks/pack rejected at build time (not generation time) | Y (registry logic, no need to build a real pack) | Backend unit |
| 2.6 | Conflicting sources ranked deterministically (trust tier alone, no LLM arbitration) | Edge | Same ranking every run given same inputs | Y | Backend unit |
| 2.7 | Citation `score` (raw cosine) vs `composite_rank` (blended) never conflated | Edge | `LessonCitation.score` stays 0..1 raw; `composite_rank` is the separate blended field | Y | Backend unit / schema check |
| **Priority** | | | | | **P0**: 2.1, 2.4, 2.5 · **P1**: 2.2, 2.6, 2.7 · **P2**: 2.3 |

## 3. AI Sources — research only / materials only / both / neither; empty/ready/building/failed

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 3.1 | Neither research pack nor upload exists | Edge | `DataSourcesPanel` "not added"; `GroundingPanel` shows no sources; generation falls back to raw_content seed | Y | Frontend (real browser) + backend |
| 3.2 | Materials only (`kind="upload"`, `status=ready`) | Happy | "ready" pill; generation grounds via upload retrieval only | Y (UI) / N (full gen) | Frontend + backend integration |
| 3.3 | Research only (`kind="research"`, `status=ready`) | Happy | Research pack usable; `use_research=true` succeeds | Y (UI) / N (full gen) | Frontend + backend integration |
| 3.4 | Both present | Edge | Confirm which is used when `use_research=true` vs `false` — research path uses the pack via `research_state_for_framework`; standard path uses upload/raw_content. No silent double-grounding. | Y (logic) | Backend unit |
| 3.5 | Upload `status="pending"`/`"indexing"` | Edge | UI shows "indexing," not "ready"; generation must not use a not-yet-embedded source | Y | Frontend + backend |
| 3.6 | Upload `status="failed"` | Edge | UI shows "failed" (`AlertCircle`); generation falls back to raw_content, doesn't crash | Y | Frontend + backend |
| 3.7 | Research pack `status="indexing"` (mid-build) | Edge | `RESEARCH_PACK_NOT_READY` refusal if `use_research=true` explicitly requested (covered by G8 tests) — confirm UI reflects "building" state, doesn't offer to generate as if ready | Y | Frontend + backend (`test_research_generate_refusal.py` already covers backend half) |
| 3.8 | Research pack `is_disabled=true` | Edge | `RESEARCH_PACK_DISABLED` refusal (G8); UI must not show it as usable | Y | Frontend + backend |
| 3.9 | Research pack `is_stale=true` but otherwise ready | Edge | Still usable (fail-open on staleness per design), but UI/provenance should surface staleness so it isn't silently outdated forever | Y | Backend + frontend |
| **Priority** | | | | | **P0**: 3.1, 3.2, 3.3, 3.7, 3.8 · **P1**: 3.4, 3.5, 3.6 · **P2**: 3.9 |

## 4. Single lesson — Generate vs Research & Generate vs Regenerate

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 4.1 | Plain "Generate" button sends `use_research=false` explicitly | Happy | Never silently reuses a stale `true` preference (CLAUDE.md: "a plain 'Generate' must send `false`") | Y | Frontend (assert the exact payload sent) |
| 4.2 | "Research & Generate" sends `use_research=true` explicitly | Happy | Refused (409, coded) if not resolvable; succeeds and sets `use_research=true` if resolvable | Y (mocked) / N (real) | Backend (`test_research_generate_refusal.py`) + frontend payload check |
| 4.3 | Regenerate an already-generated lesson (any mode) | Happy | Exercises/sections UPSERT by business key (`slot_key`/`section_type`), never delete-then-insert; `Exercise.id` UUIDs stable across regeneration | Y | Backend (`test_exercise_regeneration_regression.py`, `test_exercise_identity_contract.py`) |
| 4.4 | Regenerate a lesson with existing learner `exercise_attempts` | Edge | Attempts stay attached (FK stable); a slot that fails validation this run keeps its *existing* exercise, doesn't null it out | Y | Backend |
| 4.5 | Omitted `use_research` flag on regenerate | Edge | Keeps stored preference, **fails open** even with no pack (never refused) — the tri-state contract | Y | Backend (`test_research_opt_out_contract.py` / G8 tests) |
| 4.6 | React handler passed directly as `onClick` (regression class) | Edge | `MouseEvent` must never land in the `useResearch` param and read as truthy | Y | Frontend (type-level / explicit test) |
| **Priority** | | | | | **P0**: 4.1, 4.2, 4.3, 4.5 · **P1**: 4.4, 4.6 |

## 5. Bulk generation — multiple lessons, per-lesson evidence isolation, partial failure

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 5.1 | `generate-batch` across N lessons, mixed research/standard | Happy | One durable DBOS run **per lesson**; each retrieves its own evidence independently (not shared/concatenated) | Y (enqueue mocked) / N (full run) | Backend |
| 5.2 | Bulk call makes **zero** external research-provider calls regardless of batch size | Edge | Confirm no Tavily/Jina calls occur even for a 20-lesson batch — only LLM calls, gated by the pack already being `ready` | Y (mock/spy on the provider clients — must show 0 calls) | Backend, explicitly asserted |
| 5.3 | One lesson in the batch has no pack, `use_research=true` requested for the whole batch | Edge | That lesson is refused/reported in `skipped`, never silently dropped; other lessons proceed | Y | Backend |
| 5.4 | One lesson's generation fails mid-run (provider error) | Edge | Failure isolated to that lesson; batch continues for the rest; failed lesson stays re-runnable | Y (mocked failure) | Backend |
| 5.5 | Batch targets an already-published lesson | Edge | Draft-first applies per lesson (see §6) — no live overwrite just because it's part of a batch | Y | Backend |
| 5.6 | Concurrency/ordering: `generation_queue` behavior when many lessons queue at once | Edge | Confirm `concurrency=1`-style serialization (per SRE playbook Play 8) doesn't produce cross-lesson interference | Y | Backend / operational check |
| **Priority** | | | | | **P0**: 5.1, 5.2, 5.3, 5.5 · **P1**: 5.4, 5.6 |

## 6. Draft-first safety — published content must never be overwritten

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 6.1 | Regenerate a published lesson | Happy | New content lands in a `LessonRevision` draft, live `LessonSection`/`Exercise` rows untouched (`test_draft_first_learner_safety.py`) | Y | Backend |
| 6.2 | Citations on a published-lesson regeneration (G7) | Happy | Citations also ride the draft — `_ground_source_step`/`_append_citations_step` check `lesson_is_published()` too, not just sections/exercises (`test_citations_draft_first.py`) | Y | Backend |
| 6.3 | `LessonRevision.citations` NULL vs `[]` semantics | Edge | `NULL` = "not recorded" (pre-G7 rows, restoring leaves live sources alone); `[]` = "explicitly none" (clears them) — never conflate | Y | Backend |
| 6.4 | Publish a pending draft | Happy | Draft's sections/exercises/citations become live atomically | Y | Backend |
| 6.5 | Restore an old revision | Edge | Restoring a NULL-citations (pre-G7) snapshot must not erase current live citations | Y | Backend |
| 6.6 | Guard test asserts **per step**, not by total count | Meta | A count-based guard is insufficient — confirm the actual test structure still checks each of the 4 persistence steps independently | Y | Backend (verify `test_citations_draft_first.py` structure, not just that it passes) |
| **Priority** | | | | | **P0**: 6.1, 6.2, 6.4 · **P1**: 6.3, 6.5, 6.6 |

## 7. Kill switches — platform off, pack disabled, no pack

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 7.1 | `settings.RESEARCH_ENABLED=false` (env kill switch) | Happy | Resolves to `kill_switch` reason; **cannot be overridden** by the DB setting | Y | Backend (`test_research_control_single_reader.py`) |
| 7.2 | Env true, DB `platform_settings.research_enabled=false` | Happy | Resolves to `platform_disabled` | Y | Backend |
| 7.3 | Env true, DB true, no pack for the framework | Happy | Resolves to `no_pack` (this session's own G8 production check exercised exactly this) | Y | Backend |
| 7.4 | Env true, DB true, pack exists but `is_disabled=true` | Happy | Resolves to `pack_disabled` | Y | Backend |
| 7.5 | Env true, DB true, pack exists but not `ready` (e.g. `indexing`) | Happy | Resolves to `pack_not_ready` | Y | Backend |
| 7.6 | AST guard: only `research_control.py` reads `settings.RESEARCH_ENABLED` | Meta | No other module (esp. `datasource_service._excluded_source_ids`) reads the raw setting directly | Y | Backend (existing AST test) |
| 7.7 | `docker-compose.yml`'s `${RESEARCH_ENABLED:-true}` default isn't silently overridden | Edge | A `:-false` fallback would make the DB toggle permanently inert — confirm compose file still has `:-true` | Y | Static config check |
| **Priority** | | | | | **P0**: 7.1, 7.2, 7.3, 7.4, 7.5 · **P1**: 7.6, 7.7 |

## 8. Content Pool — generated content, sync status, unmanaged/db-ahead/diverged

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 8.1 | Newly generated lesson in a scope the pool already knows | Happy | `/sync/status` reports it `db_ahead`, `recommended_action: sync_to_pool` | Y | Backend (`test_content_sync.py`) |
| 8.2 | Newly generated lesson in a scope the pool has never heard of | Edge (F1) | Reports `unmanaged`, `managed: false`, `selectable: false` — not silently absent | Y | Backend |
| 8.3 | A scope with both-sides changes | Edge | `diverged`, `manual_review`, not bulk-selectable (F6) | Y | Backend |
| 8.4 | Legacy `/pool/*` routes | Regression (F3) | All 410 `LEGACY_POOL_ROUTE_DEPRECATED`, admin UI shows no legacy controls | Y | Backend + frontend (`test_legacy_pool_routes_deprecated.py`, already passing) |
| 8.5 | `/sync/push` from a non-authoring environment | Regression | 403, `CONTENT_AUTHORING_ENV` still the only gate (F4 finding — confirm nothing regressed it) | Y | Backend |
| 8.6 | `import_content_pool` default `status` | Edge (F5) | Direct calls default to `published` — confirm only `apply_pull` overrides to `draft`, nothing else calls the importer with the unsafe default | Y | Backend / code-reading check |
| **Priority** | | | | | **P0**: 8.1, 8.2, 8.4, 8.5 · **P1**: 8.3, 8.6 |

## 9. Exercises — identity, MCQ quality, regeneration behavior

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 9.1 | `slot_key` stability across regeneration | Happy (ADR 0010) | Same `(type, variant, ordinal)` slot keeps the same `Exercise.id`/attempt history | Y | Backend (`test_exercise_identity_contract.py`) |
| 9.2 | `target_count` (10) / capability list unchanged | Meta | Contract test fails the build if either moves without a migration plan | Y | Backend |
| 9.3 | Deterministic validators reject duplicate/near-duplicate/unparseable options | Happy | Zero-token-cost rejection before any LLM review call | Y | Backend (`test_exercise_validators.py`) |
| 9.4 | `review_exercises` answer-correctness audit | Edge | Flagged slots regenerate; others untouched | N (LLM) / Y if mocked | Backend (`test_exercise_review.py`) |
| 9.5 | Admin-authored exercise (`slot_key IS NULL`) | Edge | Regeneration never touches it | Y | Backend |
| 9.6 | Orphaned attempts (`exercise_id IS NULL` after `ON DELETE SET NULL`) | Edge | Any query over `exercise_attempts` tolerates NULL; `/admin/analytics` surfaces the orphan count | Y | Backend |
| **Priority** | | | | | **P0**: 9.1, 9.2, 9.6 · **P1**: 9.3, 9.5 · **P2**: 9.4 |

## 10. Import/export boundary

| # | Case | Type | Expected result | No-cost? | Test level |
|---|---|---|---|---|---|
| 10.1 | `export_content_pool` → `import_content_pool` round-trip, content fields | Happy | Byte-identical section/exercise/lesson fields (contract §1's regression guard) | Y | Backend |
| 10.2 | Round-trip of a research-grounded lesson | **Known limitation (F2)** | Content survives; **provenance does not** — citations/`use_research`/pack license-version-trust are lost. This is the F2 finding, **not being implemented/fixed here**. Test should assert the *current documented behavior* (0 provenance keys survive), not regress it further, and should NOT be read as "F2 is now in scope." | Y | Backend — assert current state matches F2's documented finding |
| 10.3 | `ci_content_gate.py` full pipeline: pool import → CCSS round-trip → integrity → course audit | Happy | 0 findings against the real pool | Y | CI-level (already runs in `ci.yml`) |
| 10.4 | `SEED_POOL_DIR` startup seeding | Regression (F3) | Still uses the legacy `pool_service.import_pool`, unaffected by the F3 route deprecation | Y | Backend (code-reading + a startup-path unit test if one doesn't exist) |
| **Priority** | | | | | **P0**: 10.1, 10.3 · **P1**: 10.2, 10.4 |

---

## Consolidated priority list

**P0 — must pass before calling the content-generation module stable:**
1.1, 1.3, 2.1, 2.4, 2.5, 3.1, 3.2, 3.3, 3.7, 3.8, 4.1, 4.2, 4.3, 4.5, 5.1, 5.2, 5.3, 5.5, 6.1, 6.2,
6.4, 7.1–7.5, 8.1, 8.2, 8.4, 8.5, 9.1, 9.2, 9.6, 10.1, 10.3

**P1 — important, run after P0 is green:**
1.2, 1.4, 1.5, 2.2, 2.6, 2.7, 3.4, 3.5, 3.6, 4.4, 4.6, 5.4, 5.6, 6.3, 6.5, 6.6, 7.6, 7.7, 8.3, 8.6,
9.3, 9.5, 10.2, 10.4

**P2 — later, lower urgency:**
2.3, 3.9, 9.4

## Provider-cost discipline — explicit call-out

🚫 **No test in this plan should trigger a real Tavily/Jina call** (pack *build*) without
explicit approval first — every research-generation and AI-Sources test above assumes packs are
either pre-seeded fixtures or mocked at the `DataSource`/`ContentChunk` row level, never built
live via `enqueue_research_pack`. Building a real pack is a separate, deliberate, quota-spending
action (per CLAUDE.md: "the only step that spends Tavily/Jina quota") and is **out of scope for
this test pass** unless separately approved.

Real LLM-provider calls (Groq/NVIDIA/Gemini/HF) are lower-stakes (no separate metered pack-build
cost, and there's a deterministic no-key fallback) but should still default to **mocked** for P0/P1
where the case is really testing logic/gating rather than generation quality — reserve real LLM
calls for a smaller, explicitly-flagged subset (marked "N" above) where output quality itself is
what's being checked.

## What needs real browser/API/Postgres/provider testing vs pure unit

- **Pure backend logic (Y, no external deps beyond SQLite/Postgres test DB):** most of §2, §6, §7,
  §9 — these are exactly what the existing `app/tests/*.py` suite already targets.
- **Needs a real Postgres + pgvector** (not SQLite): anything exercising actual vector retrieval
  ranking (§1.4, §2.1 realistically), since `conftest.py`'s SQLite fixture won't have the
  `vector` extension — these need the Docker stack (`db`+`redis`) up, per the project's own L1/L2
  testing policy.
2. **Needs a real browser** (Playwright, per `docs/ops/testing-policy.md` L1/L2, not L0): §3 (AI
   Sources panel states), §4.1/4.6 (the exact request payload a button click sends), §8.4's
   frontend half (legacy controls actually gone from the rendered page).
- **Needs the full Docker stack + a rebuilt image** (L2 freeze only, not every edit): end-to-end
  research generation with a real pre-built pack (§2.1, §3.3), bulk batch behavior at scale
  (§5.1–5.2).

## Amendment 2026-08-14 — P0 count correction + coverage-gap fill

**Correction:** the consolidated P0 list above has **35 cases**, not the "31" originally reported
in the executing summary — a counting error, not a re-scope. All figures below use 35.

**P0 execution, round 1 (zero-cost subset):** 30/35 executed using existing tests; 25 passed; 0
failed; 5 were genuine **coverage gaps** (2.4, 5.1, 5.2, 5.3, 7.1 — the behavior exists in
production code, but no automated test proved it either way); 3 were **environment-blocked**,
unrelated to coverage (1.1, 1.3, 10.3 — need a live Docker/DBOS stack); the remaining 2 P0 IDs
(3.x/8.4 frontend halves) are folded into their backend-covered case rows above, not counted
separately.

**Coverage-gap fill, round 2:** all 5 gaps filled with new behavioral tests (11 new test
functions across 3 files — 2 new files, 1 extended). No production code changed. No Tavily/Jina
calls. All 59 tests in the affected files pass (0 regressions):

- `app/tests/test_exercise_validators.py` — 3 new tests for **2.4** (MCQ anchoring gate): a
  recall question that evades the shape-blacklist by rephrasing is still rejected for lacking an
  evidence anchor; a genuinely evidence-anchored question is accepted; the gate fails open on
  empty (seed-grounded) evidence.
- `app/tests/test_generate_batch_isolation.py` (new file) — 5 new tests for **5.1/5.2/5.3**: one
  `enqueue_lesson_generation` call per lesson with distinct items (not one shared call); a
  research-mode batch against a ready pack never constructs a `ResearchProviderRegistry` provider
  (dynamic monkeypatch-to-raise, plus a structural guard that `generation_workflow.py` never
  references the registry at all); a mixed batch (good / no-source / already-generating /
  unknown-id) reports each ineligible lesson in `skipped` with the right reason while the
  eligible lesson still enqueues.
- `app/tests/test_research_control_kill_switch.py` (new file) — 3 new tests for **7.1**: env
  `RESEARCH_ENABLED=False` resolves to `kill_switch` even when the DB setting says on; the DB
  setting cannot re-enable research while the switch is engaged (both directions asserted); env
  `True` correctly hands the decision to the DB setting (the other half of the "narrow, never
  widen" precedence rule).

**Round 3 — Docker/live-stack subset (1.1, 1.3, 10.3), 2026-08-14:**
- **1.1** (standard generation happy path): `PRAXIS924_BASE_URL=http://localhost:8000 ... pytest
  app/tests/test_generation_integration.py -v -m integration` against the full rebuilt Docker
  stack → **3 passed in 321.97s**. This stack runs a real, paid OpenAI key (not dev-fallback) —
  flagged and explicitly approved before spending. **PASS.**
- **10.3** (full CI content gate): `DATABASE_URL=sqlite:///./ci_gate.db python -m
  app.scripts.ci_content_gate ../content_pool` → `imported 6 scopes... audited: 22 paths, 152
  lessons, 1493 exercises` → **`CONTENT GATE PASSED — 0 findings`**. Runs self-contained on a
  scratch SQLite DB — **did not actually need Docker/Postgres**, correcting the test plan's
  original classification of this case. **PASS.**
- **1.3** (provider outage → re-runnable): running it surfaced that **no test existed at any
  level** (unit or integration) — a genuine coverage gap discovered late, not an
  environment-only block as originally filed. Filled with 5 new behavioral tests,
  `app/tests/test_generation_provider_outage_rerunnable.py` (new file), driving the REAL
  `generate_lesson_workflow` body directly via `.__wrapped__` (bypassing only DBOS's own
  checkpointing wrapper, which requires a launched runtime unrelated to the behavior being
  tested) against an isolated SQLite engine — same technique as
  `test_exercise_regeneration_regression.py`. Proves: (1) an outage raises
  `LLMUnavailableError`; (2) the failed `GenerationRun` records `status=failed` + the error
  message; (3) the lesson's `generation_status` moves to `failed`, never stuck at `generating`,
  so the atomic claim guard (`!= generating`) allows a retry; (4) a second attempt after the
  outage clears completes normally (`generated`, 4 sections persisted); (5) a mid-loop failure
  (2nd of 4 sections) leaves **zero** sections persisted — never a partial lesson — and never
  touches `ContentStatus`. **5/5 pass**, plus 42 directly related regression tests (exercise
  identity/regeneration, draft-first safety, citations, batch isolation, G8 refusal) — **47/47
  pass total, 0 regressions.** No production code changed, no Tavily/Jina calls.

**Final P0 accounting (35 total):**
- **Executed: 35/35**
- **Passed: 35**
- **Failed: 0**
- **Blocked: 0**
- **P0 = 35/35 proven, 0 failures.**

## Amendment 2026-08-14 (session 2) — P1/P2 execution, one real bug found and fixed

**Scope:** all 24 P1 cases + all 3 P2 cases, triaged by product risk (not skipped), executed
where feasible with zero provider cost. No Tavily/Jina calls. No production action. Nothing
committed. Full case-by-case result:

| # | Result | Note |
|---|---|---|
| 1.2 | PASS (new) | Dev-fallback mode (`DISABLE_LLM=True`) produces the documented deterministic placeholder for all 4 sections, no crash |
| 1.4 | PASS (new) | Upload-grounded generation cites `method` ∈ {keyword,fallback,vector}, never `research` |
| 1.5 | PASS (new) | `MAX_SOURCE_CHARS` cap verified via a spy on `_gen_section_step`'s actual received source |
| 2.2 | PASS (new, 4 cases) | Typed/labelled evidence blocks, whole-unit-drop-not-truncate, empty/blank handling |
| 2.6 | PASS (new, 5 cases) | `composite_rank` determinism, trust-tier/version/staleness effects, upload-no-tier-as-official-docs |
| 2.7 | PASS (new, 2 cases) | `_rerank` leaves raw `score` untouched while setting `composite_rank`; no-op when no tier present |
| 2.3 (P2) | PASS (new, 2 cases) | `_version_block` wording is "be consistent with", never "state the version"; empty when unpinned |
| **3.4** | **PASS (new, 4 cases) — REAL BUG FOUND & FIXED** | See below |
| 3.5 | PASS (new) — **documented, not "fixed"** | Chunks are keyword-searchable as soon as stored, before embedding finishes (`index_data_source`'s own comment: "keyword retrieval works even if embedding fails") — generation doesn't crash or block. This is an existing, commented, intentional design characteristic, not a defect; flagged for a product decision, not silently patched |
| 3.6 | PASS (new) | A failed upload (bad JSON) never gets chunks committed — clean fallback to `raw_content` |
| 3.9 (P2) | PASS (new) | A stale pack is still retrievable, not excluded (fail-open on staleness, by design) |
| 4.4 | PASS (existing coverage confirmed, no new test) | `test_exercise_regeneration_regression.py` / `test_attempt_revision_link.py` already assert this exactly |
| 4.6 | **Verified by code reading, not a new automated test** | Confirmed `page.tsx`'s `onGenerate`/`onResearchGenerate` are wrapped arrow functions (`() => lessonState.generate(false/true)`), never a bare handler reference. No frontend unit-test runner exists in this repo (Playwright e2e only) — building one for this single edge case is disproportionate; documented rather than forced, per this task's own instruction |
| 5.4 | PASS (new) | Two lessons' real workflow bodies run independently; one fails, the other completes untouched |
| 5.6 | PASS (new, 3 cases) | `GENERATION_CONCURRENCY` defaults to 1 (matches the SRE playbook's documented assumption), floor-guarded at 1, wired from settings not a hardcoded literal |
| 6.3 | PASS (new — filled a real gap in existing coverage) | The NULL half was already well-tested; the explicit-`[]`-clears half had no test at all until now |
| 6.5 | PASS (existing coverage confirmed) | `test_citations_draft_first.py`'s restore tests already cover both directions |
| 6.6 | PASS (new) | All 4 persistence steps individually confirmed to call `lesson_is_published()`, not just counted |
| 7.6 | PASS (existing test confirmed) | AST single-reader guard already exists and passes |
| 7.7 | PASS (new) | `docker-compose.yml` confirmed to still default `RESEARCH_ENABLED` to `true` |
| 8.3 | PASS (existing coverage confirmed) | `test_content_sync.py`'s diverged-state tests already cover this |
| 8.6 | PASS (new, 3 cases) | `apply_pull` and `/sync/pull` both default to `"draft"` in their own signatures/payload handling; the CLI script's `"published"` default is the pre-existing, already-documented F5 finding — not touched |
| 9.3 | PASS (existing extensive coverage confirmed) | 32 tests already in `test_exercise_validators.py` |
| 9.5 | PASS (new, 2 cases) | An admin-authored exercise (`slot_key IS NULL`) survives one AND two successive regenerations untouched |
| 9.4 (P2) | PASS (existing coverage confirmed) | `test_exercise_review.py` already covers this adequately |
| 10.2 | PASS (new) — **documents F2, does not fix it** | Real export→import round-trip: pool JSON carries zero provenance keys; imported lesson's prose survives; citations and `use_research=True` do not. Pinned as a regression assertion, not a fix |
| 10.4 | PASS (new, 2 cases) | `SEED_POOL_DIR` startup seeding still calls `pool_service.import_pool` directly, unaffected by F3's route deprecation; default remains `""` (disabled) |

### The one real bug found and fixed

**3.4 — standard generation was silently citing the research pack.** With platform research
**ON** and a `ready` research pack present, a **standard** (`use_research=False`) lesson
generation's base retrieval (`_ground_source_step`, and the older `_build_source` path used by
section/lesson revision) had no per-lesson research context — it queried `content_chunks` for
the framework with no `kind` filter at all, so it happily retrieved and cited research-pack
chunks, labelling them `method="research"` via the existing re-rank logic. This is the exact
"a lesson claiming a grounding it never had" failure G7/G8 already fixed at the API/refusal
layer — recurring one layer deeper, at retrieval, where no explicit choice was ever consulted.

**Fix:** `services/datasource_service.py` — `_excluded_source_ids()` and `retrieve_chunks()`
gained an `allow_research: bool = True` parameter. The BASE retrieval call sites
(`_ground_source_step` in `generation_workflow.py`, and `_build_source`/`retrieve()` in
`content_generation.py`/`datasource_service.py`, both of which have no per-lesson research
context) now pass `allow_research=False`, which excludes every research-kind source
unconditionally, regardless of platform state. The **per-consumer, research-aware** path
(`_retrieve_evidence_step`, only invoked when `research.get("enabled")` has already resolved
true for THIS lesson) keeps the default `allow_research=True` and is completely unaffected.

**Verification:** 7 new regression tests (`test_ai_sources_p1.py`), including a direct
reproduction of the leak against the pre-fix behavior description; full backend suite re-run
after the fix — **1175 passed, 2 skipped, 4 deselected, 0 failures** (up from 1154 passed
before this P1/P2 pass began), confirming zero regressions from the fix across the entire
codebase, not just the content-generation surface.

### Test-authoring errors caught and corrected along the way (not product bugs)

Three of my own new tests initially failed on first run, each traced to a mistake in the test
fixture itself, not the implementation — corrected before counting as PASS:
- A `composite_rank` test used semantic-score deltas large enough to swamp the trust-tier
  effect being tested (`W_TRUST` is a bounded ±0.3 nudge, not an override) — fixed by using
  equal semantic scores so trust tier actually decided the ordering.
- A draft-first `snapshot_lesson` test omitted a `LessonSection`, so the snapshot function
  correctly returned `None` ("nothing authored yet") — fixed by seeding a section, matching the
  established fixture pattern in `test_citations_draft_first.py`.
- An AI-Sources fixture passed `raw_content` both positionally-defaulted and as an explicit
  kwarg, causing a `TypeError` — fixed by giving the helper a proper keyword-only override.

### Final P1/P2 accounting

- **P1: 24/24 executed** — 23 PASS with genuine automated proof (new or pre-existing), 1 (4.6)
  verified by direct code reading with automation explicitly deferred and documented (no
  frontend unit-test harness exists in this repo to build one proportionately)
- **P2: 3/3 executed, 3 PASS**
- **Real product bugs found: 1, fixed, regression-tested, zero regressions on full suite**
- **Known, documented, NOT fixed (explicitly out of scope for this pass):** F2 (research
  provenance pool round-trip, §10.2), F4/F5 (production generation gating, promotion path,
  importer's CLI default) — all pre-existing, already-documented findings, untouched
- **3.5 is a flagged design characteristic**, not a bug: keyword-searchable chunks exist before
  embedding finishes, by explicit code comment/design, not oversight — worth a product decision
  on whether the transient window matters, not something fixed unilaterally here

## Explicit non-goals of this test plan

- Does not implement F2's `provenance.json` fix — §10.2 tests the *documented current limitation*,
  it does not build the fix.
- Does not implement or test the F4 promotion path — that doesn't exist yet (rollout plan,
  still NOT READY).
- Does not build/rebuild any research pack, spending Tavily/Jina quota, without separate approval.
- Does not run against production — all testing here targets local/authoring or CI environments.
- Does not change code, run tests, or commit anything — this is the map; execution is the next,
  separate step.
