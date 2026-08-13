# Research-Augmented Content Generation (Phase 1)

## Why

Lesson generation is grounded only in an optionally admin-uploaded JSON dataset. When a Learning Path has no dataset — which is the common case — `_ground_source_step` falls back to the lesson's `raw_content` seed: roughly 200 characters of `path / lesson / topic / objective / exclusions`. All four sections, ten MCQs, the glossary, the coding challenge and the quality review are then generated from those 200 characters, so in practice the content is the model's own memory with a lesson title attached. That produces no best practices, no version awareness, and staleness that nothing in the system can detect.

The grounding machinery to fix this already exists (pgvector chunks, retrieval with provenance, persisted `LessonCitation` rows). What is missing is a **corpus**: licensed, version-pinned evidence gathered from authoritative sources before generation runs.

## What Changes

- **New DBOS research workflow** that builds a **Research Pack** for a Learning Path: Discover → License Gate → Version Pin → Normalize → Chunk → Embed → Store. Every stage is a checkpointed `@DBOS.step`, so a crash resumes instead of re-paying for search-API calls.
- **Phase 1 sources only:** official documentation, official GitHub repositories under permissive licenses (MIT / Apache-2.0 / BSD), and RFCs / specifications. Every fetched source carries `license`, `version`, `retrieved_at`, `trust_tier` and `allowed_usage` metadata.
- **A Research Pack is a `DataSource` row** with a new `kind` discriminator (`upload` | `research`), and its chunks land in the existing `content_chunks` table. Retrieval keeps using `retrieve_chunks()`. No parallel retrieval system is introduced, and an admin upload and a research pack can coexist in one framework.
- **Normalization to one common schema** (`fact` / `example` / `code` / `warning` / `api` / `best_practice` / `reference`). The LLM never consumes raw HTML or scraped Markdown.
- **Trust-weighted deterministic ranking.** Retrieval ranks on semantic score **+** trust weight **+** version match **+** lesson-objective match. Source conflicts resolve by trust tier — official docs beat everything below them — and the LLM never arbitrates a conflict.
- **Per-section and per-slot retrieval.** The 3000-char `MAX_SOURCE_CHARS` budget is *not* raised. Instead of one flat source reused across ~40–50 LLM calls per lesson, each consumer retrieves its own 3000 chars of relevant evidence: Main Explanation pulls concept chunks, Practical Example pulls code chunks, each MCQ slot pulls for its own objective.
- **Exclusions are filtered at pack-build time**, not only in the prompt. Official docs pages cover neighbouring topics, so evidence would otherwise carry exactly the material a lesson reserves for its siblings.
- **Research is gated, not universal** — by lesson type/level or an explicit admin toggle — so scarce free-tier quota is not spent on lessons that gain nothing from it.
- **Version pinning invalidates a pack.** A pack pins a framework version; mixing two versions' docs yields self-contradictory lessons, so a version change marks the pack stale rather than blending sources.
- **Persist-once reuse.** A pack is built once per (path, version) behind an advisory lock, following the `challenge_service` pattern, and grounds sections, MCQs, challenge, glossary and review from the same evidence.
- **Citation semantics are preserved, not overloaded.** `LessonCitation.score` keeps meaning raw cosine similarity; the composite rank goes in a new column, and research hits get their own `method` value so the existing citation UI cannot mislabel them.

### Deferred — named here so scope stays closed

- **Knowledge graph** — deferred. Chunk metadata carries `topic` / `skill` / `concept` fields from Phase 1 so the graph can later be built from existing chunks without re-researching anything.
- **Phase 2:** curated blog allowlist (trust 70) and an evidence-authoritative exercise audit (today the audit is advisory by design).
- **Phase 3:** optional connectors, pending legal review.
- **Never content sources:** YouTube transcripts (ToS) and Stack Overflow (CC BY-SA share-alike is incompatible with this proprietary product). YouTube may only ever be used for metadata discovery — "which demos are popular" — never as text evidence.

## Capabilities

### New Capabilities
- `research-packs`: research-pack lifecycle — source discovery, license gating, version pinning, normalization to the common evidence schema, exclusion filtering, pack staleness, admin endpoints to trigger/inspect/disable a pack, and the durable workflow that runs it.

### Modified Capabilities
- `rag-grounding`: chunks now originate from two source kinds (`upload` and `research`), carry per-chunk provenance and classification metadata, and retrieval gains a deterministic trust-weighted composite ranking plus a `research` retrieval method — extending the existing cosine → keyword → first-N strategy rather than replacing it.
- `content-generation`: the grounded source is no longer one flat blob built once per lesson. Each section and each exercise slot retrieves its own evidence within the unchanged 3000-char cap, and citations record the composite rank alongside the raw similarity score.

## Impact

**Backend — new**
- `services/research_workflow.py` (DBOS workflow + steps), `services/research_service.py` (discovery, license gate, normalization), `services/source_registry.py` (trust tiers, allowlist, license rules).
- Admin routes to trigger a research run, inspect a pack, and disable a source.

**Backend — modified**
- `models/content.py`: `DataSource` gains `kind`, license/version/trust/allowed-usage/retrieved-at metadata and a staleness marker; `ContentChunk` gains classification + provenance + `topic`/`skill`/`concept` metadata; `LessonCitation` gains a composite-rank column.
- `services/datasource_service.py`: `retrieve_chunks` gains trust-weighted ranking and source-kind awareness.
- `services/generation_workflow.py`: `_ground_source_step` and the section/exercise loops move to per-consumer retrieval. Section generation, the review loop, slot keys and the `(lesson_id, slot_key)` UPSERT are unchanged.
- `core/config.py`: search-provider keys and research settings (`.env` only).

**Migrations**
- Alembic migration required — these are `ALTER`s on `data_sources`, `content_chunks` and `lesson_citations`, which `create_all` cannot perform. New columns declare `server_default` on the model as well as in the migration so the create_all path and the migration path cannot build divergent schemas.

**Contracts that must not move**
- **Draft-first (owner rule, 2026-08-06): "AI can never overwrite published work. AI only proposes changes. Authors publish them."** A research-grounded run on a published lesson still lands in a `LessonRevision` draft; an unpublished lesson is still snapshotted before write-through. Better evidence does not buy AI write authority.
- Exercise identity: `slot_key` stays business identity, `target_count = 10` and the capability list stay a contract (`test_exercise_identity_contract.py`), and persistence stays an UPSERT — never delete-then-insert.
- All new LLM calls route through `llm_service`; native LangChain provider classes remain CI-banned outside it.

**External dependencies**
- New outbound network dependencies, deliberately split behind three separate interfaces in a `ResearchProviderRegistry` and selected by config (`SEARCH_PROVIDER` / `FETCH_PROVIDER` / `LICENSE_PROVIDER`): a **search provider** (Tavily for Phase 1; Exa and Brave as registered alternatives), a **fetch/extract provider** (Jina AI Reader for Phase 1; Mozilla Readability as a self-hosted alternative), and a **license provider** (GitHub licenses API for authoritative SPDX detection on repository sources). Licensing *policy* stays in the source registry; only the detection *mechanism* is swappable.
- Both cost money per call, and fetch volume is roughly 5× search volume (each search yields several admitted results, each needing one fetch) — hence URL-level pre-gating, persist-once, and research gating.

**Not affected**
- Learner-facing surfaces, progress, Lucy, messaging, the content pool, and the exercise audit's advisory posture.
