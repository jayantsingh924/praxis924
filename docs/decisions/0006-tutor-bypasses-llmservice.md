# 0006. Lesson tutor uses its own LangChain provider (no runtime failover), separate from `LLMService`

**Status:** Superseded (2026-07) — the standalone lesson-tutor drawer (`lesson-tutor.tsx`,
`tutor_chain.py`, `core/lc_setup.py`) was removed. It duplicated a capability Lucy (the AI Teacher
chat) already grew independently: a `ChatSession.lesson_id` + `lucy_service.build_grounding_context`
ground Lucy's replies in a lesson's own sections, using the failover-capable `LLMService` path this
ADR's non-failover carve-out was meant to avoid touching. The lesson viewer's "Ask Lucy" link now
opens that grounded chat directly; there is no second, separate tutor surface. Kept below for history.

**Original status:** Accepted
**Date:** 2026-06

## Context
The lesson tutor (`POST /content/items/{id}/tutor[/stream]`) needed streaming, lesson-grounded
chat built with LangChain's LCEL (`tutor_chain.py`) for prompt composition and streaming ergonomics
specific to that feature. The rest of the platform's LLM calls (generation, AI Teacher chat,
interview scoring, grading) already route through the hand-rolled `LLMService._chat()` described in
[0003](0003-llm-provider-priority-and-failover.md).

## Decision
Give the tutor its own provider singleton in `core/lc_setup.py`, chosen at startup by the same
Groq→Gemini→HF priority as `LLMService`, but **without** `LLMService`'s runtime failover — if the
tutor's chosen provider fails mid-request, it does not retry against the next provider. The tutor
context is capped at `_TUTOR_MAX_CONTEXT_CHARS` (~3000) and grounded only in the lesson's own
sections (not the framework's RAG dataset).

## Alternatives considered
- **Route the tutor through `LLMService` like everything else** — would have required either
  bending `LLMService` to support LangChain's LCEL streaming interface, or bending LCEL to fit
  `LLMService`'s interface; neither was a clean fit given LCEL's own composition/streaming model.
  Accepted the inconsistency rather than force one abstraction into the other.
- **Give the tutor failover too** — deferred rather than rejected outright; not implemented because
  it would mean duplicating `LLMService`'s failover logic inside the LCEL chain, and the tutor's
  usage pattern (interactive, low-stakes single Q&A) tolerates an occasional failed request better
  than generation or grading would.

## Consequences
- **This is a known inconsistency, not an oversight** — if the tutor's provider is down/quota'd,
  the tutor fails even if `LLMService` would have successfully failed over for the same underlying
  provider outage. Anyone debugging "tutor is broken but chat/generation still work" should check
  this ADR first.
- Two provider-selection code paths (`llm_service.py` and `core/lc_setup.py`) must be kept in sync
  manually if the provider priority or credentials scheme changes — there is no shared
  provider-selection abstraction between them today.
- If tutor reliability becomes a real problem, the fix is either adding failover to
  `core/lc_setup.py`/`tutor_chain.py`, or migrating the tutor onto `LLMService` — this ADR should
  be superseded by whichever is chosen, not silently edited.
