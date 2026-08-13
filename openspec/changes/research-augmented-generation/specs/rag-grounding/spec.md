# RAG Grounding Specification (delta)

## MODIFIED Requirements

### Requirement: Chunk storage in pgvector-backed table
The system SHALL persist each chunk as a `ContentChunk` row (`data_source_id`, `framework_id`, `text`, `order_index`) BEFORE embedding, so keyword retrieval works even if embedding fails. Each chunk SHALL additionally persist the provenance and classification metadata carried by its normalized evidence unit: `evidence_type` (one of `fact`, `example`, `code`, `warning`, `api`, `best_practice`, `reference`), `source_url`, `pinned_version`, `trust_tier`, `topic`, `skill`, and `concept`. These fields SHALL be nullable so that chunks produced by admin dataset upload (which has no such provenance) remain valid, and every new column SHALL declare a `server_default` on the model as well as in the migration so the `create_all` path and the Alembic path cannot build divergent schemas. On successful indexing it SHALL set `DataSource.chunk_count`, `DataSource.embedded`, and `DataSource.status = ready`. The `content_chunks.embedding` column SHALL be a pgvector `Vector` column, and the `vector` extension SHALL be created at application startup (`CREATE EXTENSION IF NOT EXISTS vector`) before `Base.metadata.create_all`.

#### Scenario: Chunks stored then marked ready
- **GIVEN** a dataset that produces N usable chunks
- **WHEN** `index_data_source` completes
- **THEN** N `ContentChunk` rows exist for the data source and framework, `DataSource.chunk_count = N`, and `DataSource.status = ready`

#### Scenario: pgvector extension enabled on startup
- **GIVEN** the backend starting up in the FastAPI lifespan
- **WHEN** the database is reachable
- **THEN** `CREATE EXTENSION IF NOT EXISTS vector` is executed before tables are created, enabling the `content_chunks.embedding` vector column

#### Scenario: Research chunk carries provenance
- **GIVEN** a normalized evidence unit from a research pack
- **WHEN** it is persisted as a `ContentChunk`
- **THEN** its `evidence_type`, `source_url`, `pinned_version`, `trust_tier`, `topic`, `skill`, and `concept` are stored alongside the text

#### Scenario: Upload chunk stores no provenance and stays valid
- **GIVEN** an admin-uploaded dataset chunk with no source URL, license, or version
- **WHEN** it is persisted
- **THEN** the provenance and classification columns are null, the row is valid, and retrieval treats it as an untiered source

### Requirement: Retrieval by cosine similarity with keyword and first-N fallback
The system SHALL retrieve up to `k` chunks (default 6) for a framework via `retrieve_chunks` (and its text-only wrapper `retrieve`) using a three-tier strategy: (1) vector search ordering by `ContentChunk.embedding.cosine_distance(query_vector)` when embeddings are available, reporting a similarity score of `max(0, 1 - distance)` and `method = "vector"`; (2) if no vector hits, keyword search using `ILIKE` on chunk text for query tokens longer than two characters (up to 8 tokens), with `method = "keyword"` and no score; (3) otherwise the first chunks ordered by `order_index`, with `method = "fallback"` and no score.

Retrieval SHALL exclude chunks whose `DataSource.is_disabled` is set, and SHALL exclude chunks belonging to a stale pack unless no non-stale pack is available.

When candidate chunks carry a `trust_tier`, the system SHALL re-rank them by a **deterministic composite rank** combining the semantic score, the trust weight, a version match against the requested pinned version, and a lesson-objective match — and SHALL report `method = "research"` for hits selected from a research pack. Conflict resolution between sources SHALL be by trust tier alone; the LLM SHALL NOT arbitrate which of two conflicting sources is correct.

The `score` field SHALL continue to mean raw cosine similarity in the range 0..1 (or `None` for keyword and fallback hits) and SHALL NOT be overwritten with the composite value; the composite rank SHALL be reported in a separate field so a stored score remains interpretable.

#### Scenario: Vector search returns scored chunks
- **GIVEN** a framework whose chunks have embeddings and a configured HF token
- **WHEN** `retrieve_chunks(db, framework_id, query, k)` is called
- **THEN** it returns up to `k` chunks ordered by ascending cosine distance, each with `method = "vector"` and `score = max(0, 1 - distance)`

#### Scenario: Keyword then first-N fallback when no vector hits
- **GIVEN** embeddings are unavailable or no embedded chunks match
- **WHEN** `retrieve_chunks` runs
- **THEN** it returns chunks whose text matches the query tokens via `ILIKE` (`method = "keyword"`), or if none match, the first `k` chunks by `order_index` (`method = "fallback"`), each with `score = None`

#### Scenario: Higher-trust source outranks a closer semantic match
- **GIVEN** two candidate chunks, one from official documentation (trust 100) and one from a lower-tier source, where the lower-tier chunk has a marginally higher cosine similarity
- **WHEN** composite ranking is applied
- **THEN** the official-documentation chunk ranks higher, and the ordering is reproducible for identical inputs

#### Scenario: Version mismatch is down-ranked
- **GIVEN** two chunks of equal semantic similarity and trust tier, one matching the requested pinned version and one not
- **WHEN** composite ranking is applied
- **THEN** the version-matching chunk ranks higher

#### Scenario: Raw similarity score is preserved
- **GIVEN** a research chunk selected by composite ranking
- **WHEN** it is returned
- **THEN** `score` still holds its raw cosine similarity, the composite rank is reported separately, and `method = "research"`

#### Scenario: Disabled source is never retrieved
- **GIVEN** a research pack whose `DataSource.is_disabled` is set
- **WHEN** `retrieve_chunks` runs for that framework
- **THEN** none of that pack's chunks appear in the results, even when they are the closest semantic matches

#### Scenario: Untiered chunks rank by semantics alone
- **GIVEN** a framework whose chunks all come from an admin upload and carry no `trust_tier`
- **WHEN** `retrieve_chunks` runs
- **THEN** ranking is the existing cosine ordering, `method` remains `vector` / `keyword` / `fallback`, and behavior is unchanged from before this change
