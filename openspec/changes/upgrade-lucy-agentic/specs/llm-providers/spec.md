# LLM Providers — Delta

## ADDED Requirements

### Requirement: LangChain access to the LLM goes through a Runnable adapter over LLMService
The system SHALL expose a LangChain `Runnable` adapter (`services/llm_runnable.py`) — plus a `BaseChatModel`-compatible shim where LangGraph requires one — that delegates to `LLMService._chat()` and `LLMService.stream_chat()`. This adapter SHALL be the **only** sanctioned way for graph/LangChain code to reach the LLM. Everything the platform depends on lives inside `LLMService` and is invisible to LangChain: per-call failover down the Groq → Gemini → HF chain, the Redis response cache keyed on `sha256(messages)`, the browser-like Groq `User-Agent` header required to get past Cloudflare, daily-quota (TPD) bail-out behavior, and the deterministic no-provider placeholder path. Binding a single provider at build time discards all of them — that is precisely the regression that made the previous LangChain tutor a liability and led to its removal.

#### Scenario: Graph node reaches the LLM through the adapter
- **GIVEN** graph or LangChain code that needs model output
- **WHEN** it invokes the LLM
- **THEN** it does so via the `Runnable` adapter, which delegates to `LLMService._chat()` / `LLMService.stream_chat()`

#### Scenario: Failover is preserved through the adapter
- **GIVEN** the active (primary) provider yields nothing for a call made through the adapter
- **WHEN** the call is executed
- **THEN** `LLMService` fails over to the next provider in the fixed Groq → Gemini → HF order and the adapter returns that provider's result, exactly as a direct `_chat` call would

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
