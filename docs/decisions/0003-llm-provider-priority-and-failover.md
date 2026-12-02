# 0003. LLM provider priority (Groq → NVIDIA → Gemini → HF) with runtime failover in `LLMService`

**Status:** Accepted
**Date:** 2026-06

## Context
Lesson generation, the AI Teacher chat, mock interviews, and grading all need an LLM. The project
relies on free/low-cost provider tiers, which have tight and unpredictable rate limits (HF 402,
Gemini 429 `limit:0`, Groq 429 TPM) — a single-provider dependency would mean frequent, visible
outages for learners.

## Decision
One `LLMService` singleton chooses a provider at startup by priority — **Groq** (if
`GROQ_API_KEY` set) → **NVIDIA NIM** (`NVIDIA_API_KEY`) → **Gemini** (`GEMINI_API_KEY`) →
**Hugging Face** (`HF_TOKEN`) — and every
call to `_chat()` fails over to the next provider in priority order if the current one errors or
is quota-exhausted. If no key is configured at all, the service falls back to deterministic
placeholder content so local dev never hard-fails. Embeddings always use HF regardless of which
provider is generating chat text (see [0001](0001-postgres-pgvector-for-rag.md)) — embeddings and
generation are independent axes.

## Alternatives considered
- **Pin to a single provider** — simplest, but ties the whole platform's uptime to one free tier's
  rate limits; rejected given repeated real quota exhaustion during development.
- **Round-robin / load-balance across providers** — spreads load but doesn't express "prefer the
  best/cheapest provider first," and is harder to reason about when debugging a specific response.
  Priority + failover gives a deterministic preferred path with resilience as the exception case,
  not the norm.

## Consequences
- Adding a new provider means adding it to the priority chain in `llm_service.py`, not rewiring
  every call site — `_chat()` is the single choke point generation, chat, interview, and grading
  all route through.
- The grounded `source` text sent in prompts is capped (`MAX_SOURCE_CHARS`, ~3000) specifically to
  conserve tokens-per-minute headroom across whichever provider is active.
- Groq sits behind Cloudflare, so its requests must send a `User-Agent` header or get an HTTP 403 —
  a provider-specific quirk this abstraction has to carry.
- This failover behavior does **not** extend to the lesson tutor — see
  [0006](0006-tutor-bypasses-llmservice.md) for why that path is intentionally separate.
