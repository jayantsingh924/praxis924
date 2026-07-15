# AI System — Praxis924

Canonical reference for everything AI/LLM in this codebase: providers, prompt lifecycle,
the generation/review pipeline, RAG, embeddings, cost, and what's planned but not yet built.
Read this instead of hunting across CLAUDE.md / ADRs / status docs for AI-specific detail.

> **Correction (2026-07):** CLAUDE.md and `docs/decisions/0003-llm-provider-priority-and-failover.md`
> both describe the provider chain as **Groq → Gemini → HF**. The actual code
> (`backend/app/services/llm_service.py:98-127`) also includes **NVIDIA**: the real chain is
> **Groq → NVIDIA → Gemini → HF**. Both `PROJECT_ARCHITECTURE_AND_STATUS.md` and
> `PROJECT_STATUS.md` already flag this drift; treat this file and the code as authoritative
> until CLAUDE.md/ADR-0003 are updated to match.

## 1. Providers & failover

Single `LLMService` singleton (`backend/app/services/llm_service.py`). All chat — generation,
Lucy, mock interview, grading — routes through `_chat()`, which fails over across the chain
rather than hard-depending on one provider.

| Provider | Model (default, overridable via settings) | Cooldown on failure |
|---|---|---|
| Groq | `llama-3.3-70b-versatile` | 300s |
| NVIDIA | `meta/llama-3.1-8b-instruct` | 120s |
| Gemini | `gemini-2.0-flash` | 60s |
| Hugging Face | `Qwen/Qwen2.5-72B-Instruct` | none (last resort, no daily quota) |

- `_chat()` builds `full_chain = [preferred_provider] + others`, skips any provider currently in
  cooldown, tries each in order until one returns non-empty output (`llm_service.py:401-440`).
  Cooldown backs off up to `_MAX_COOLDOWN = 900s` on repeated failure.
- Startup picks the *preferred* provider by priority (first configured API key wins); failover
  still walks the rest of the chain per-call. No key configured anywhere → deterministic
  placeholder content (dev fallback), never a hard error.
- **Embeddings always use Hugging Face**, independent of whichever provider is preferred for
  chat — see §4.
- **Response cache:** Redis, key = SHA-256(`messages`, `temperature`, `max_tokens`), TTL 3600s
  (`_CACHE_TTL_SECONDS`, `llm_service.py:72`). Pure optimization — fails open if Redis is down.
  Rationale + rejected alternatives: ADR-0007.
- Why this shape at all (vs. round-robin, vs. single-provider): ADR-0003.

## 2. Generation pipeline & review loop

`backend/app/services/generation_workflow.py`, run as a **DBOS durable workflow** (survives
crashes/restarts mid-pipeline without corrupting state — ADR-0004) — see CLAUDE.md's "Lesson
generation" flow for the full step order (grounded source → 4 sections → exercises → persist).

Review loop constants (`content_generation.py:34-40`):
- `SCORE_THRESHOLD = 7`
- `MAX_IMPROVE_ROUNDS = 2`
- `MAX_SOURCE_CHARS = 3000` (grounded source cap — re-sent every prompt, controls TPM burn)

Loop (`generation_workflow.py:296-299`, mirrored in `fill_gaps_workflow:523-526`): generate →
score → while `score < SCORE_THRESHOLD and rounds < MAX_IMPROVE_ROUNDS`: improve, re-score.
No dedicated `ReviewRun`/`LessonReviewRun` model exists yet — score + rounds live inline on
`LessonSection`. A persisted per-attempt review-run table is **planned, not built** (tracked in
`PROJECT_STATUS.md`, next-sprint scope — see §6 Taxonomy for the same sprint).

`LLMUnavailableError` (raised when a step gets no output from any provider) leaves the lesson in
a re-runnable state instead of persisting partial/placeholder content.

## 3. Exercise planner

`backend/app/services/exercise_planner.py` (added most recently — see CHANGELOG/git log for
when). Two responsibilities:
- `validate_metadata()`: sanitizes LLM-extracted `LessonMetadata`; currently forces
  `exercise_capabilities = [mcq]` — **exercises are MCQ-only platform-wide** by explicit design
  (`fill_blank`/`calculation` exist as legacy exercise kinds elsewhere in the model but the
  planner does not target them; see ADR candidate "mcq-only" if/when one is written).
- `plan_exercises()`: builds one `ExerciseSlot` per target exercise count, round-robining
  capability × learning objective so each generated exercise maps to a distinct objective
  instead of clustering on whichever objective the LLM favors.

Wired into both the main generation workflow (`generation_workflow.py:316-338`: extract metadata
→ validate → plan → generate per slot) and `fill_gaps` (`:377-399`).

## 4. RAG & embeddings

- **Embedding model:** `settings.EMBED_MODEL` (`sentence-transformers/all-MiniLM-L6-v2`),
  dim `settings.EMBED_DIM = 384`, always via Hugging Face regardless of chat provider
  (`embeddings.py`). Batches of 32, retries 4x.
- **Storage:** pgvector (`content_chunks.embedding`, `Vector(384)`) — chosen over a dedicated
  vector DB to avoid an extra service for this project's scale (ADR-0001). No HNSW index
  tuning yet; revisit if corpus size grows enough to matter.
- **Indexing** (`datasource_service.py::index_data_source`): chunks are stored *before*
  embedding, so keyword search still works if embedding fails outright. `MAX_CHUNK_CHARS = 2000`,
  capped by `settings.MAX_INDEX_CHUNKS`.
- **Retrieval** (`datasource_service.py::retrieve_chunks`): vector search (cosine distance) →
  falls back to `ILIKE` keyword match → falls back to first-N chunks. Each result carries which
  `method` served it, so retrieval degradation is visible, not silent.
- `search_lessons()` layers the same idea for the learner-facing search bar: ILIKE text search +
  vector search over chunks, mapped back to parent lessons.

## 5. Prompt inventory & cost

The full prompt-by-prompt table (function → file → used by → status) and the per-feature cost/
call-shape table (providers used → calls per action → token shape → caching → cost risk) live in
`PROJECT_STATUS.md` (§6 "AI Prompt Inventory", §7 "AI Cost / Call Shape Analysis") — they change
often enough (new prompts, new features) that duplicating them here would just rot. Two standing
gaps worth knowing about without opening that file:
- **Prompt versions are not stored on generation runs** — if a prompt changes, there's no record
  of which version produced a given lesson's content.
- **No global AI cost accounting dashboard** exists; cost risk today is a qualitative table, not
  metered spend.

## 6. Taxonomy (planned, not implemented)

There is no taxonomy code anywhere in `backend/app/services/`. It's the **next planned sprint**
(paired with the review-run work in §2), per `PROJECT_STATUS.md` and the approved-but-unbuilt
plan doc `docs/plans/ai-content-qa-and-taxonomy-check.md`. Planned shape (subject to change before
it's actually built): a `taxonomy_entries` table + a "lookup-first" classifier prompt
(`classify_technology` — check existing taxonomy entries before asking the LLM to invent a new
one, to keep the taxonomy from drifting into near-duplicate tags over time).

## 7. Future: LangGraph

Not adopted. `ADR-0006` ("tutor bypasses LLMService") is the closest existing decision record
touching multi-step/agentic LLM orchestration in this repo, though it's about the now-removed
standalone tutor, not a LangGraph evaluation. If/when a genuinely multi-step *agentic* (not just
review-loop) flow is proposed, write a new ADR rather than retrofitting one of the existing ones —
don't treat this section as that ADR.

## See also

- `docs/decisions/0001-postgres-pgvector-for-rag.md`
- `docs/decisions/0003-llm-provider-priority-and-failover.md` (chain is stale — see correction above)
- `docs/decisions/0004-dbos-durable-generation-workflow.md`
- `docs/decisions/0006-tutor-bypasses-llmservice.md`
- `docs/decisions/0007-redis-llm-response-cache.md`
- `PROJECT_STATUS.md` — prompt inventory, cost analysis, current sprint scope
- `PROJECT_ARCHITECTURE_AND_STATUS.md` — where AI fits in the overall system
