# Research Packs Specification (delta)

## ADDED Requirements

### Requirement: A research pack is a DataSource of kind `research`
The system SHALL represent a research pack as a `DataSource` row carrying a `kind` discriminator with values `upload` (an admin-uploaded dataset, the existing behavior and the default for pre-existing rows) and `research` (a pack built by the research workflow). A pack SHALL additionally persist `license`, `license_url`, `source_url`, `pinned_version`, `trust_tier`, `allowed_usage`, `retrieved_at`, and `is_disabled`. A research pack SHALL reuse the existing `DataSource` status lifecycle (`pending → indexing → ready | failed`), `chunk_count`, `embedded` flag, framework scoping, and `ON DELETE CASCADE` to its chunks. A framework SHALL be able to hold an `upload` dataset and one or more `research` packs simultaneously.

#### Scenario: Research pack created with provenance metadata
- **WHEN** the research workflow begins a run for a Learning Path
- **THEN** a `DataSource` row is created with `kind = "research"`, `status = pending`, `framework_id` set to the path, and its license / version / trust / allowed-usage / retrieved-at fields populated before any chunk is written

#### Scenario: Upload and research packs coexist
- **GIVEN** a framework that already has an admin-uploaded dataset (`kind = "upload"`)
- **WHEN** a research pack is built for the same framework
- **THEN** both `DataSource` rows exist, both sets of chunks are retrievable, and neither deletes or supersedes the other

#### Scenario: Existing datasets default to `upload`
- **GIVEN** `DataSource` rows created before this change
- **WHEN** the migration runs
- **THEN** every pre-existing row has `kind = "upload"` and behaves exactly as before

#### Scenario: Disabling a source is one row flip
- **GIVEN** a research pack whose source must be withdrawn (licensing, accuracy, or vendor request)
- **WHEN** an admin disables it
- **THEN** `is_disabled` is set on the `DataSource`, its chunks are excluded from all retrieval, and no chunk rows are deleted

### Requirement: Phase 1 sources are restricted by a license gate
The system SHALL restrict research to official documentation, official GitHub repositories under permissive licenses (MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause), and RFCs / specifications. A source registry SHALL define, per source, its trust tier, allowed usage, and license rule. The license gate SHALL run BEFORE normalization and SHALL discard any source whose license cannot be positively identified as permitted — an unknown license SHALL be treated as forbidden, never as permitted. YouTube transcripts and Stack Overflow content SHALL NOT be ingested as evidence at any phase.

#### Scenario: Permissively licensed source admitted
- **WHEN** discovery returns an official GitHub repository whose detected license is MIT
- **THEN** the source passes the license gate and its `license` / `license_url` are recorded on the pack

#### Scenario: Unknown license rejected
- **WHEN** a fetched source's license cannot be positively identified
- **THEN** the source is discarded, the rejection is logged with its URL and reason, and no chunk from it is stored

#### Scenario: Copyleft and share-alike sources rejected
- **WHEN** discovery returns a source under GPL, AGPL, or CC BY-SA
- **THEN** the source is discarded by the license gate, because share-alike and copyleft terms are incompatible with this proprietary product

#### Scenario: Excluded platforms never ingested
- **WHEN** discovery surfaces a YouTube transcript or a Stack Overflow answer
- **THEN** it is never stored as evidence, regardless of trust tier or configuration

### Requirement: Every source is normalized before it reaches an LLM
The system SHALL convert each admitted source into normalized evidence units typed as one of `fact`, `example`, `code`, `warning`, `api`, `best_practice`, or `reference`. No LLM prompt SHALL receive raw HTML or unprocessed scraped Markdown. Each normalized unit SHALL carry its `source_url`, `pinned_version`, `trust_tier`, and `evidence_type`, plus `topic`, `skill`, and `concept` classification fields.

#### Scenario: HTML never reaches a prompt
- **GIVEN** a fetched documentation page containing HTML markup, navigation chrome, and scripts
- **WHEN** normalization completes
- **THEN** the stored evidence contains only extracted prose and code typed into evidence units, and no raw HTML is present in any chunk text

#### Scenario: Classification fields populated for future graph construction
- **WHEN** a normalized unit is stored as a `ContentChunk`
- **THEN** its `topic`, `skill`, and `concept` fields are populated, so a knowledge graph can later be derived from stored chunks without re-running research

### Requirement: Exclusions are filtered at pack-build time
The system SHALL parse the lesson-level `exclusions` reserved for sibling Learning Paths and SHALL filter matching evidence out of the pack itself, in addition to the existing prompt-level exclusion directive. Evidence about an excluded topic SHALL NOT be stored as a retrievable chunk for that pack.

#### Scenario: Excluded topic never enters the pack
- **GIVEN** a lesson whose `exclusions` reserve "database sessions" for a sibling path
- **WHEN** an admitted documentation page covers both the lesson's topic and database sessions
- **THEN** the evidence units about database sessions are dropped before chunking, so retrieval cannot surface them

#### Scenario: Prompt-level exclusions still apply
- **WHEN** a pack has been exclusion-filtered
- **THEN** the existing prompt-level exclusions directive is still sent unchanged, so filtering is defense-in-depth and not a replacement

### Requirement: Research runs as a durable, checkpointed workflow
The system SHALL run research as a DBOS workflow whose stages — Discover, License Gate, Version Pin, Normalize, Chunk, Embed, Store — are each a checkpointed `@DBOS.step`, so a process crash or restart resumes from the last completed stage rather than repeating paid search and fetch calls. A `ResearchRun` record SHALL track the lifecycle (`queued → running → completed | failed`), correlated to the DBOS workflow id, and SHALL record counts of sources discovered, admitted, rejected, and chunks stored.

#### Scenario: Crash mid-run resumes without re-paying
- **GIVEN** a research run that completed Discover and License Gate before the backend restarted
- **WHEN** DBOS resumes the workflow
- **THEN** the Discover and License Gate results are reused from their checkpoints and the run continues at Version Pin, issuing no new search-API calls for the completed stages

#### Scenario: Failed run leaves the pack re-runnable
- **WHEN** a research stage fails irrecoverably
- **THEN** the `ResearchRun` is marked `failed` with its error, the pack's `DataSource.status` is `failed`, no partial pack is marked `ready`, and the run can be retried

#### Scenario: Rejection counts are observable
- **WHEN** a research run completes
- **THEN** the `ResearchRun` records how many sources were discovered, admitted, and rejected, so a silently over-filtering license gate is visible rather than looking like a thin corpus

### Requirement: A pack is built once per path and version, behind a lock
The system SHALL build at most one research pack per (Learning Path, pinned version) and SHALL serialize concurrent build requests with a transaction-scoped Postgres advisory lock, following the persist-once pattern used for coding challenges. A subsequent request for an existing `ready` pack SHALL be a plain database read with no search-API or LLM cost.

#### Scenario: Concurrent triggers build one pack
- **GIVEN** two admins trigger research for the same path and version simultaneously
- **WHEN** both requests are handled
- **THEN** one acquires the advisory lock and builds the pack, the other observes the pack after the lock is released, and exactly one pack exists

#### Scenario: Reuse costs nothing
- **GIVEN** a `ready` pack for a path at the pinned version
- **WHEN** generation is run for any lesson in that path
- **THEN** the pack is read from the database and no research, search, or fetch call is made

### Requirement: A version change marks a pack stale rather than blending versions
The system SHALL pin each pack to a single framework version and SHALL NOT mix evidence from different versions within one pack. When the pinned version changes, the system SHALL mark the existing pack stale and SHALL require a new run for the new version; it SHALL NOT append the new version's evidence to the existing pack.

#### Scenario: New version does not contaminate the old pack
- **GIVEN** a pack pinned to version `0.115`
- **WHEN** the path's target version is changed to `0.120`
- **THEN** the `0.115` pack is marked stale, a new pack is required for `0.120`, and no chunk mixes the two versions

#### Scenario: Stale pack is visible to admins
- **WHEN** a pack is stale
- **THEN** admin surfaces show it as stale with its pinned version, so a lesson generated from outdated evidence is diagnosable

### Requirement: Research is gated, not universal
The system SHALL only run research when it is warranted — determined by lesson type and level, or by an explicit admin toggle — so that quota and search-API budget are not spent on lessons that gain nothing from external evidence. Generation for a path with no research pack SHALL continue to work exactly as it does today.

#### Scenario: Trivial lesson skips research
- **GIVEN** a lesson whose type and level fall outside the research gate and no admin override
- **WHEN** generation is requested
- **THEN** no research run is started and generation proceeds with existing grounding

#### Scenario: Admin override forces research
- **WHEN** an admin explicitly enables research for a path
- **THEN** a research run is started regardless of the automatic gate

#### Scenario: No pack degrades to current behavior
- **GIVEN** a path with no research pack
- **WHEN** a lesson is generated
- **THEN** grounding falls back to the existing dataset-or-`raw_content` path with no error

### Requirement: Admins can trigger, inspect, and disable a research pack
The system SHALL expose admin-only endpoints, guarded by `require_admin`, to trigger a research run for a Learning Path, read a pack's status and provenance metadata (sources admitted, licenses, pinned version, trust tiers, chunk count, staleness), and disable a pack or an individual source. Search-provider credentials SHALL be read from configuration and SHALL NOT be accepted as request input or returned in any response.

#### Scenario: Non-admin cannot trigger research
- **WHEN** a learner calls a research endpoint
- **THEN** the request is rejected by `require_admin` and no research run is started

#### Scenario: Provenance is inspectable
- **WHEN** an admin reads a pack
- **THEN** the response lists each admitted source with its URL, license, trust tier, and pinned version, and the counts of admitted and rejected sources

#### Scenario: Credentials never leave configuration
- **WHEN** any research endpoint responds
- **THEN** no search-provider key or secret appears in the response body or in logs
