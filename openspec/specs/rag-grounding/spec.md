# RAG Grounding Specification

## Purpose
Describe the current behavior of Praxis924's RAG grounding pipeline: admins upload a JSON dataset per framework, which is chunked (alpaca-aware), embedded via Hugging Face at a fixed dimension, and stored in a pgvector column on `content_chunks`. At generation and tutor time the system retrieves the most relevant chunks for a framework using cosine-similarity vector search, degrading gracefully to keyword (`ILIKE`) matching and then a first-N fallback so grounding still works when embeddings are unavailable.

## Requirements

### Requirement: Per-framework dataset upload
The system SHALL let an admin upload a single JSON dataset file scoped to a framework via `POST /admin/frameworks/{fw_id}/datasource`, create a `DataSource` row (status `pending`) linked to that framework, and index it in a FastAPI background task (`index_data_source`). The endpoint SHALL be guarded by `require_admin`, reject an empty upload, and reject files larger than `MAX_UPLOAD_BYTES` (50 MB).

#### Scenario: Admin uploads a valid dataset
- **GIVEN** an authenticated admin and an existing framework `fw_id`
- **WHEN** they POST a non-empty JSON file under 50 MB to `/admin/frameworks/{fw_id}/datasource`
- **THEN** a `DataSource` row is created with `status = pending` and `framework_id = fw_id`, `index_data_source(ds.id, raw_bytes)` is scheduled as a background task, and the created `DataSource` is returned

#### Scenario: Empty or oversized upload rejected
- **GIVEN** an authenticated admin
- **WHEN** they upload an empty file, or a file exceeding `MAX_UPLOAD_BYTES` (50 MB)
- **THEN** the request fails with a `ValidationError` and no indexing is started

### Requirement: Alpaca-aware chunking
The system SHALL parse the uploaded bytes as UTF-8 JSON and split records into text passages via `chunk_records` / `_entry_to_text`. When a record is a dict containing `instruction` or `output` keys, it SHALL be rendered as an alpaca-style passage using the present fields (`Q: {instruction}`, `Input: {input}`, `A: {output}`); other dicts SHALL be serialized as JSON. Each chunk SHALL be truncated to `MAX_CHUNK_CHARS` (2000) characters, and the total number of indexed chunks SHALL be capped at `settings.MAX_INDEX_CHUNKS` (500).

#### Scenario: Alpaca record rendered as Q/Input/A passage
- **GIVEN** a dataset record `{"instruction": "...", "input": "...", "output": "..."}`
- **WHEN** `chunk_records` processes it
- **THEN** the chunk text is the joined `Q: ...` / `Input: ...` / `A: ...` lines, truncated to at most 2000 characters

#### Scenario: Invalid JSON or no usable records fails indexing
- **GIVEN** an uploaded file that is not valid UTF-8 JSON, or that yields no non-empty chunks
- **WHEN** `index_data_source` runs
- **THEN** the `DataSource.status` is set to `failed` with the error recorded on `DataSource.error`

### Requirement: Chunk storage in pgvector-backed table
The system SHALL persist each chunk as a `ContentChunk` row (`data_source_id`, `framework_id`, `text`, `order_index`) BEFORE embedding, so keyword retrieval works even if embedding fails. On successful indexing it SHALL set `DataSource.chunk_count`, `DataSource.embedded`, and `DataSource.status = ready`. The `content_chunks.embedding` column SHALL be a pgvector `Vector` column, and the `vector` extension SHALL be created at application startup (`CREATE EXTENSION IF NOT EXISTS vector`) before `Base.metadata.create_all`.

#### Scenario: Chunks stored then marked ready
- **GIVEN** a dataset that produces N usable chunks
- **WHEN** `index_data_source` completes
- **THEN** N `ContentChunk` rows exist for the data source and framework, `DataSource.chunk_count = N`, and `DataSource.status = ready`

#### Scenario: pgvector extension enabled on startup
- **GIVEN** the backend starting up in the FastAPI lifespan
- **WHEN** the database is reachable
- **THEN** `CREATE EXTENSION IF NOT EXISTS vector` is executed before tables are created, enabling the `content_chunks.embedding` vector column

### Requirement: Hugging Face embeddings at a fixed dimension
The system SHALL generate embeddings exclusively via Hugging Face (`EmbeddingService`, model `settings.EMBED_MODEL`, default `sentence-transformers/all-MiniLM-L6-v2`) through the HF Inference Providers feature-extraction router, batching inputs (batch size 32) and retrying transient failures with backoff. Embeddings SHALL be considered available only when `HF_TOKEN` is set. The `content_chunks.embedding` column dimension SHALL be fixed at `settings.EMBED_DIM` (384).

#### Scenario: Chunks embedded when HF token present
- **GIVEN** `HF_TOKEN` is configured and chunks are stored
- **WHEN** `embedding_service.embed(chunks)` returns one vector per chunk matching the row count
- **THEN** each `ContentChunk.embedding` is set and `DataSource.embedded = True`

#### Scenario: Missing/failed embeddings degrade to keyword-only
- **GIVEN** `HF_TOKEN` is absent, or the embedding call fails / returns a mismatched count
- **WHEN** `index_data_source` finishes
- **THEN** chunk rows are still persisted, `DataSource.embedded = False`, `DataSource.status = ready`, and a warning is logged that retrieval will be keyword-only

### Requirement: Retrieval by cosine similarity with keyword and first-N fallback
The system SHALL retrieve up to `k` chunks (default 6) for a framework via `retrieve_chunks` (and its text-only wrapper `retrieve`) using a three-tier strategy: (1) vector search ordering by `ContentChunk.embedding.cosine_distance(query_vector)` when embeddings are available, reporting a similarity score of `max(0, 1 - distance)` and `method = "vector"`; (2) if no vector hits, keyword search using `ILIKE` on chunk text for query tokens longer than two characters (up to 8 tokens), with `method = "keyword"` and no score; (3) otherwise the first chunks ordered by `order_index`, with `method = "fallback"` and no score.

#### Scenario: Vector search returns scored chunks
- **GIVEN** a framework whose chunks have embeddings and a configured HF token
- **WHEN** `retrieve_chunks(db, framework_id, query, k)` is called
- **THEN** it returns up to `k` chunks ordered by ascending cosine distance, each with `method = "vector"` and `score = max(0, 1 - distance)`

#### Scenario: Keyword then first-N fallback when no vector hits
- **GIVEN** embeddings are unavailable or no embedded chunks match
- **WHEN** `retrieve_chunks` runs
- **THEN** it returns chunks whose text matches the query tokens via `ILIKE` (`method = "keyword"`), or if none match, the first `k` chunks by `order_index` (`method = "fallback"`), each with `score = None`
