# 0009. LangGraph reaches the LLM only through a Runnable over `LLMService` — never native provider classes

**Status:** Accepted
**Date:** 2026-07-17
**Supersedes in practice:** [0006](0006-tutor-bypasses-llmservice.md) (the non-failover carve-out it
granted is now banned outright, and enforced by a test rather than by convention)

## Context

`upgrade-lucy-agentic` brought LangChain back into the codebase — the second time. The first time
ended badly, and understanding exactly *how* is the whole point of this ADR.

ADR 0006 carved out a tutor that used its own LangChain provider, deliberately bypassing
`LLMService`. The mechanism was `core/lc_setup.py`:

```python
if settings.GROQ_API_KEY:
    return ChatGroq(...)
```

That binds **one provider at build time**, and silently discards everything `LLMService._chat()` does
per **call**:

* failover down the Groq → NVIDIA → Gemini → HF chain when a provider returns nothing — so a
  quota-exhausted primary no longer takes the platform down;
* the provider cooldown list (skip one that just hit a daily quota);
* the Redis response cache, keyed on `sha256(messages)`;
* Groq's mandatory `User-Agent` header (it sits behind Cloudflare, which 403s the default urllib one);
* the deterministic no-key placeholder that makes dev and CI work without credentials.

None of that was visible in a diff, and **nothing tested for it**. The tutor became a liability, was
quietly unwired, and its files sat in the tree as dead code for months — with `specs/tutor` still
describing it as live and `CLAUDE.md` and `docs/project-status.md` contradicting each other about it.
`lc_setup._build_llm()` remained a copy-paste-ready example of the exact anti-pattern.

Bringing LangGraph in next to that corpse, without a guard, would have invited the same regression.

## Decision

**1. `services/llm_runnable.py` is the only sanctioned path from LangChain/LangGraph code to an LLM.**
`LLMServiceRunnable` wraps `LLMService` and returns `AIMessage`/`AIMessageChunk`, so it drops in
wherever LangChain expects a chat model. Everything above keeps applying, from one source of truth.

**2. Native LangChain provider classes are banned outside `llm_service.py`, enforced by CI.**
`test_llm_runnable.py` walks `app/` with an AST check and fails the build if any module imports
`ChatGroq`, `ChatGoogleGenerativeAI`, `HuggingFaceEndpoint` or `ChatHuggingFace`. The guard was
validated by deliberately breaking it: a probe module importing `ChatGroq` turns it red; removing the
probe turns it green. *A guard nobody has watched fail is not a guard.*

**3. Wrap, don't re-implement.** `with_fallbacks()` over native models was rejected: it would rebuild
the failover chain in a second place and drift from `LLMService`.

**4. Lucy's tools are marker + JSON, not native tool-calls.** The four providers do not share a
tool-calling API (Groq/NVIDIA are OpenAI-shaped, Gemini has its own function-calling types, HF varies
by model) and `_chat` fails over *between* them — so a turn could start on a tool-capable provider and
fail over to one that isn't, breaking the very failover this ADR protects. The model instead emits
`[[TOOL]]{"tool":…,"args":…}`, which behaves identically on all four. This is also the house pattern:
`review_lesson`, `classify_technology` and `generate_syllabus` all prompt for strict JSON and parse
with `_safe_json_dict`.

**5. LangGraph is adopted for the tool cycle, and for nothing else.** The graph exists to call a tool,
observe, and decide again. Every other part of a Lucy turn is a straight line and gains nothing from a
graph.

## Consequences

* The regression that killed the tutor is now caught by a test, not by review.
* Some glue code exists (message-vocabulary conversion) that a native model wouldn't need. That is the
  price of one source of truth for provider behaviour, and it is cheap.
* Tool-calling quality is lower than native function-calling: a model can malform the JSON. It then
  reads as an ordinary answer, so the failure degrades to "no tool used" rather than to an error.
* If native tool-calling is ever wanted, it must be added **inside `LLMService`** (with a per-provider
  mapping and a decision about what failover to a non-tool provider means) — not by reaching for
  `ChatGroq` in graph code.

## Reversal condition

This decision hangs entirely on the tool cycle surviving. **If Lucy's tools and the 7-step correction
protocol are ever descoped, delete the graph rather than defend it** — wrapping a linear function in a
state machine buys nothing. That escape hatch is deliberate and is recorded in
`openspec/changes/upgrade-lucy-agentic/design.md` (Decision 1), which also notes that LangGraph buys
*nothing* for roadmap steps 1-4 and 6-8.

## References

* `openspec/changes/upgrade-lucy-agentic/design.md` — Decisions 1, 2, 3, 10b
* [ADR 0006](0006-tutor-bypasses-llmservice.md) — the carve-out this replaces
* [ADR 0007](0007-redis-llm-response-cache.md) — the cache a native provider class would bypass
