# 0001. Use Postgres + pgvector for RAG storage, not a separate vector DB

**Status:** Accepted
**Date:** 2026-06

## Context
Lesson generation can be grounded in an admin-uploaded dataset (RAG). That requires chunking the
dataset, embedding each chunk, and running similarity search over embeddings at generation time.
The rest of the app's data (users, curriculum, progress) already lives in PostgreSQL.

## Decision
Store embeddings directly in Postgres using the **pgvector** extension: `content_chunks.embedding`
is a `Vector(EMBED_DIM)` column (`EMBED_DIM=384`), created via the `pgvector/pgvector:pg16` Docker
image. Retrieval is cosine similarity search over that column, with `ILIKE` keyword search and a
first-N fallback when vector search comes back empty or the framework has no dataset.

## Alternatives considered
- **Dedicated vector DB** (Pinecone, Weaviate, Qdrant, etc.) — an extra service to run, monitor,
  and back up; another network hop per retrieval; another set of credentials/secrets. For this
  project's scale (one dataset per framework, admin-curated), the operational cost outweighed any
  retrieval-quality benefit.
- **In-memory / on-the-fly embedding** (no persistence) — would re-embed the dataset on every
  generation call, wasting HF quota and adding latency.

## Consequences
- One fewer moving part in production — Postgres is already the backup/restore/monitoring unit.
- Embeddings and the relational data they ground (lessons, frameworks) share transactional
  consistency — no dual-write problem between a vector store and the relational store.
- Retrieval quality is bounded by pgvector's indexing (no HNSW-specific tuning has been done yet);
  acceptable at current dataset sizes but would need revisiting if datasets grow to millions of
  chunks per framework.
- Embeddings always go through Hugging Face (`embeddings.py`) independent of whichever LLM
  provider is generating lesson text — see [0003](0003-llm-provider-priority-and-failover.md).
