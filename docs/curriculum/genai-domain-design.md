# GenAI Domain Design Document (GDDD) — DRAFT v0.1

**Status: DRAFT — owner review pending. Nothing in this document is approved or frozen.**

This document is the **domain-specific instantiation** of
[`authoring-methodology.md`](authoring-methodology.md) (v1.0) for the Generative AI curriculum.
It replaces nothing: the methodology stays the universal standard, the
[canonical IA](../architecture/canonical-product-decisions.md) stays frozen, and the
[authoring lifecycle](authoring-lifecycle.md) stays the SOP. This document holds **only** the
decisions the methodology intentionally leaves to a domain: personas, competency map, the IA
proposal for this domain, path inventory, capstone spine, canonical entities, dependency graph,
and duplication strategy.

**Approval semantics:** §3 (IA proposal) is a *proposal to amend*
`canonical-product-decisions.md` — it takes effect only when the owner approves and that
document is amended (governance §5). Path blueprints are authored **after** this document is
approved, one at a time, per the methodology's blueprint template.

Decisions here are numbered **G1…Gn** (not D-numbers, to avoid collision with the canonical
IA's D9 branch-xor-leaf invariant).

---

## 1. Scope and non-goals

**In scope:** a practical Generative AI engineering curriculum under Python ▸ AI/ML — LLM
usage, prompting, structured output/tool calling, provider abstraction, embeddings, RAG,
agents, multi-agent systems, evaluation/safety, and (phase 2) production concerns.

**Non-goals for v1:** ML research / heavy math, model training from scratch, fine-tuning
mechanics (overview lesson only), Voice AI, "AI SaaS" business topics, non-Python ecosystems.
These live in §11 (future expansion), not in the v1 inventory.

## 2. Learner persona and target roles

**Persona:** a learner who has completed (or can demonstrate) Python Fundamentals — writes
functions/classes, uses pip/venv, reads tracebacks. No ML background assumed. Wants to *build*
with LLMs, not research them.

**Target roles:** GenAI Engineer · LLM/AI Engineer · Agentic AI Engineer · AI Automation
Engineer · AI Product Builder.

**Explicit anti-persona:** aspiring ML researchers. The curriculum optimizes for shipping
production AI applications, per the same "practical engineering over academic proofs" stance
the owner set for the domain.

## 3. IA proposal (owner decision — amends the canonical doc on approval)

Today `Python ▸ AI / ML` is a declared domain with no children. Proposal: it becomes a
**branch** (canonical D9: branch xor leaf) with these children:

```
Python
└── AI / ML                          (branch domain)
    ├── GenAI Fundamentals           (leaf AREA domain — paths attach directly,
    │                                 same pattern as JavaScript ▸ Fundamentals)
    ├── Agent Frameworks & Protocols (branch domain)
    │   ├── LangChain                (framework)
    │   ├── LangGraph                (framework)
    │   ├── CrewAI                   (framework)
    │   ├── PydanticAI               (framework)
    │   ├── OpenAI Agents SDK        (framework)
    │   └── MCP (Python SDK)         (framework)
    └── (phase 2, not created in v1)
        ├── Retrieval & Vector Stores   (see G5)
        └── Production GenAI            (LLMOps/serving/deployment area)
```

- **G1 — No universal "CDS" artifact.** `authoring-methodology.md` is the cross-technology
  standard; this GDDD is a one-domain instantiation of it. A parallel standard would create a
  second source of truth and drift.
- **G2 — AI/ML becomes a branch.** Concept areas and library groups cannot coexist with paths
  directly under AI/ML (D9), so the domain must restructure before any GenAI content lands.
- **G3 — Concept areas are leaf domains, not frameworks.** "Prompt Engineering", "RAG",
  "Evaluation", "Safety" are topics. They live as *paths inside GenAI Fundamentals* — the
  JavaScript ▸ Fundamentals precedent — never as Framework rows pretending to be libraries.
- **G4 — Provider SDKs are not separate frameworks.** OpenAI/Anthropic/Gemini/OpenRouter
  differences are one path's worth of content each at best, and three near-duplicate paths
  would violate the no-duplication principle. One **Provider Abstraction** path inside GenAI
  Fundamentals covers them, ending at LiteLLM-style abstraction and failover. (Praxis's own
  `LLMService` multi-provider failover is the production proof of this lesson.)
- **G5 — Vector databases are a category, not a framework.** Chroma/FAISS/pgvector/Qdrant are
  the libraries. v1 covers vector search *conceptually* inside Fundamentals (Paths 4–5) using
  one concrete store; a dedicated **Retrieval & Vector Stores** area is deferred to phase 2,
  and whether it becomes an area-leaf (paths directly) or a branch (per-library frameworks) is
  decided then, on evidence of demand. Recommendation: start area-leaf; per-library paths are
  thin and store APIs converge.
- **G6 — MCP is stored as a framework** (protocol + official Python SDK, real tooling to
  learn) under Agent Frameworks & Protocols. A2A is future-listed only (§11).

**Storage mapping (current schema workaround, per canonical doc §3):** each *conceptual
framework* above is stored as a leaf `Domain` row; each *learning path* as a `Framework` row.
Reason and describe in canonical terms; store in the workaround shape until the schema change
lands.

## 4. Competency map

By curriculum end (v1 inventory, both areas), the learner can:

1. Drive any major LLM provider through its SDK, and abstract across providers with failover.
2. Engineer prompts deliberately: roles, few-shot, structured output, sampling parameters.
3. Implement tool calling / function calling, including provider-portable marker patterns.
4. Build embeddings-based semantic search and a full RAG pipeline with citations.
5. Evaluate LLM outputs (deterministic checks + LLM-as-judge, knowing its failure modes),
   and defend against prompt injection.
6. Build single agents and multi-agent systems in at least one graph framework (LangGraph)
   and one crew framework (CrewAI), and expose capability via MCP.
7. Reason about cost, latency, quotas, and provider outages as first-class design inputs.

Competencies 1–5 are owned by GenAI Fundamentals; 6 by Agent Frameworks & Protocols; 7 is
threaded through every path (it is this domain's equivalent of FastAPI's "public contract
stability" — a candidate universal-invariant extension, decided at blueprint time).

## 5. Path inventory (v1)

Calibration inherited from FastAPI V1: **~6 lessons per path, 10 MCQs per lesson.** Lesson
titles are deliberately absent — they are authored per-path at blueprint time, per the
methodology's Lesson Sequence section.

### GenAI Fundamentals (area — paths attach directly)

| # | Path | ~Lessons | Prereq |
|---|------|----------|--------|
| F1 | LLM & Prompt Foundations | 6 | Python Fundamentals |
| F2 | Structured Output & Tool Calling | 6 | F1 |
| F3 | Provider Abstraction & Resilience | 6 | F2 |
| F4 | Embeddings & Semantic Search | 6 | F2 |
| F5 | RAG Foundations | 6 | F4 |
| F6 | Evaluation, Safety & Guardrails | 6 | F5 |

≈ 36 lessons / ≈ 360 exercises — deliberately the same order of magnitude as FastAPI V1's
first arc. This is the **whole of release slice 1's universe**; see §10.

### Agent Frameworks & Protocols (branch — one framework at a time)

| Framework | Paths (v1) | ~Lessons | Prereq |
|-----------|-----------|----------|--------|
| LangGraph | Graphs & State · Agentic Patterns (tools, reflection, human-in-loop) | 12 | F1–F3, F5 |
| LangChain | Chains & Runnables · Retrieval & Memory | 12 | F1–F3, F5 |
| CrewAI | Multi-Agent Teams | 6 | one graph/chain framework |
| PydanticAI | Typed Agents | 6 | F1–F3 |
| OpenAI Agents SDK | Agents with the OpenAI SDK | 6 | F1–F3 |
| MCP (Python SDK) | Building MCP Servers & Clients | 6 | F2 |

Framework sequencing after Fundamentals is an owner call (§12 Q3); the recommendation is
LangGraph first (house expertise — Lucy runs on it — and current industry demand).

## 6. Capstone evolution spine

**G7 — Concept-level spine, artifact-level segments.** The domain's shared product concept is
the **Research Assistant**. It is NOT one linear artifact chained across all paths — a
cross-framework hard chain would break framework isolation, block mid-chain insertion of
future frameworks (DSPy, Haystack), and force every learner through every framework in order.
Instead:

- **Fundamentals segment (F1→F6):** one artifact, `ResearchAssistant`, evolves linearly —
  prompt-driven CLI assistant → structured tools → provider-abstracted → semantic search over
  a notes corpus → RAG-grounded with citations → evaluated and guarded. `prev_ref` bridges
  each path to the last, exactly like FastAPI's `Task`.
- **Framework segments:** each framework's first path starts from the published
  **Fundamentals baseline** (a defined, versioned starter state of the assistant) and rebuilds
  or extends it *idiomatically* — the LangGraph agent, the CrewAI research team. Within a
  framework, paths chain; across frameworks, they never do.

The learner's felt experience — "I am evolving one product" — is preserved by the shared
concept and baseline, without hard-coupling the domain.

## 7. Canonical entities (CCO seed list)

The retrospective's controlled evidence (pinned `priority` = zero drift; unpinned `tasks` =
drift in 4/6 lessons) says: pin names early. Seed candidates, to be confirmed/extended per
blueprint:

`ResearchAssistant` · `AssistantConfig` · `Document` · `Chunk` · `retrieve` ·
`answer_with_sources` · `ToolResult` · `EvalCase` — and, where persistence appears, table
names `documents`, `chunks`. Provider/model identifiers used in lesson code are pinned per
blueprint (model names drift fast; each blueprint pins the exact ids its lessons show).

## 8. Dependency graph and suggested order

```
Python Fundamentals (external dependency — existing domain)
        │
        ▼
F1 → F2 → F3 ─────────────┐
       │                  │
       └→ F4 → F5 → F6    │
                 │        │
                 ▼        ▼
        Agent Frameworks (any order; LangGraph recommended first)
                 │
                 ▼
        MCP · CrewAI (after a first agent framework)
```

**External dependencies (content that lives elsewhere and is referenced, never re-taught):**
Python Fundamentals (prerequisite), FastAPI under Python ▸ Web Development (referenced by any
future "serve your assistant as an API" content), PostgreSQL/pgvector material where it
already exists.

## 9. Duplication strategy

- **G8 — A concept is taught once, in Fundamentals.** Framework paths teach *the framework's
  idiom* of a concept ("retrieval in LangChain"), never the concept itself. This is the
  methodology's Framework Philosophy discipline applied to a concept-heavy domain.
- Providers consolidated per G4.
- Where two frameworks cover the same capability (LangChain memory vs LangGraph state), each
  blueprint's Explicit Exclusions section names what the *other* framework owns.

## 10. Release sequencing (publish cadence)

Freeze ≠ publish. **Slice 1 = GenAI Fundamentals F1 only** — blueprint → generate → validate →
freeze → internal QA, before F2 begins. The full Fundamentals area is the first *release*;
Agent Frameworks follow one framework at a time. Every stage runs the unmodified
authoring lifecycle (blueprint freeze → DBOS generation → review → audit → pool export → CCSS).

**Validation note:** the engine's universal gates (syntax, fences, exercise validity/dedup,
CCO presence) apply as-is; the SQLAlchemy-specific gates will simply find nothing. Candidate
new validators (deliberately unbuilt until the recurrence rule triggers): pinned-model-id
drift, API-key-in-code, deprecated-SDK-import drift.

## 11. Future expansion (listed, not designed)

Retrieval & Vector Stores area (G5) · Production GenAI area (LLMOps, vLLM/Ollama serving,
deployment, observability, cost) · fine-tuning/LoRA path · DSPy · Haystack · A2A · Voice AI ·
evaluation-at-scale. Each arrives as a new path/framework under the §3 structure — no
redesign of this document required, only additions.

## 12. Decision log and open questions

**Decisions proposed (G1–G8):** see inline above. All are DRAFT until owner review.
Structural decisions (G2, G3, G5, G6) are recorded here only as *rationale*; on approval the
**canonical doc's frozen placements are amended** and this log links to that amendment —
this log never becomes a second source of truth for IA.

**Open questions for the owner:**

1. **Approve the AI/ML branch restructure** (G2–G6) and amend
   `canonical-product-decisions.md` §2 accordingly?
2. **PathBlueprint registry fields:** keep machine-enforceable only (`slug`, `ccos`,
   `expected_persistence_objects`, `prev_ref`, `capstone_name`); add `lesson_count` **only**
   together with its deterministic check. Human-facing fields (objectives, outcomes, career
   relevance) stay in the blueprint documents. Confirm?
3. **Framework order after Fundamentals** — recommendation LangGraph first. Confirm or
   reorder?
4. **Slice 1 scope** — Fundamentals F1 only, per publish cadence. Confirm?
5. **Priority vs existing arcs** — Skill Tagging Expansion and the prod backup window predate
   this arc. Where does GenAI blueprint work sit relative to them?
