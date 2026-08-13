## 1. Schema — additive, deploys alone

- [x] 1.1 Add to `DataSource` (`models/content.py`): `kind` (`upload` | `research`, default `upload`), `license`, `license_url`, `source_url`, `pinned_version`, `trust_tier`, `allowed_usage`, `retrieved_at`, `is_disabled`, `is_stale`. Every column nullable or with a **`server_default`** declared on the model, not only in the migration.
- [x] 1.2 Add to `ContentChunk`: `evidence_type`, `source_url`, `pinned_version`, `trust_tier`, `topic`, `skill`, `concept` — all nullable so upload chunks stay valid.
- [x] 1.3 Add `composite_rank` to `LessonCitation` and extend the `method` value set to include `research`. Do **not** change the meaning of `score` (raw cosine).
- [x] 1.4 Add `ResearchRun` model (lifecycle `queued → running → completed | failed`, `workflow_id`, `framework_id`, `data_source_id`, `pinned_version`, counts for discovered / admitted / rejected / chunks_stored, `error`). Import it in `main.py` so `create_all` sees it.
- [x] 1.5 Write the Alembic migration for 1.1–1.3 (`ALTER`s — `create_all` cannot do these). Backfill existing `data_sources` rows to `kind = 'upload'`. If the migration also touches the `ResearchRun` table, guard it with an inspector `has_table` check (CD starts the backend before migrations, so `create_all` wins the race).
- [x] 1.6 Verify migration-vs-`create_all` parity: build one schema each way and diff the three altered tables — a Python-side `default=` without `server_default=` produces divergent schemas from the same model.
- [x] 1.7 Add research settings to `core/config.py` + `.env.example`: `RESEARCH_ENABLED` (default off), `SEARCH_PROVIDER` (default `tavily`), `FETCH_PROVIDER` (default `jina`), `TAVILY_API_KEY`, `JINA_API_KEY`, `GITHUB_TOKEN` (for the licenses API), per-provider timeout, per-pack chunk ceiling, allowed-license list. Secrets in `.env` only, never committed.

> **Group 1 status: implemented, CI verification PENDING.**
> Verified locally: migration applied on the ALTER path, `create_all` ↔ Alembic parity
> PASS on all four tables, `LessonCitation.score` semantics unchanged, backend healthy
> with no DuplicateTable/DuplicateColumn/UndefinedColumn, alembic head `c7a3e15b9d24`.
> NOT verified: the unit suite, including `test_exercise_identity_contract.py`. `pytest`
> is absent from the runtime image and its venv has no `pip`, so it cannot run here —
> do NOT record these as passing until CI runs them.

## 2. Source registry and license gate

- [x] 2.1 Create `services/source_registry.py`: trust tiers (official docs 100, RFC 95, official GitHub 90, vendor learn 90), allowed-usage rules, and the Phase 1 permitted-license set (MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause). Pure constants + pure functions, no I/O.
- [x] 2.2 Implement the **URL/domain pre-gate**, which runs *before* any fetch: classify a candidate URL as official-docs domain / official repository / RFC / rejected using registry facts alone, no network call. A rejected candidate must cost zero fetches.
- [x] 2.3 Implement the license gate (post-fetch): positively identify a license or reject. **Unknown license = forbidden.** Reject GPL/AGPL/CC BY-SA explicitly with a logged reason.
- [x] 2.4 Keep licensing **policy** in the registry (permitted SPDX set, unknown = forbidden) and put **detection mechanism** behind `LicenseProvider` (see 4.2). Policy must not need editing when a new detection mechanism is added.
- [x] 2.5 Hard-exclude YouTube and Stack Overflow as evidence sources at the registry level, so no configuration can enable them.
- [x] 2.6 Unit-test the registry and both gates: pre-gate rejects a non-official domain without any network call, permitted license admitted, unknown rejected, share-alike rejected, excluded platforms rejected, GitHub SPDX id honored, trust tiers ordered as specified.

> **Group 2 status: implemented and behaviourally verified; pytest run PENDING in CI.**
> `app/tests/test_source_registry.py` is written but cannot execute locally — `.dockerignore`
> excludes `app/tests/` from the image (correct: a production image should not carry tests),
> which is also why `pytest` is absent. The same 61 assertions were instead executed against
> the real module inside the container: **61 checks, 0 failures.** Treat the pytest file as
> unrun until CI runs it.
>
> A default that would have shipped a silently-empty corpus was caught here: config's
> `RESEARCH_ALLOWED_LICENSES` defaulted to the four code licences, and because the effective
> set is `config ∩ registry`, that rejected PSF-2.0 (docs.python.org), RFC (rfc-editor.org)
> and CC-BY-4.0 (learn.microsoft.com). Now defaults to blank = registry policy.

## 3. Trust-aware retrieval (behavior-identical when no pack exists)

- [x] 3.1 Extend `retrieve_chunks` in `services/datasource_service.py` to exclude chunks whose `DataSource.is_disabled` is set, and to deprioritize stale packs unless nothing else is available.
- [x] 3.2 Implement the deterministic composite rank: semantic score + trust weight + version match + objective match. Return it in a **separate field**; leave `score` as raw cosine and report `method = "research"` for research-pack hits.
- [x] 3.3 Add optional retrieval filters for `evidence_type` and `pinned_version`, so a consumer can bias toward `code` / `example` (needed by task 5.3).
- [x] 3.4 Resolve the open question on `framework_has_data()`: decide whether callers need "any *usable* chunk" (excluding disabled/stale) and update accordingly.
- [x] 3.5 Tests: untiered chunks rank exactly as before (existing `rag-grounding` behavior unchanged); higher trust outranks a marginally closer semantic match; version mismatch down-ranks; disabled pack never retrieved; raw `score` preserved.

> **Group 3 status: implemented and verified two ways; pytest run PENDING in CI.**
> Ranking policy: 24 assertions executed against the real modules — 0 failures. SQL
> behaviour: verified against live Postgres with temporary rows inside a rolled-back
> transaction — disabled packs excluded, `evidence_types` filter applied, and an
> untiered-only corpus returned with no `composite_rank` key.
>
> **The compatibility contract holds.** `_rerank` runs only when at least one candidate
> carries a trust tier; otherwise it returns the SAME list object with the SAME dicts and
> adds no keys. Asserted as identity, not as "the sort was stable" — so an admin-uploaded
> corpus cannot be reordered by this change.
>
> `framework_has_data()` (the open question) resolved to "any USABLE chunk": counting
> disabled chunks would make it answer yes while retrieval returned nothing, generating a
> lesson from an EMPTY source instead of falling back to `raw_content`.
>
> One test was wrong, not the code: it asserted `STALE_PENALTY > W_TRUST`, comparing a
> differential against an absolute. The real bound is the maximum *advantage* a stale
> chunk can gather (tier gap + version + objective = 0.21) against the penalty (0.25).

## 4. Research workflow

- [x] 4.1 Create `ResearchProviderRegistry` with **three** interfaces: `SearchProvider.search(query)`, `FetchProvider.fetch(url)`, `LicenseProvider.detect(source)`. Resolve implementations from `SEARCH_PROVIDER` / `FETCH_PROVIDER` / `LICENSE_PROVIDER` config. The workflow must never reference a concrete provider.
- [x] 4.2 Implement `TavilyProvider` (search), `JinaProvider` (fetch/extract) and `GitHubLicenseProvider` (`/repos/{owner}/{repo}/license`, authoritative SPDX id), each with an explicit timeout. Register Exa, Brave, and Readability as named-but-unimplemented alternatives so the swap surface is visible.
- [x] 4.3 Add fake search, fetch and license providers so the whole workflow is testable with no network access.
- [x] 4.4 Create `services/research_service.py` orchestrating discovery → pre-gate → fetch → license gate, consuming only the two interfaces.
- [x] 4.5 Implement Discover: query the search provider for official docs / official GitHub / RFC sources for a path + version, run the URL pre-gate on results, and return references — never page payloads.
- [x] 4.6 Implement Version Pin: resolve the target version and tag every admitted source with it. Never mix versions within one pack.
- [x] 4.7 Implement Normalize: convert admitted sources into typed evidence units (`fact` / `example` / `code` / `warning` / `api` / `best_practice` / `reference`) with `topic` / `skill` / `concept` populated. No raw HTML may survive this step. Prefer deterministic extraction; escalate to an LLM call (via `llm_service` only) solely if typing needs it.
- [x] 4.8 Implement exclusion filtering at pack-build time: drop evidence units matching the lesson-level `exclusions` reserved for sibling paths.
- [x] 4.9 Implement Chunk + Embed + Store: write chunks with provenance into `content_chunks` under the pack's `DataSource`, respect the per-pack chunk ceiling, embed via the existing `embedding_service`, and set `chunk_count` / `embedded` / `status = ready`.
- [x] 4.10 Create `services/research_workflow.py`: a DBOS workflow whose stages are each a checkpointed `@DBOS.step`. **Steps return ids/URLs/counts, never fetched page payloads** — DBOS checkpoints return values into Postgres.
- [x] 4.11 Set the retry posture per step type: search and fetch steps **allow** retries (transient network failures, cheap to retry); LLM steps keep `retries_allowed=False` as elsewhere in this codebase (a retried generation call burns scarce quota). Every provider call has an explicit timeout so a hang cannot stall a step indefinitely.
- [x] 4.12 Add the persist-once guard: `pg_advisory_xact_lock` on (path, pinned version), with a post-lock re-read, following `challenge_service`.
- [x] 4.13 Implement staleness: a pinned-version change marks the existing pack stale and requires a new run; it never appends to the existing pack.
- [x] 4.14 Record `ResearchRun` counts (discovered / pre-gate rejected / fetched / fetch failed / license rejected / admitted / chunks stored / stored bytes) and surface the failure path — a failed run leaves the pack re-runnable and marks nothing `ready`.
- [x] 4.15 Emit **one structured log line per research run** carrying the two rollout metrics — gate effectiveness (pre-gate rejected, fetch success, license rejected + reason) and storage footprint (chunk count, stored bytes incl. embeddings). Use `%s` args and `extra={...}` so each becomes a Seq property and the message stays a groupable template; an f-string would make them unsearchable.
- [x] 4.16 Tests (using the fake providers from 4.3): resume reuses completed-stage checkpoints and issues no new search calls; failed run is re-runnable; concurrent triggers build exactly one pack; no raw HTML in stored chunks; excluded topics absent from the pack; a provider timeout fails the step without hanging; the run's metric counts match the fakes' actual admit/reject behavior.

> **Group 4 status: implemented and verified two ways; pytest run PENDING in CI.**
> Orchestration policy: 39 assertions against the real modules — 0 failures. End-to-end:
> the real steps run in sequence against live Postgres with fake providers — discover →
> licence gate → normalize → exclusions → version pin → chunk → embed → store → retrieve,
> then rolled back. Stored chunks carried full provenance, the reserved sibling topic was
> filtered out, no raw HTML was stored, re-ingesting the same source produced no
> duplicates, retrieval labelled the hits `research`, and a newer pack marked the previous
> one stale.
>
> **Two defects were found by verification, not by review.**
>
> 1. `retries_allowed` defaults to **False** in DBOS. Bare `@DBOS.step()` gave the search
>    and fetch calls no retries at all — the exact opposite of the intended posture, and
>    invisible unless you know the default. Now explicit on both network steps.
> 2. Steps constructed `ResearchProviderRegistry()` inline, so **the fakes were
>    unreachable**: an "offline" end-to-end run resolved the real providers from config,
>    made a live network call to r.jina.ai, and asserted against a real documentation page
>    instead of its fixture — passing for the wrong reason. Fixed with an injectable
>    provider factory (`set_provider_factory`), and a test now fails if any step bypasses it.
>
> Related correctness fix: `_ingest_source_step` commits chunk rows partway through, so a
> retry **or a crash before DBOS records the checkpoint** would re-insert them. It now
> deletes that source's existing chunks first, making a re-run converge instead of
> doubling the corpus. Crash recovery alone required this even with retries off.
>
> Normalisation is DETERMINISTIC — no LLM anywhere in research. That is what makes the
> fetch step safe to retry, and it means research costs zero generation quota.

## 5. Wire generation to per-consumer retrieval

- [x] 5.1 Implement the research gate (lesson type/level or explicit admin toggle) so research only runs where it helps.
- [x] 5.2 Change `_ground_source_step` in `services/generation_workflow.py` to resolve the pack and per-consumer retrieval context instead of building one flat source. Keep the dataset-or-`raw_content` path intact for paths with no pack.
- [x] 5.3 Retrieve per section: build each section's query from its label + instructions, bias Practical Example toward `code` / `example` evidence, and cap **each** source independently at `MAX_SOURCE_CHARS` (3000). Do not raise the cap.
- [x] 5.4 Retrieve per exercise slot using that slot's objective, capped at `MAX_SOURCE_CHARS`.
- [x] 5.5 Cache query embeddings per (query, pack) within a run so per-consumer retrieval does not re-embed the same query.
- [x] 5.6 Persist `LessonCitation` rows for the **union** of chunks used across the run, each with raw `score`, `composite_rank`, and `method`.
- [x] 5.7 Implement fail-open: missing / stale / failed / disabled pack falls back to existing grounding, and a research failure never sets `generation_status = failed`.
- [x] 5.8 Confirm nothing else moved: section plan, review loop + score threshold, `_plan_exercises_step`, slot keys, `target_count = 10`, and the `(lesson_id, slot_key)` UPSERT are unchanged. `test_exercise_identity_contract.py` must stay green.
- [x] 5.9 **Preserve draft-first (owner rule, 2026-08-06).** The rewired loops sit directly above `_persist_sections_step` / `_persist_exercises_step`; leave the `lesson_is_published` branch, `save_draft`, and `snapshot_lesson` call sites intact. Research grounding changes what evidence a prompt carries, never who may overwrite a lesson.
- [x] 5.10 Tests: each section prompt receives ≤ 3000 chars of source; each slot retrieves for its own objective; citations cover the union with correct method; failed research still yields a `generated` lesson.
- [x] 5.11 Test the draft-first guarantee explicitly: a research-grounded run on a **published** lesson produces a `LessonRevision` draft and leaves live `LessonSection` rows byte-identical; on an **unpublished** lesson it snapshots before overwriting. This is the highest-consequence regression in this change — it would destroy authored work, not merely degrade generated work.

> **Group 5 status: implemented; 30 contract assertions + a live fail-open test, 0
> failures. pytest run PENDING in CI.**
>
> **The fail-open contract is verified behaviourally, not asserted.** Against live
> Postgres, `_ground_source_step` was run four ways — research off / on-with-no-pack /
> on-with-a-disabled-pack / on-with-a-half-built-pack — and all four produced the
> IDENTICAL source string, the same title/topic/level/exclusions, and `research.enabled =
> False`. Research engages only on a `ready`, non-disabled pack; a stale pack is used and
> flagged.
>
> **That test found a real bug.** With a pack still `indexing`, the research gate
> correctly refused it while base `retrieve_chunks` happily read its chunks — the source
> grew from 109 to 190 chars. The research workflow writes chunks incrementally and only
> flips the pack to `ready` at the end, so a lesson generated mid-build would have been
> grounded in a PARTIAL corpus. `_excluded_source_ids` now excludes non-ready **research**
> packs; scoped to research on purpose, because excluding every non-ready source would
> change upload behaviour (and silently drop grounding for any framework whose old
> indexing job died after writing chunks).
>
> Draft-first is intact: all 8 `lesson_is_published` / `save_draft` / `snapshot_lesson`
> call sites unchanged, and the early return that protects live sections still fires.
> `MAX_SOURCE_CHARS` is still 3000 and now bounds EACH consumer's source independently.
> `slot_key`, `target_count = 10`, the 4-section plan, the review-loop constants and the
> UPSERT are untouched. Groups 2–4 assertions re-run as regression: 61 / 24 / 39, all pass.
>
> Resume safety: `research` is read with `.get` and a default, so a run checkpointed
> before this change resumes instead of dying on a KeyError mid-generation.

## 6. Admin API and surfaces

- [x] 6.1 Add admin endpoints (thin router → service → repository, guarded by `require_admin`): trigger a research run for a path, read pack status + provenance, disable a pack/source.
- [x] 6.2 Ensure no search-provider credential appears in any response body or log line.
- [x] 6.3 Surface pack state where an admin already looks at a Learning Path: pinned version, chunk count, staleness, admitted/rejected counts.
- [x] 6.4 Make research-sourced citations visually distinguishable from upload-sourced ones (they carry `method = "research"` plus license and version), so an existing citation UI cannot mislabel them.
- [x] 6.5 Tests: non-admin is rejected; provenance is returned; credentials never leak.

> **Group 6 status: implemented; 56 assertions + live route/guard smoke test, 0 failures.
> pytest run PENDING in CI.**
>
> **Strictly additive to `api/v1/admin.py`**, which carries another workstream's in-flight
> admin-dashboard changes: the six endpoints are appended as their own delimited section and
> nothing above them was touched. Verified after the fact — `/admin/dashboard/summary` is
> still registered in the live app and `AdminDashboardSummary` is still imported.
>
> Response models live in a NEW `schemas/research.py` rather than in `schemas/content.py`,
> so the dashboard's schema work is untouched. The one exception is surgical and necessary:
> `CitationOut` gained `composite_rank` (task 6.4), because `score` must keep meaning raw
> cosine and a surface cannot otherwise distinguish a trust-ranked research hit.
>
> Routes (all `require_admin`, all returning 401 unauthenticated — checked live):
> `POST|GET /frameworks/{id}/research` · `GET /frameworks/{id}/research/runs` ·
> `GET /research/runs/{id}` · `POST /research/packs/{id}/{disable,enable}`.
>
> Design decisions worth keeping: the trigger **refuses with a 409-class error when
> `RESEARCH_ENABLED` is false** rather than queueing a no-op (an admin told "queued" while
> nothing runs has been lied to); `get_pack` is scoped to `kind == "research"` so a research
> endpoint can never disable an admin's uploaded dataset; `active_pack` deliberately mirrors
> `_usable_research_pack` clause for clause, and a test fails if they drift — otherwise the
> admin UI would report one pack while grounding used another; and `disable` never deletes a
> chunk, because it is the zero-deploy rollback and has to be reversible.
>
> Regression after touching `schemas/content.py`: Groups 2–6 re-run — 61 / 24 / 39 / 30 / 56,
> all passing, plus both live-Postgres end-to-end runs.

## 7. Verification and rollout

- [ ] 7.1 L1 slice: run the affected backend test files — `rag-grounding` retrieval, generation grounding, exercise identity contract, and the new registry/workflow tests.
- [ ] 7.2 L2 freeze (once): full pytest + frontend build + Docker rebuild, per `docs/ops/testing-policy.md`. Build and start as **separate** steps (`docker compose build <svc>` then `up -d --no-deps <svc>`) and **prove the code shipped** by grepping the running container / served bundle — a started, healthy container is not proof (CLAUDE.md, seen twice on 2026-08-07).
- [x] 7.3 Build one pack on a single dataset-less Learning Path with `RESEARCH_ENABLED` on. Read the two gate metrics from 4.15 and record them as the rollout baseline: **fetch success / rejection ratio** (is the pre-gate or license gate over-filtering?) and **pack size** (chunk count + stored bytes, validated against the 50 GiB root volume). Do not enable a second path until both look sane.
- [x] 7.4 Compare generated output for that path against its pre-change baseline (which was ~200 chars of seed) and record the difference.
- [x] 7.5 Verify the kill switch: disabling all packs restores prior grounding with no deploy.
- [x] 7.6 Update `docs/project-plan.md` (flip the tracked item's checkbox and status, bump "Last reconciled") and note the new outbound network dependency and disk-growth consideration in the ops docs.
- [x] 7.7 Update `CLAUDE.md`: the two source kinds, the "never inject the pack into a prompt" rule, and the preserved meaning of `LessonCitation.score`.

> **Group 7 status: 7.3/7.4/7.5/7.6/7.7 DONE with live providers. Only 7.1/7.2 (CI pytest)
> remain, blocked on the commit guard.**
>
> **7.3 — real pack built** on `Python ▸ FastAPI ▸ Building REST APIs with FastAPI` (chosen
> because external docs obviously help there, unlike a "Python variables" path) with live
> Tavily + Jina, pinned to an operator-supplied `0.115`:
>
> | metric | value |
> |---|---|
> | searches | 3 |
> | **fetches** (the cost metric) | **3** |
> | discovered | 24 |
> | pre-gate rejected | 11 (8 not-allowlisted, 3 blocked platform) |
> | licence rejected | 3 |
> | admitted | 3 |
> | units excluded (siblings' reserved topics) | 11 |
> | chunks stored / embedded | 51 / 51 |
> | evidence types | api, best_practice, code, fact |
> | disk: text / embeddings / total | 21.8 KB / 76.5 KB / **98.3 KB** |
> | elapsed | 31.6 s |
>
> **24 discovered cost only 3 fetches**, because the URL pre-gate and the GitHub licence
> lookup both reject before fetching. **Embeddings are 3.5× the text size** — for the 50 GiB
> volume, budget on that, not on chunk text.
>
> **7.4 — before/after.** BEFORE: one **537-char seed**, reused for all four sections and all
> ten slots. AFTER: **10,013 chars** of retrieved evidence across the four sections (3.3×),
> 12 distinct chunks, **no single prompt over 3000 chars**. Practical Example's `code` bias
> returned actual FastAPI request-body source (`class Item(BaseModel)`), not prose. Zero
> chunks mention any reserved sibling topic verbatim.
>
> **7.4b — one real lesson generated** (`Request Bodies with Pydantic`, published, openai
> gpt-4o-mini). **Draft-first held on a real run:** output landed in a `LessonRevision`
> draft (`note='generated by AI — not published'`), and the live sections are byte-identical
> — 8607 chars, `updated_at` still 2026-07-27. Citations 0 → 12, all `method='research'`,
> each with both raw `score` and `composite_rank`. Zero reserved sibling topics leaked.
>
> **Honest read of the output quality — the INPUT improved far more than the OUTPUT.**
> Verifiable gains: the Practical Example now reproduces FastAPI's canonical request-body
> example (`class Item(BaseModel)` with `@app.put("/items/{item_id}")`, modern `bool | None`
> syntax) instead of an invented task/Postman walkthrough. That is real fidelity, traceable
> to a cited chunk.
>
> But three of the comparison criteria are **NOT** demonstrated, and should not be claimed:
> * **Version consistency — no.** No FastAPI version string appears anywhere in the output.
>   The pin affects retrieval RANKING, not what the model writes; nothing instructs it to
>   state or respect a version.
> * **MCQ quality — not shown.** The evidence-grounded question was basic recall ("Which
>   class is used to define typed request bodies?" → `BaseModel`), which is close to the
>   "avoid 'What is X?'" case the exercise prompt already warns against.
> * **Depth — flat.** Sections moved −146 chars net. Better sourced, not deeper.
>
> One concrete fidelity miss: the retrieved evidence used `uv add "fastapi[standard]"` (what
> current FastAPI docs recommend) and the generated section wrote `pip install fastapi
> uvicorn`. The model did not follow the evidence on that detail — the same `pip` vs `uv`
> observation already sitting in the generator-quality backlog. Better evidence does not by
> itself make the model USE it; that is a prompt-side gap, and this run is the first hard
> evidence for it.

> **7.5 — kill switches, both verified against the real pack:** per-pack `is_disabled` →
> falls back to the seed, **0 chunks deleted**, and reversible; global `RESEARCH_ENABLED=false`
> → falls back to the seed. Independent of each other.
>
> **The 7.4 run found a real defect.** With a `ready` pack in the DB, base retrieval read its
> chunks even though the research gate correctly reported `enabled = False` — so
> `RESEARCH_ENABLED=false` was NOT a true kill switch, and the stated contract ("research
> disabled ⇒ the exact existing grounding path") broke as soon as a pack existed. Group 5's
> verification could not catch it because that test ran with no ready pack. Fixed:
> `_excluded_source_ids` now excludes **every** research pack when the flag is off. Groups
> 2–6 re-run after the fix — 61/24/39/30/56, all passing.
>
> Also fixed here: `docker-compose.yml` did not enumerate the research variables, so a key
> sitting in `.env` never reached the container — the exact trap CLAUDE.md documents. Without
> it `RESEARCH_ENABLED` read as unset and the providers saw no key, which looks identical to
> "research does nothing".
