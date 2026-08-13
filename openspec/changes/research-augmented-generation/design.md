## Context

Generation grounding today has one source: an optional admin-uploaded JSON dataset per framework. `_ground_source_step` retrieves top-6 chunks when the framework has data and otherwise falls back to the lesson's `raw_content` seed — about 200 characters. Most Learning Paths have no dataset, so most lessons are written from model memory.

Everything downstream of grounding is already sound and must not be disturbed: the four-section plan with its scored review loop, the checkpointed `_plan_exercises_step`, `slot_key` as exercise business identity, and the `(lesson_id, slot_key)` UPSERT that keeps learner attempt history attached across regeneration. `LessonCitation` already persists retrieved chunks with provenance and is already displayed to learners.

So this change is a **corpus problem, not a retrieval problem**. The constraints that shape the design:

- **Per-prompt token budget.** The grounded source is re-sent in every section prompt and every exercise prompt. One lesson is roughly 40–50 LLM calls (4 sections × generate + up to 2 improve + score, 10 slots × up to 3 attempts, plus metadata, glossary, audit). Groq's free tier is ~12k TPM. `MAX_SOURCE_CHARS = 3000` is load-bearing, not tuning.
- **Money and time.** Search APIs, page fetches, and embeddings all cost per call, and research is network-flaky.
- **Licensing.** Praxis924 is a proprietary, paid product (`payments_razorpay.py`, `subscription_service.py`). Ingesting third-party prose into a commercial course is a republication question, not a technical one.
- **Storage.** Production Postgres lives in a Docker volume on a single 50 GiB root EBS with no scheduled backups (`docs/ops/ec2-server-inventory.md` §4, §10). Research text plus 384-dim embeddings consume that same disk.
- **Schema ownership.** New tables come from `create_all`; `ALTER`s need Alembic. CD starts the backend before migrations run, so `create_all` wins the race on new tables — and a Python-side `default=` without a matching `server_default=` makes the two paths build different schemas.
- **Draft-first generation is now a hard rule.** Owner ruling, 2026-08-06, after an accidental Regenerate erased hand-authored teaching in production: *"AI can never overwrite published work. AI only proposes changes. Authors publish them."* `_persist_sections_step` and `_persist_exercises_step` now branch on `lesson_is_published`: a **published** lesson receives generated content as a `LessonRevision` draft that an author reviews, while the live lesson is untouched; an **unpublished** lesson is snapshotted (`snapshot_lesson`) and then written through. `_persist_fill_section_step` and `_persist_revised_section_step` snapshot too. Research grounding sits entirely upstream of all of this and must not weaken it — see D16.

## Goals / Non-Goals

**Goals:**
- Ground lesson generation in licensed, version-pinned evidence from authoritative sources, for paths that have no dataset.
- Keep the existing retrieval pipeline as the single retrieval path — enrich the corpus, do not build a second system.
- Never exceed the current per-prompt source budget.
- Make every piece of evidence attributable: source, license, version, trust tier, retrieval time.
- Make research resumable and pay-once.
- Leave the generation engine's behavior and exercise identity contracts untouched.

**Non-Goals:**
- Knowledge graph construction. Deferred — but chunk metadata carries `topic` / `skill` / `concept` now so it can be built later from stored chunks without re-researching.
- Curated blog allowlist and an evidence-authoritative exercise audit (Phase 2).
- Additional connectors pending legal review (Phase 3).
- YouTube transcripts and Stack Overflow as evidence — excluded permanently, not deferred.
- Raising `MAX_SOURCE_CHARS`, changing the section plan, changing `target_count = 10`, or altering slot keys.
- Wiring flashcards, cheat sheets, revision notes, or Lucy to research evidence. The pack is designed to serve them; Phase 1 wires only the generation-workflow consumers.

## Decisions

### D1 — A research pack is a `DataSource` row with a `kind` discriminator

`kind` is `upload` | `research`; license, version, trust tier, allowed usage, retrieved-at, disabled and staleness live on the `DataSource`.

*Why:* `ContentChunk.data_source_id` is `NOT NULL` with `ON DELETE CASCADE`, so research chunks need a parent row regardless. `DataSource` already provides the exact lifecycle research needs — `pending → indexing → ready | failed`, `chunk_count`, `embedded`, framework scoping, cascade delete. Putting pack metadata here makes "disable this source globally" a single row flip, which was an explicit requirement.

*Alternatives:* A new `research_packs` table with its own chunk table — rejected: forces a parallel retrieval path, which contradicts the core decision. Making `data_source_id` nullable — rejected: loses cascade delete and orphans chunks.

### D2 — Never inject the pack into a prompt; retrieve per consumer

Each section and each exercise slot issues its own retrieval, each capped independently at `MAX_SOURCE_CHARS`.

*Why:* This is the decision that makes the whole feature viable. A pack is orders of magnitude larger than 3000 chars, so a flat blob would be truncated to an arbitrary prefix — worse than today, because the prefix is unlikely to be relevant to the section being written. Per-consumer retrieval spends the same per-prompt budget on *relevant* evidence. It also gives each consumer a natural query: a section has a label and instructions, a slot has an objective.

*Cost:* More retrieval calls per lesson. These are Postgres vector queries plus one embedding per query, not generation calls — cheap relative to the LLM calls they improve. Query embeddings should be cached per (query, pack) within a run.

*Alternatives:* Raise the cap — rejected, breaks TPM. Summarize the pack into 3000 chars once — rejected: a lossy LLM summary of evidence is model memory again, with extra steps.

### D3 — Deterministic trust-weighted ranking; the LLM never arbitrates

Composite rank = semantic score + trust weight + version match + objective match. Trust tiers: official docs 100, RFC 95, official GitHub 90, vendor learn portals 90 (curated blog 70 and community 50 arrive in Phase 2). Source conflicts resolve by tier.

*Why:* Conflict resolution is exactly where an LLM is least reliable and most confident. Tier ordering is a policy decision that should be reviewable and reproducible, so it belongs in code. It is also free.

*Alternatives:* Ask the model which source to trust — rejected for the same reason the exercise audit is advisory: this codebase has already observed an LLM reviewer asserting confident falsehoods about correct content. A cross-encoder reranker — deferred: real gains, but a second model dependency for a problem tier weights already solve.

### D4 — Preserve `LessonCitation.score` semantics; composite rank goes in a new column

`score` keeps meaning raw cosine similarity 0..1 (or null); `method` gains a `research` value.

*Why:* Overloading `score` with a blended value silently destroys the interpretability of every existing row. Months later nobody can tell whether `0.72` is a similarity or a rank, and the two are not comparable across runs. A new `method` value matters too — without it the existing citation UI labels research hits as plain vector hits.

### D5 — Filter exclusions at pack-build time, not only in the prompt

*Why:* `exclusions` reserve topics for sibling paths. Official documentation pages cover neighbouring topics by nature, so admitted evidence will contain precisely the material a lesson must avoid. Today exclusions are a prompt directive — a model that *sees* excluded material in its evidence will leak it. Filtering at build time removes the temptation; the prompt directive stays as defense-in-depth.

### D6 — Every research stage is a checkpointed `@DBOS.step`, and steps return references, not payloads

*Why the steps:* Research is slow, flaky and paid. DBOS resume means a restart mid-run does not re-issue search calls. This is the same reason `_plan_exercises_step` is a step.

*Why references:* DBOS persists each step's return value into its system database. Returning fetched page HTML from a step would checkpoint megabytes per run into the same Postgres instance that holds learner data on a 50 GiB volume. Fetch steps must write content to their own storage and return ids / URLs / counts.

### D7 — Build once per (path, pinned version), behind a transaction-scoped advisory lock

*Why:* Copies the proven `challenge_service` pattern (`pg_advisory_xact_lock`), which exists because two concurrent learners opening one lesson both called the LLM. Two admins clicking "research" is the same race with a bigger bill.

### D8 — A version change makes a pack stale; it never appends

*Why:* Freshness is the obvious framing but the actual failure is self-contradiction. A pack holding both FastAPI 0.115 and 0.120 pages produces a lesson that contradicts itself, and neither the review loop nor a validator can detect that — both see internally plausible prose. Pinning one version per pack makes staleness an explicit, visible state instead of silent contamination.

### D9 — Research is gated

By lesson type/level or an explicit admin toggle.

*Why:* A "Python variables" lesson gains nothing from external evidence. Ungated research spends the scarcest resource — free-tier quota and search budget — where it has no effect. Gating also keeps the blast radius small during rollout.

### D10 — Normalize before any LLM sees anything

Every admitted source becomes typed evidence units: `fact`, `example`, `code`, `warning`, `api`, `best_practice`, `reference`, each carrying `topic` / `skill` / `concept`.

*Why:* Raw HTML wastes the token budget on navigation chrome and scripts, and typed units are what make D2's biased retrieval possible — Practical Example can ask for `code` and `example` rather than hoping cosine similarity surfaces a snippet. The classification fields are the deferred knowledge graph's seam: the graph becomes a query over stored chunks rather than a re-research project.

### D11 — Fail open: research never blocks generation

Missing, stale, failed, or disabled pack ⇒ fall back to dataset-or-`raw_content`. A research failure never sets `generation_status = failed`.

*Why:* Research is an enhancement layer. The same posture the codebase already takes for glossary generation, the lesson review step, and Lucy's Redis usage counter: a nice-to-have must not take down the thing it decorates.

### D12 — License gate runs before normalization, and unknown means forbidden

Permitted in Phase 1: official docs, official GitHub under MIT / Apache-2.0 / BSD-2 / BSD-3, RFCs and specs.

*Why before normalization:* Normalization costs LLM calls. Gating first means rejected sources cost only the fetch.

*Why unknown = forbidden:* The default has to fail safe. "License not detected" is the common case for scraped pages, and treating it as permitted would quietly ingest everything.

*Why Stack Overflow is out permanently:* CC BY-SA is share-alike. Ingesting it would push its terms onto derived lesson content, which is incompatible with a proprietary product. *Why YouTube is out:* its ToS prohibits transcript extraction. Metadata-only use ("which demos are popular") stays available because it ingests no text.

### D13 — Store facts, not prose; bound what is stored

*Why:* `LessonCitation.snippet` is shown to paying learners, so a stored third-party paragraph is republished, not merely referenced. Prefer API signatures, parameter semantics, version markers, and short code excerpts under permissive licenses over quoted narrative. Research packs also need their own chunk ceiling in the spirit of `MAX_INDEX_CHUNKS` (500) — unbounded ingestion lands on the same 50 GiB volume as the database.

### D14 — Search, fetch and license are three separate providers behind one registry

Three interfaces, not one: `SearchProvider.search(query)`, `FetchProvider.fetch(url)`, and `LicenseProvider.detect(source)`. A `ResearchProviderRegistry` maps config values to implementations, selected by `SEARCH_PROVIDER` / `FETCH_PROVIDER` / `LICENSE_PROVIDER`. Phase 1 ships **Tavily** for search, **Jina AI Reader** for fetch/extract, and a **GitHub licenses API** implementation for license detection, with Exa, Brave, and Mozilla Readability registered as alternatives. The workflow never learns which provider is active.

*Why split them:* they are different concerns with different failure modes and different swap pressure. Search quality on documentation sites is the thing most likely to need retuning; extraction quality is comparatively stable. Bundling them into one provider means changing search forces revalidating extraction.

*Why license detection is its own provider rather than a branch inside the gate:* detection mechanism and licensing *policy* are different things. The policy — which SPDX identifiers are permitted, and that unknown means forbidden (D12) — belongs in the source registry and should stay stable. The mechanism varies per source type and will keep growing: today the GitHub licenses API for repositories plus registry facts for documentation domains, tomorrow perhaps an SPDX file parser, a `LICENSE`-file heuristic, or a vendor-specific terms endpoint. Keeping detection behind `LicenseProvider` means adding a mechanism never touches `ResearchService` or the gate's policy.

*Why Tavily:* built for RAG, returns official documentation reliably, clean API. Exa's semantic search is comparable and arguably better on GitHub, but costs more — it stays registered so the swap is a config flip. Brave is cheaper with inconsistent documentation ranking. General web search (Serper/Google) is rejected: documentation ranking is not deterministic enough for a corpus that feeds a course.

*Why Jina Reader:* converts HTML to clean text and strips boilerplate, which is exactly the Normalize precondition in D10, and avoids maintaining a scraper. Readability stays registered for the case where the fetch path must be self-hosted.

*License detection does NOT come from extracted text.* For GitHub sources the `LicenseProvider` calls the GitHub licenses API, which returns an authoritative SPDX identifier. Inferring a license from Jina-extracted prose is precisely the "cannot positively identify" case that D12 treats as forbidden, so text-based detection would reject nearly every repository. Documentation domains carry their license as a registry fact; RFCs are unrestricted by policy.

*Gate at the URL before fetching.* D12 places the license gate before normalization; the domain/URL check runs one stage earlier still, before **fetch**. Deciding "is this an official documentation domain, an official repository, or an RFC?" needs no network call, so rejected candidates cost nothing at all rather than costing a fetch.

*Retry posture is the inverse of the LLM steps.* LLM steps in this codebase use `retries_allowed=False` on purpose — a retried generation call burns scarce quota. Search and fetch steps SHOULD retry, because their failures are transient network errors and a retry is cheap relative to losing a whole run's progress. Both providers need explicit timeouts; without one, a hanging fetch stalls a DBOS step indefinitely.

*Cost shape:* research is one-time per (path, version), not per lesson. Roughly 100 paths × 15–20 searches ≈ 2k searches — negligible next to daily generation. Fetch volume is the number that matters: each search yields several admitted results, so the same 100 paths imply on the order of 10k fetches. Budget against fetch, not search.

### D15 — Two metrics decide whether Phase 1 is working, and both are emitted from day one

The owner will gate rollout on exactly two signals, so they are designed in rather than reconstructed later:

1. **Gate effectiveness — fetch success and rejection ratio.** How many candidates the URL pre-gate rejected before any fetch, how many fetches succeeded, and how many admitted sources the license gate then rejected and why. Without this, an over-filtering gate and a genuinely thin corpus look identical, and the feature gets diagnosed as "research doesn't help" when the real fault is a rejection rule.
2. **Storage footprint — research pack size.** Chunk count and stored bytes per pack, including embeddings. Production Postgres shares a single 50 GiB root volume with no scheduled backups, so the real per-pack footprint must be measured on the first path rather than estimated after enabling twenty.

*How:* both are persisted on `ResearchRun` (queryable, survives restarts) **and** emitted as one structured log line per run, mirroring the existing `llm_call feature=… provider=… latency_ms=…` pattern in `llm_service`. Use `%s` args and `extra={...}` so each becomes a Seq property and the message stays a groupable template — an f-string would collapse them into unsearchable text.

*Why a log line as well as a row:* the row answers "what is the state of this pack"; the log line answers "how did the ratio move across the last twenty runs", which is the question that actually decides whether a rejection rule needs retuning.

### D16 — Better evidence does not buy AI the right to publish

Research grounding changes only *what evidence a prompt carries*. It does not change who may overwrite a lesson. A published lesson generated from a research pack still lands in a `LessonRevision` draft for an author to review; an unpublished lesson is still snapshotted before write-through.

*Why this needs saying explicitly:* the whole point of this change is that generated content becomes markedly better, and "it's grounded in official docs now, we can apply it straight to the live lesson" is the natural next thought. It is exactly the reasoning that cost hand-authored teaching in production on 2026-08-06. Evidence quality and write authority are independent axes: better sources reduce how often a draft needs rejecting, they do not make review unnecessary. The draft-first branch and the snapshot calls are load-bearing and stay untouched by this change.

*Consequence for task sequencing:* per-consumer retrieval (Group 5) rewires `_ground_source_step` and the section/slot loops, which sit directly above the persistence steps. Any refactor there must leave the `lesson_is_published` branch, `save_draft`, and `snapshot_lesson` call sites intact, and there must be a test proving a research-grounded generation on a *published* lesson still produces a draft rather than mutating live sections.

## Risks / Trade-offs

- **Licensing exposure despite the gate** → Unknown-means-forbidden default; license and URL recorded per pack; one-flip global disable; prefer facts over prose (D13); Phase 1 restricted to sources whose licenses are machine-detectable.
- **Disk growth on an unbacked 50 GiB root volume** → Per-pack chunk ceiling; store normalized units, not raw fetched pages; measure pack size on the first real path before enabling broadly. This risk compounds an existing gap (no scheduled backups, tracked separately in the project plan) — it does not create it.
- **Search/fetch cost runs away** → Gating (D9), persist-once behind a lock (D7), DBOS resume so retries do not re-pay (D6), URL-level pre-gating so rejected candidates never cost a fetch (D14), and admitted/rejected counts recorded per run so over-fetching is visible. Fetch is the dominant cost, not search.
- **Third-party fetch service becomes a hard dependency** → Jina Reader sits in the fetch path for every page, so its rate limits and downtime become ours. Mitigated by registry-swappable providers (Readability is self-hostable), explicit timeouts, retry-allowed fetch steps, and DBOS resume so an outage costs a delay rather than a re-paid run.
- **Rejection rate silently guts the corpus** → `ResearchRun` records discovered / admitted / rejected counts. A gate that rejects everything must look different from a thin corpus, or it will be diagnosed as "research doesn't help".
- **More retrieval calls per lesson add latency** → Vector queries are cheap next to generation; cache query embeddings per (query, pack) within a run. If latency still bites, reduce `k` before touching the char cap.
- **Trust weights are a guess until measured** → They are constants in one registry module, deterministic and unit-testable, so retuning is a reviewable one-line change rather than a prompt rewrite.
- **`create_all` / Alembic schema divergence** → Every new column declares `server_default` on the model as well as in the migration; any new table's migration is guarded with an inspector `has_table` check. This is the exact failure that broke the 2026-07-19 deploy.
- **Regression risk to exercise identity** → No change to `slot_key` derivation, `target_count`, the capability list, or the UPSERT. `test_exercise_identity_contract.py` must stay green; per-consumer retrieval changes only the `source` string a slot's prompt receives.
- **Group 5 refactor silently breaks draft-first** → Per-consumer retrieval rewires the loops sitting immediately above `_persist_sections_step` / `_persist_exercises_step`, whose `lesson_is_published` branch is what keeps AI off live content. Mitigated by D16 and an explicit test that a research-grounded run on a published lesson yields a draft and leaves live sections byte-identical. This is the highest-consequence regression available in this change: it destroys authored work rather than degrading generated work.
- **Evidence could leak reserved sibling topics** → D5 filters at build time, with the prompt directive retained as a second layer.

## Migration Plan

1. **Schema first, additive only.** Alembic migration adding `kind` (+ provenance/license/version/trust/disabled/stale) to `data_sources`, classification + provenance columns to `content_chunks`, and a composite-rank column to `lesson_citations`. All nullable or `server_default`-backed; existing `DataSource` rows backfill to `kind = 'upload'`. Nothing reads the new columns yet, so this deploys alone safely.
2. **Retrieval becomes tier-aware but behavior-identical for untiered chunks.** Ship composite ranking with the disabled/stale filters. With no research packs in existence, every chunk is untiered and ordering is unchanged — verifiable against existing `rag-grounding` tests.
3. **Research workflow behind a flag, off by default.** Build and exercise it on one Learning Path. Assert pack size, admitted/rejected counts, and license coverage before it touches a second path.
4. **Per-consumer retrieval in the generation workflow.** Gated on a pack existing, so paths without one keep the current single-source path byte-for-byte.
5. **Enable per path, deliberately** — starting with a dataset-less path, where the current baseline (200 chars of seed) makes improvement easy to see.

**Rollback:** each step is independently revertable. Steps 3–5 are flag/gate flips. Step 2 reverts to cosine-only ordering. Step 1 is additive and can be left in place — no code depends on the columns once 2–5 are reverted. Disabling all packs (`is_disabled`) is a data-only kill switch that restores prior grounding without a deploy.

## Open Questions

- ~~**Which search/fetch provider?**~~ **Resolved** — see D14: split interfaces behind a registry, Tavily for search and Jina AI Reader for fetch in Phase 1, GitHub licenses API for SPDX detection.
- **Where does the pinned version come from?** A field on the Learning Path, inferred from the source, or admin input at trigger time? A path-level field is the likely answer, since D8 makes the version a property of the pack.
- **Is a pack per path the right grain, or per lesson?** Per path is assumed (it matches framework-scoped chunks and maximizes reuse). A very broad path may retrieve poorly at the lesson level; if measurement shows that, the fix is retrieval-side filtering, not a per-lesson pack.
- **Does the normalization step need its own LLM call per source, or can extraction be deterministic?** Deterministic extraction is cheaper and has no hallucination surface; typing into seven evidence categories may need a model. Prefer deterministic first, measure, then escalate.
- **Should `framework_has_data()` distinguish source kinds?** It currently answers "any chunk exists". With disabled and stale filtering, callers may need "any *usable* chunk exists" — resolve during step 2 rather than guessing now.
