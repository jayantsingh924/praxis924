<!--
Praxis924 — AI Engineering course curriculum (research-backed, completeness-audited).
Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
-->

# AI Engineering — Course Curriculum

A **hands-on, code-first** course, **beginner → advanced**, that **starts at LLMs** (no classical
ML/DL prerequisite; assumes only basic Python) and goes **end-to-end to production**. Concepts are
**provider-neutral**, with examples across **Anthropic Claude, OpenAI, Google Gemini** and common
tools (**LangGraph/LangChain, LlamaIndex, smolagents**, vector DBs **pgvector/Chroma/Pinecone**,
**MCP**, structured-gen **Instructor/Outlines**, eval **Ragas/LangSmith/Langfuse**, serving **Ollama/vLLM**).

**Maps to Praxis924:** Technology **"AI Engineering"** → each module = a **Framework** → each lesson =
a **ContentItem**. **~96 lessons across 13 modules (0–12)**, ordered basics → advanced.

> Grounded in: Chip Huyen, *AI Engineering* (2025); Hugging Face LLM + Agents courses; DeepLearning.AI
> catalog; Anthropic *Building Effective Agents*; Ragas; Anthropic/OpenAI/Google docs. Then hardened
> by a **two-lens completeness audit** (production + curriculum) — see the changelog at the bottom.
> ⚠️ = fast-moving/contested, revisit before publishing.

---

## Module 0 — Getting Started & Dev Setup
**Goal:** Get a beginner from zero to a working first LLM call. **Prereq:** basic Python.
1. How this course works & how to learn here.
2. Dev environment — Python, virtualenv, installing provider SDKs.
3. API keys & secrets — obtaining keys, `.env`, never commit secrets.
4. Your first API call — "hello LLM" across a provider.
5. Tokens, pricing & the tokenizer playground — cost literacy from day one.
- **Project:** Working local setup that makes a first successful, cost-logged API call.

## Module 1 — LLM Foundations
**Goal:** Understand what LLMs are and how to drive them. **Prereq:** M0.
1. What is an LLM / foundation model? — capabilities and limits.
2. How transformers work — a usable mental model (no heavy math).
3. Tokenization deep-dive — why tokens drive cost, limits, behavior.
4. Context windows — what "fits" vs what the model actually uses.
5. Decoding & sampling — temperature, top-p, determinism.
6. **Reasoning models & test-time compute** — extended thinking, thinking budgets, reasoning-vs-effort. ⚠️
7. Model families & selection — Claude/GPT/Gemini, open vs closed (methodology from M8).
8. Streaming responses & handling output.
- **Project:** A streaming CLI chatbot.

## Module 2 — Prompt & Context Engineering
**Goal:** Reliably steer models and manage the whole context window. **Prereq:** M1.
1. Anatomy of a prompt — system/user/assistant, delimiters.
2. Zero-shot & few-shot prompting.
3. Chain-of-thought prompting — and how it differs from reasoning models.
4. Role/persona & output formatting.
5. Prompt templates, variables & versioning.
6. Prompt caching — cost/latency. ⚠️ provider-specific.
7. **Context engineering** — deciding what to include/retrieve/compact in the window.
8. **Multi-turn conversations & session state** — history truncation, summarization, token budgeting.
- **Project:** A templated multi-turn assistant + an A/B eval of prompt variants.

## Module 3 — Structured Outputs & Tool Use
**Goal:** Make LLMs emit reliable data and call your functions. **Prereq:** M2.
1. Why structured (JSON) output matters.
2. JSON mode & strict schema-constrained output.
3. **Structured-generation libraries** — Instructor / Outlines / constrained decoding.
4. Function calling / tool use fundamentals — tools as JSON-schema definitions.
5. **Validate, reask & repair loops** — Pydantic, partial-parse recovery, streaming JSON validation.
6. The tool-use loop & multi-tool selection.
7. Provider differences — Anthropic `tool_use`, OpenAI tools + `strict`, Gemini function calling.
- **Project:** A validated data-extractor + a tool-calling assistant with a repair loop.

## Module 4 — Embeddings & Vector Search
**Goal:** Semantic retrieval foundations + running a vector store for real. **Prereq:** M1.
1. What are embeddings? — vectors, semantic similarity.
2. Generating embeddings — models, dimensions, cost.
3. Similarity & nearest-neighbor search (cosine).
4. Vector databases — pgvector, Chroma, Pinecone; tradeoffs.
5. **Vector DB operations** — upserts, deletes, re-indexing, freshness, metadata design at scale.
6. (Advanced) **Fine-tuning embedders / rerankers** for a domain.
- **Project:** Semantic search over documents with **pgvector**.

## Module 5 — Retrieval-Augmented Generation (RAG)
**Goal:** Ground LLMs in your own data, reliably. **Prereq:** M2–M4.
1. RAG architecture — retrieve → augment → generate.
2. **Ingestion pipelines for messy data** — PDFs, tables, HTML, OCR, encodings, dedup, layout-aware parsing.
3. Chunking strategies — sizes & overlap. ⚠️ heuristics, not rules.
4. Retrieval — vector, keyword, **hybrid**.
5. Reranking for precision.
6. Citations & grounding.
7. **Long-context vs RAG tradeoffs** — when to skip RAG; cost of stuffing; caching long docs.
8. RAG failure modes + **evaluation** — faithfulness, answer relevance, context precision (**Ragas**).
9. Advanced RAG — query rewriting, multi-query, **GraphRAG**, agentic RAG.
- **Project:** A cited Q&A bot over a knowledge base with a RAG eval set.

## Module 6 — Agentic AI
**Goal:** Build autonomous, tool-using agents safely. **Prereq:** M3 & M5.
1. Workflows vs agents + **effective-agent design principles** (own your prompts/context, small focused agents).
2. The agent loop — Thought → Action → Observation (ReAct).
3. Designing tools for agents — safety, idempotency.
4. Planning & task decomposition.
5. Memory — short-term (context) vs long-term.
6. **Human-in-the-loop** — approval gates, action allowlists, dry-run, autonomous-action rate limiting.
7. Agent frameworks — LangGraph, smolagents, LlamaIndex.
8. **Model Context Protocol (MCP)** — connecting tools/data. ⚠️ new & evolving.
9. Multi-agent orchestration — handoffs, supervisor patterns.
10. Agent failure modes & guardrails (deep evaluation in M8).
- **Project:** A multi-step agent with tools + MCP + approval gates.

## Module 7 — Multimodal AI
**Goal:** Work beyond text. **Prereq:** M3 (& M5 for multimodal RAG).
1. Vision — image understanding, description, extraction.
2. **Document AI** — OCR, layout parsing, tables.
3. **Multimodal RAG** — image/table embeddings, multi-vector retrieval.
4. Speech — ASR (transcription, diarization, streaming).
5. Text-to-speech basics.
6. Image generation basics — concepts and when to use.
- **Project:** A multimodal document-extractor or image+text assistant.

## Module 8 — Evaluation & Observability
**Goal:** Measure quality, prevent regressions. **Prereq:** M2 (used throughout; taught before fine-tuning).
1. Why LLM evaluation is hard.
2. Eval types — reference-based, functional correctness, human.
3. **LLM-as-a-judge** — benefits, bias, limitations.
4. **Agent evaluation** — trajectory, tool-call accuracy, task completion (τ-bench / SWE-bench style).
5. Building eval datasets & pipelines.
6. **CI testing for non-deterministic systems** — golden/snapshot w/ tolerance, cost-bounded CI, canary gating.
7. **Cost/quality benchmarking & model routing** — public benchmarks vs private evals; a routing methodology.
8. Observability — tracing, **cost/latency dashboards, drift detection, feedback loops**, prompt/version mgmt.
- **Project:** An eval harness + LLM-judge scoring wired into CI for an earlier project.

## Module 9 — Fine-Tuning & Customization
**Goal:** Know when and how to adapt a model. **Prereq:** M8 (you must be able to evaluate first).
1. Prompt vs RAG vs fine-tune — a decision framework (fine-tune last).
2. Data preparation + **synthetic data generation**.
3. **Data licensing, copyright & provenance.**
4. LoRA / QLoRA — parameter-efficient fine-tuning.
5. Preference tuning — RLHF & DPO at a high level. ⚠️ fast-moving.
6. **Distillation, quantization & compression** — GGUF / AWQ / GPTQ as customization/deploy paths.
7. Evaluating a fine-tune; risks (overfitting, drift); hosted vs open-model FT.
- **Project:** Prepare a dataset (incl. synthetic) → small LoRA → eval vs base.

## Module 10 — Safety, Security & Responsible AI
**Goal:** Ship safely. **Prereq:** M5 & M6.
1. Hallucinations & mitigation.
2. **Prompt injection — direct & indirect/data-borne** (the real RAG/agent threat).
3. Guardrails & guardrail frameworks — input/output filtering, schema enforcement.
4. **Tool-permission scoping** — least privilege, output sanitization, MCP-server trust.
5. **Red-teaming** — systematic adversarial testing as a practice.
6. PII & **privacy/compliance** — data flow to providers, zero-retention/BAA, region/residency, log redaction.
7. Content moderation.
8. Alignment basics & responsible-AI principles.
- **Project:** Add guardrails + injection tests + a red-team pass to the agent/RAG app.

## Module 11 — Reliability & Performance
**Goal:** Make LLM apps fast, cheap, and dependable. **Prereq:** M1 (applied across prior projects).
1. Failure reality — 429/500/timeouts; **retries with exponential backoff + jitter**.
2. **Idempotency, timeouts & circuit breakers.**
3. **Fallback chains & graceful degradation** — provider routing (e.g. Groq → NVIDIA → Gemini → HF).
4. **Caching depth** — prompt, semantic & response caches + invalidation.
5. **Async, concurrency & batching** — batch inference APIs, latency budgets/SLOs.
6. **Runtime cost tracking, budgets & kill-switches.**
7. Streaming UX patterns.
- **Project:** Harden a prior app — backoff, provider fallback, semantic cache, cost guard.

## Module 12 — Deployment & LLMOps (Capstone)
**Goal:** Deploy and operate in production. **Prereq:** all prior.
1. Deployment patterns — serverless, API gateway.
2. **Self-hosting open models** — Ollama, vLLM (privacy/cost tradeoffs).
3. **Versioning & rollout** — pinned model IDs, prompt/dataset versions, canary, A/B, rollback.
4. Monitoring, logging & alerting in production.
5. Feedback loops → continuous evaluation.
6. Inference optimization awareness — KV cache, quantization recap.
7. **Capstone** — ship a production RAG + agent app with evals, guardrails, reliability, monitoring, fallback.

---

## Sequencing & counts
- **~96 lessons / 13 modules (0–12).** Linear path 0 → 12 is the true beginner→advanced route.
- **Fast track** (already code, new to AI): 0 → 1 → 2 → 3 → 4 → 5 → 6 → 8 → 11 → 12.
- **Evaluation (M8) is taught before Fine-Tuning (M9)** by design — you must measure before you customize.

## Provider / tool mapping (quick reference)
- **Tool use:** Anthropic `tool_use` · OpenAI `tools` (+ `strict`) · Gemini function calling.
- **Structured gen:** Instructor · Outlines · provider JSON/strict modes.
- **Embeddings/vector DB:** provider or OSS embeddings; pgvector · Chroma · Pinecone.
- **Agents:** LangGraph · smolagents · LlamaIndex · **MCP** for tool/data connectivity.
- **Eval/observability:** Ragas · LangSmith · Langfuse · OpenTelemetry.
- **Serving open models:** Ollama · vLLM.

## ⚠️ Fast-moving / contested (revisit before publishing)
- **Model names/versions** change constantly — keep lessons provider-neutral; name models only in examples.
- **MCP** and the **agent-framework** landscape evolve quickly.
- **Chunk-size / retrieval** defaults are heuristics, not fixed rules.
- **Reasoning models** and **preference-tuning** methods (DPO/GRPO/RLHF variants) shift frequently.

---

## Completeness audit — what the review added
A two-lens adversarial audit (production-engineer + curriculum-designer) surfaced 30 gaps vs the
initial 11-module draft. All Critical/Important items were folded in; key changes:
- **NEW Module 0 (Getting Started)** — setup/keys/first call; beginners couldn't start otherwise.
- **NEW Module 11 (Reliability & Performance)** — split out of the overloaded "Production" module:
  retries/backoff/idempotency/timeouts, fallback chains, caching depth, async/batching, runtime cost guards.
- **Reordered:** Evaluation (M8) now precedes Fine-Tuning (M9) — fixes a forward prerequisite.
- **Added topics:** reasoning models & test-time compute; context engineering; multi-turn/session memory;
  structured-gen libraries (Instructor/Outlines); vector-DB ops; ingestion of messy data; long-context-vs-RAG;
  GraphRAG; human-in-the-loop approval gates; agent evaluation (τ-bench); cost/quality benchmarking & routing;
  synthetic data; distillation/quantization; indirect prompt injection; tool-permission scoping; red-teaming;
  privacy/compliance mechanics; self-hosting (Ollama/vLLM); prompt/model/dataset versioning & rollout.
- **Expanded thin modules:** Multimodal (OCR/doc-AI/speech/multimodal-RAG) and Safety (red-team/injection/privacy).
