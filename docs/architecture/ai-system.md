# AI System — Praxis924

Canonical reference for everything AI/LLM in this codebase: providers, prompt lifecycle,
the generation/review pipeline, RAG, embeddings, cost, and what's planned but not yet built.
Read this instead of hunting across ADRs / status docs for AI-specific detail.

> **Last reviewed:** 2026-12-20
>
> The provider chain is **OpenAI → OpenRouter → Groq → NVIDIA → Gemini → HF**
> (`backend/app/integrations/ai/llm_service.py`). OpenAI and OpenRouter cost money and are skipped
> in production unless `ALLOW_PAID_PROVIDERS=true`, so production in practice runs
> **Groq → NVIDIA → Gemini → HF**. If a doc disagrees, the code wins.

## 1. Providers & failover

Single `LLMService` singleton (`backend/app/integrations/ai/llm_service.py`). All chat — generation,
Lucy, mock interview, grading — routes through `_chat()`, which fails over across the chain
rather than hard-depending on one provider.

| Provider | Model (default, overridable via settings) | Cooldown on failure |
|---|---|---|
| OpenAI *(paid)* | `gpt-4o-mini` | 60s |
| OpenRouter *(paid)* | `meta-llama/llama-3.3-70b-instruct` | 120s |
| Groq | `meta-llama/llama-4-scout-17b-16e-instruct` | 300s |
| NVIDIA | `meta/llama-3.3-70b-instruct` | 120s |
| Gemini | `gemini-2.0-flash` | 60s |
| Hugging Face | `Qwen/Qwen2.5-72B-Instruct` | 60s (last resort, no daily quota) |

Defaults are in `backend/app/core/config.py` (`*_MODEL`); cooldowns in `LLMService._DEFAULT_COOLDOWN`.

- `_chat()` builds `full_chain = [preferred_provider] + others`, drops paid providers when they
  aren't allowed, skips any provider currently in cooldown, and tries each in order until one
  returns non-empty output (`LLMService._chat`).
  Cooldown backs off up to `_MAX_COOLDOWN = 900s` on repeated failure.
- Startup picks the *preferred* provider by priority (first configured API key wins); failover
  still walks the rest of the chain per-call. No key configured anywhere → deterministic
  placeholder content (dev fallback), never a hard error.
- **Embeddings always use Hugging Face**, independent of whichever provider is preferred for
  chat — see §4.
- **Response cache:** Redis, key = SHA-256(`messages`, `temperature`, `max_tokens`), TTL 3600s
  (`LLMService._CACHE_TTL_SECONDS`). Pure optimization — fails open if Redis is down.
  Rationale + rejected alternatives: ADR-0007.
- Why this shape at all (vs. round-robin, vs. single-provider): ADR-0003.

## 2. Generation pipeline & review loop

`backend/app/domains/curriculum/workflows/generation_workflow.py`, run as a **DBOS durable workflow** (survives
crashes/restarts mid-pipeline without corrupting state — ADR-0004). Step order: grounded source →
4 sections → exercises → persist. Each run is a `generate-lesson` trace when Langfuse is on
([langfuse.md](langfuse.md)).

Review loop constants (`backend/app/domains/curriculum/services/content_generation.py`):
- `SCORE_THRESHOLD = 7`
- `MAX_IMPROVE_ROUNDS = 2`
- `MAX_SOURCE_CHARS = 3000` (grounded source cap — re-sent every prompt, controls TPM burn)

Loop (`generation_workflow.py`, mirrored in the fill-gaps workflow): generate →
score → while `score < SCORE_THRESHOLD and rounds < MAX_IMPROVE_ROUNDS`: improve, re-score.
No dedicated `ReviewRun`/`LessonReviewRun` model exists yet — score + rounds live inline on
`LessonSection`. A persisted per-attempt review-run table is **planned, not built** (tracked in
`../project-status.md`, next-sprint scope — see §6 Taxonomy for the same sprint).

`LLMUnavailableError` (raised when a step gets no output from any provider) leaves the lesson in
a re-runnable state instead of persisting partial/placeholder content.

## 3. Exercise planner

`backend/app/domains/curriculum/services/exercise_planner.py` (added most recently — see CHANGELOG/git log for
when). Two responsibilities:
- `validate_metadata()`: sanitizes LLM-extracted `LessonMetadata`; currently forces
  `exercise_capabilities = [mcq]` — **exercises are MCQ-only platform-wide** by explicit design
  (`fill_blank`/`calculation` exist as legacy exercise kinds elsewhere in the model but the
  planner does not target them; see ADR candidate "mcq-only" if/when one is written).
- `plan_exercises()`: builds one `ExerciseSlot` per target exercise count, round-robining
  capability × learning objective so each generated exercise maps to a distinct objective
  instead of clustering on whichever objective the LLM favors.

Wired into both the main generation workflow (`generation_workflow.py`: extract metadata
→ validate → plan → generate per slot) and the fill-gaps workflow.

## 4. RAG & embeddings

- **Embedding model:** `settings.EMBED_MODEL` (`sentence-transformers/all-MiniLM-L6-v2`),
  dim `settings.EMBED_DIM = 384`, always via Hugging Face regardless of chat provider
  (`backend/app/integrations/embeddings/embeddings.py`). Batches of 32, retries 4x.
- **Storage:** pgvector (`content_chunks.embedding`, `Vector(384)`) — chosen over a dedicated
  vector DB to avoid an extra service for this project's scale (ADR-0001). No HNSW index
  tuning yet; revisit if corpus size grows enough to matter.
- **Indexing** (`backend/app/domains/curriculum/services/datasource_service.py::index_data_source`): chunks are stored *before*
  embedding, so keyword search still works if embedding fails outright. `MAX_CHUNK_CHARS = 2000`,
  capped by `settings.MAX_INDEX_CHUNKS`.
- **Retrieval** (`datasource_service.py::retrieve_chunks`): vector search (cosine distance) →
  falls back to `ILIKE` keyword match → falls back to first-N chunks. Each result carries which
  `method` served it, so retrieval degradation is visible, not silent.
- `search_lessons()` layers the same idea for the learner-facing search bar: ILIKE text search +
  vector search over chunks, mapped back to parent lessons.

## 5. Prompts, tracing & cost

- **Prompts** — all prompt text lives in `prompts.py` files (plain data, enforced by tests) and is
  used through `PromptSpec`s from the `prompts_langfuse.py` beside each one. Langfuse can serve a
  newer labelled version without a deploy; the code text is always the fallback.
  → **[prompts.md](prompts.md)**
- **Tracing & cost** — with Langfuse keys set, every lesson generation, admin planning call, Lucy
  turn and code explanation is a trace, and every LLM call a generation carrying model, tokens,
  failover attempt and prompt name/version. Learner content is redacted. The admin dashboard's
  **AI usage** panel shows metered cost per feature, per lesson and per prompt from Langfuse.
  → **[langfuse.md](langfuse.md)**

Both are off by default and the app runs the same without them. The older qualitative per-feature
cost table is in `../project-status.md` §7.

## 6. Taxonomy

Taxonomy is curriculum-owned: the `TaxonomyEntry` model is in
`backend/app/domains/curriculum/models/content.py`, and seeding/classification logic lives in
`backend/app/domains/curriculum/services/taxonomy_service.py`. The admin classifier route is in
`backend/app/domains/curriculum/api/admin.py`; startup seeds the taxonomy idempotently.

## 7. LangGraph & LangChain

Adopted under [ADR 0009](../decisions/0009-langgraph-over-a-runnable-never-native-providers.md):
LangGraph/LangChain code talks to LLMs only through `LLMServiceRunnable`
(`backend/app/integrations/ai/llm_runnable.py`), which wraps `llm_service` — so failover, caching
and tracing still apply. Native LangChain provider classes are banned and a test enforces it.

Lucy's tutor graph lives in the private engine (`praxis924-core`, `praxis924_engine/tutor/graph.py`);
the open-source basic engine's tutor has no graph and calls `llm_service` directly.

## See also

- `docs/decisions/0001-postgres-pgvector-for-rag.md`
- `docs/decisions/0003-llm-provider-priority-and-failover.md` (the rationale; the current chain is in §1)
- `docs/decisions/0004-dbos-durable-generation-workflow.md`
- `docs/decisions/0006-tutor-bypasses-llmservice.md`
- `docs/decisions/0007-redis-llm-response-cache.md`
- `docs/decisions/0009-langgraph-over-a-runnable-never-native-providers.md`
- [`prompts.md`](prompts.md) — where prompts live, how to change them, Langfuse overrides
- [`langfuse.md`](langfuse.md) — tracing, redaction, the AI usage panel
- [`../project-status.md`](../project-status.md) — qualitative cost analysis, current sprint scope
- [`codebase-report.md`](codebase-report.md) — where AI fits in the overall system
