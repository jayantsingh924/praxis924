# LLM Providers Specification

## Purpose
Praxis924 routes all text-generation (chat, lesson content, exercises, grading, interviews, roadmaps) through a single `LLMService` singleton that selects one provider at startup by a fixed priority (Groq → NVIDIA → Gemini → Hugging Face) and fails over down that same chain at runtime when the active provider returns nothing. Embeddings are handled separately by `EmbeddingService`, which always uses Hugging Face regardless of the chat provider. When no provider key is configured the service degrades to deterministic placeholder content so development works without credentials.

## Requirements

### Requirement: Startup provider selection by priority
The system SHALL select exactly one active chat provider at `LLMService` construction time using the fixed priority order Groq → NVIDIA → Gemini → Hugging Face, where the first provider whose key is configured wins. `GROQ_API_KEY` SHALL select `groq`; otherwise `NVIDIA_API_KEY` SHALL select `nvidia`; otherwise `GEMINI_API_KEY` SHALL select `gemini`; otherwise `HF_TOKEN` SHALL select `hf`. The chosen provider SHALL use its own model env var (`GROQ_MODEL`, `NVIDIA_MODEL`, `GEMINI_MODEL`, or `HF_MODEL`) with the documented default when unset.

#### Scenario: Groq key present wins over the others
- **GIVEN** `GROQ_API_KEY` is set (and `NVIDIA_API_KEY`/`GEMINI_API_KEY`/`HF_TOKEN` may or may not be set)
- **WHEN** `LLMService` is initialized
- **THEN** the active provider SHALL be `groq` using `GROQ_MODEL` (default `llama-3.3-70b-versatile`)

#### Scenario: Falls to NVIDIA, then Gemini, then Hugging Face
- **GIVEN** `GROQ_API_KEY` is empty but `NVIDIA_API_KEY` is set
- **WHEN** `LLMService` is initialized
- **THEN** the active provider SHALL be `nvidia` using `NVIDIA_MODEL` (default `meta/llama-3.1-8b-instruct`); with neither Groq nor NVIDIA keys, `GEMINI_API_KEY` SHALL select `gemini` using `GEMINI_MODEL` (default `gemini-2.0-flash`); and if only `HF_TOKEN` is set the active provider SHALL be `hf` using `HF_MODEL` (default `Qwen/Qwen2.5-72B-Instruct`)

### Requirement: All chat routed through _chat
The system SHALL route every non-streaming chat completion through `LLMService._chat`, which dispatches to the active provider's query function (`_query_groq`, `_query_nvidia`, `_query_gemini`, or `_query_huggingface`). Higher-level generation methods (`chat_response`, `optimize_content`, `generate_section`, `score_section`, `generate_exercises`, `generate_syllabus`, `generate_coding_challenge`, `grade_code`, `interview_question`, `interview_evaluate`, `generate_roadmap`, etc.) SHALL obtain model output only via `_chat` (through the `_run_llm` helper) and SHALL NOT call a provider HTTP endpoint directly.

#### Scenario: Generation method delegates to _chat
- **GIVEN** an active provider is configured
- **WHEN** any generation method such as `generate_section` needs model output
- **THEN** it SHALL call `_run_llm`, which calls `_chat`, which dispatches to the active provider's query function

### Requirement: Runtime failover down the priority chain
When the active provider produces no usable result, the system SHALL fail over to the remaining providers in the fixed order Groq → NVIDIA → Gemini → HF (skipping the already-tried active provider, and skipping any provider currently in cooldown unless every provider is cooling down, in which case the full chain is tried anyway rather than giving up) and return the first non-empty result. `_chat` SHALL log a failover warning when a non-primary provider answers, and SHALL return `None` only when every provider in the chain yields nothing. Provider query functions SHALL treat non-retryable client errors (HTTP 400/401/402/403/404) and exhausted retries as "nothing" so the chain advances; `_query_groq` SHALL retry HTTP 429 rate limits honoring `Retry-After`/"try again in Xs" hints but SHALL bail out immediately on daily-quota (TPD / "per day") exhaustion so failover proceeds.

#### Scenario: Groq quota exhausted fails over to next provider
- **GIVEN** Groq is the active provider and returns a 429 daily-quota exhaustion (or otherwise yields nothing)
- **WHEN** `_chat` is called
- **THEN** the system SHALL try Gemini then HF and return the first non-empty result, logging a failover warning; if all yield nothing it SHALL return `None`

### Requirement: Embeddings always via Hugging Face
The system SHALL generate text embeddings exclusively through `EmbeddingService` against the Hugging Face Inference Providers feature-extraction endpoint, independent of which chat provider is active. It SHALL use `EMBED_MODEL` (default `sentence-transformers/all-MiniLM-L6-v2`) at dimension `EMBED_DIM` (384) and SHALL require `HF_TOKEN` to be available. When `HF_TOKEN` is absent or a call fails after retries, `embed` SHALL return `None` so callers fall back to keyword retrieval.

#### Scenario: Embeddings use HF even when chat provider is Groq
- **GIVEN** Groq is the active chat provider and `HF_TOKEN` is set
- **WHEN** `embedding_service.embed(texts)` is called
- **THEN** it SHALL call the Hugging Face feature-extraction endpoint using `EMBED_MODEL` and return one vector per input

#### Scenario: No HF token disables embeddings
- **GIVEN** `HF_TOKEN` is empty
- **WHEN** `embedding_service.embed(texts)` is called
- **THEN** it SHALL return `None` (embeddings unavailable), signaling callers to use keyword retrieval

### Requirement: Groq requires a browser-like User-Agent
The system SHALL send a browser-like `User-Agent` header (`Mozilla/5.0 (compatible; Praxis924/1.0; +https://praxis924.local)`) on every request to the Groq endpoint, for both non-streaming (`_query_groq`) and streaming (`stream_chat`) calls, because Groq sits behind Cloudflare which rejects the default urllib User-Agent with HTTP 403 (Cloudflare error 1010).

#### Scenario: Groq call includes the User-Agent header
- **GIVEN** Groq is being called (streaming or non-streaming)
- **WHEN** the HTTP request to `api.groq.com` is built
- **THEN** it SHALL include the `User-Agent: Mozilla/5.0 (compatible; Praxis924/1.0; +https://praxis924.local)` header alongside the Authorization bearer token

### Requirement: Deterministic placeholder content when no provider is configured
When no provider key is configured (`available` is false because `GROQ_API_KEY`, `GEMINI_API_KEY`, and `HF_TOKEN` are all empty), the system SHALL return deterministic development fallbacks instead of calling any provider. Methods that persist content (e.g. `generate_section`, `generate_exercises` under strict callers, `revise_section`, `restructure_syllabus`) SHALL follow their documented no-provider behavior; `generate_section` returns a placeholder markdown block, `generate_syllabus` returns a small generic outline, `score_section` returns 8, and `chat_response`/streaming return a fixed "AI service not configured/unavailable" message.

#### Scenario: No keys yields placeholder instead of an API call
- **GIVEN** `GROQ_API_KEY`, `GEMINI_API_KEY`, and `HF_TOKEN` are all empty
- **WHEN** `generate_section` or `generate_syllabus` is called
- **THEN** the system SHALL return deterministic placeholder content (a placeholder section / a small generic outline) without making any provider HTTP request

### Requirement: LangChain access to the LLM goes through a Runnable adapter over LLMService
The system SHALL expose a LangChain `Runnable` adapter (`services/llm_runnable.py`) — plus a `BaseChatModel`-compatible shim where LangGraph requires one — that delegates to `LLMService._chat()` and `LLMService.stream_chat()`. This adapter SHALL be the **only** sanctioned way for graph/LangChain code to reach the LLM. Everything the platform depends on lives inside `LLMService` and is invisible to LangChain: per-call failover down the Groq → NVIDIA → Gemini → HF chain, the Redis response cache keyed on `sha256(messages)`, the browser-like Groq `User-Agent` header required to get past Cloudflare, daily-quota (TPD) bail-out behavior, and the deterministic no-provider placeholder path. Binding a single provider at build time discards all of them — that is precisely the regression that made the previous LangChain tutor a liability and led to its removal.

#### Scenario: Graph node reaches the LLM through the adapter
- **GIVEN** graph or LangChain code that needs model output
- **WHEN** it invokes the LLM
- **THEN** it does so via the `Runnable` adapter, which delegates to `LLMService._chat()` / `LLMService.stream_chat()`

#### Scenario: Failover is preserved through the adapter
- **GIVEN** the active (primary) provider yields nothing for a call made through the adapter
- **WHEN** the call is executed
- **THEN** `LLMService` fails over to the next provider in the fixed Groq → NVIDIA → Gemini → HF order and the adapter returns that provider's result, exactly as a direct `_chat` call would

#### Scenario: Response cache and Groq User-Agent still apply through the adapter
- **GIVEN** a call issued through the adapter whose messages hash to an existing Redis cache entry
- **WHEN** the call is executed
- **THEN** the cached response is returned without a provider request; and when a Groq request is actually made through the adapter it carries the browser-like `User-Agent` header

#### Scenario: No provider configured still yields the placeholder path
- **GIVEN** `GROQ_API_KEY`, `GEMINI_API_KEY`, and `HF_TOKEN` are all empty
- **WHEN** graph code invokes the adapter
- **THEN** `LLMService`'s deterministic no-provider fallback behavior applies and no provider HTTP request is made

### Requirement: Native LangChain provider classes are banned outside llm_service
The system SHALL NOT import LangChain's native provider/chat-model classes (`ChatGroq`, `ChatGoogleGenerativeAI`, `HuggingFaceEndpoint`, and equivalents) in any module other than `llm_service.py`. Constructing one binds a single provider at build time, silently losing per-call failover, the response cache, the Groq `User-Agent` header, and quota handling — a failure that is invisible until an outage. Nor SHALL `with_fallbacks()` over native provider classes be used as a substitute: it re-implements a failover chain that `LLMService` already owns, creating two sources of truth that drift. This SHALL be enforced by an AST-based import-guard test that fails CI on violation, rather than by convention alone.

#### Scenario: Import guard fails CI on a native provider import
- **GIVEN** a module outside `llm_service.py` that imports `ChatGroq`, `ChatGoogleGenerativeAI`, or `HuggingFaceEndpoint`
- **WHEN** the AST-based import-guard test runs
- **THEN** the test fails and CI blocks the change

#### Scenario: Compliant graph code passes the guard
- **GIVEN** graph code that imports only the `Runnable` adapter from `services/llm_runnable.py`
- **WHEN** the import-guard test runs
- **THEN** the test passes

#### Scenario: with_fallbacks over native models is not an accepted alternative
- **GIVEN** a proposal to compose native LangChain provider classes with `with_fallbacks()` instead of using the adapter
- **WHEN** the code is reviewed or the import guard runs
- **THEN** it is rejected, because the native provider imports it requires are banned and the failover chain must have exactly one source of truth in `LLMService`
