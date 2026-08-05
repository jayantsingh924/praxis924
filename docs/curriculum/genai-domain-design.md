# GenAI Domain Design Document (GDDD) — v1.3.0

**Status: DESIGN-COMPLETE (owner, 2026-08-05) — bug-fix-only.** Owner votes in §14. From
here this document accepts **only defect fixes driven by implementation evidence** — no new
architectural ideas (the standing house rule: architecture changes need a real limitation,
not a better idea; the flow is *implementation → evidence → architecture*, never
*idea → architecture → more ideas*). The next milestone for this domain is not a discussion:
it is **F1 shipped**.

**Q5 amendment (owner, 2026-08-05 — same day, second ruling): content creation is decoupled
from production integration.** F1 blueprint authoring and **authoring-machine (local)**
generation/review may proceed immediately, in parallel with the Backup and Skill Tagging
arcs. What stays gated behind those arcs is **production integration only**: merging the
canonical-IA amendment, the CCSS pull, and publish. Nothing generated in parallel touches the
production database or the live canonical doc until those gates clear.

**Read-only triage (owner, 2026-08-05):** any new idea aimed at this document gets one
question first — *"Is this a production defect or implementation evidence?"* If no, it goes
to the vision backlog ([`../vision/praxis-knowledge-platform.md`](../vision/praxis-knowledge-platform.md)),
never into this document.

This document is the **domain-specific instantiation** of
[`authoring-methodology.md`](authoring-methodology.md) (v1.0) for the Generative AI curriculum.
It replaces nothing: the methodology stays the universal standard, the
[canonical IA](../architecture/canonical-product-decisions.md) stays frozen, and the
[authoring lifecycle](authoring-lifecycle.md) stays the SOP. This document holds **only** the
decisions the methodology intentionally leaves to a domain: philosophy, invariants, personas,
competency map, the IA proposal for this domain, path inventory, capstone spine, canonical
entities, dependency graph, duplication strategy, and the domain's canonical vocabulary.

**Approval semantics:** §5 (IA proposal) is a *proposal to amend*
`canonical-product-decisions.md` — it takes effect only when the owner approves and that
document is amended (governance §5). Path blueprints are authored **after** this document is
approved, one at a time, per the methodology's blueprint template.

Decisions here are numbered **G1…Gn** (not D-numbers, to avoid collision with the canonical
IA's D9 branch-xor-leaf invariant).

*v0.2 (2026-08-05): added domain philosophy (§3), domain invariants & production principles
(§4, G9), observable competency map + matrix (§6), product/infrastructure CCO split (§9),
"Knowledge Worker" concept family (G10), expanded future placeholders (§13), Canonical
Vocabulary (Appendix A, G11) and concept prerequisite graph seed (Appendix B, G12).*

*v0.3 (2026-08-05): "primary learning surface" principle scoped and adopted (§3, G13);
path-vs-lesson granularity rule + depth-on-demand rule (§7); knowledge-platform pillars
explicitly parked as a separate post-beta product proposal (§13); owner question Q7.*

*v0.4 (2026-08-05): owner votes recorded (§14); G13 strengthened to the measurable form
("every claimed learning objective fully teachable within Praxis"); Lucy escalation principle
and positioning litmus test added (§3); knowledge-platform vision spun out to
[`../vision/praxis-knowledge-platform.md`](../vision/praxis-knowledge-platform.md) per Q7.*

*v1.0 (2026-08-05): owner declared the document DESIGN-COMPLETE, bug-fix-only. Recorded the
trust goal (§3), the arc execution order with F1 observation window (§12), and the
evidence-first amendment rule (status block). No design content changed.*

*v1.0.1 (2026-08-05): owner execution rulings recorded — read-only triage question (status
block), G13 canonical phrasing refined (§3), F1 flagship quality bar + formal retrospective
artifact & triage discipline (§12). No architecture changed.*

*v1.0.2 (2026-08-05): Owner Closing Note appended (verbatim). Document closed.*

*v1.1.0 (2026-08-05): Q5 amended by the owner — content creation (blueprint + local
generation) decoupled from production integration (canonical merge + CCSS + publish, still
gated behind Backup + Skill Tagging). F1 blueprint drafted:
[`blueprints/f1-llm-and-prompt-foundations.md`](blueprints/f1-llm-and-prompt-foundations.md).*

*v1.2.0 (2026-08-05): Domain Invariant **G14 — zero-vocabulary audience, curiosity first** —
added via the read-only triage (implementation evidence: the owner's F1-L1 review; owner
endorsed making it permanent). No other content changed.*

*v1.3.0 (2026-08-05): Domain Invariant **G15 — visualize before you verbalize** — added via
the read-only triage (implementation evidence: owner's second L1 read, "text-heavy").
Scoped to the current renderer (text-art + mermaid); interactive widgets/GIFs explicitly
parked as a post-beta product feature. G-count now G1–G15.*

---

## 1. Scope and non-goals

**In scope:** a practical Generative AI engineering curriculum under Python ▸ AI/ML — LLM
usage, prompting, structured output/tool calling, provider abstraction, embeddings, RAG,
agents, multi-agent systems, evaluation/safety, and (phase 2) production concerns.

**Non-goals for v1:** ML research / heavy math, model training from scratch, fine-tuning
mechanics (overview lesson only), Voice AI, "AI SaaS" business topics, non-Python ecosystems.
These live in §13 (future expansion), not in the v1 inventory.

## 2. Learner persona and target roles

**Persona:** a learner who has completed (or can demonstrate) Python Fundamentals — writes
functions/classes, uses pip/venv, reads tracebacks. No ML background assumed. Wants to *build*
with LLMs, not research them.

**Target roles:** GenAI Engineer · LLM/AI Engineer · Agentic AI Engineer · AI Automation
Engineer · AI Product Builder.

**Explicit anti-persona:** aspiring ML researchers. The curriculum optimizes for shipping
production AI applications, per the same "practical engineering over academic proofs" stance
the owner set for the domain.

## 3. Domain philosophy

The methodology's Framework Philosophy section exists per-framework; a multi-framework,
concept-heavy domain also needs one philosophy that every path inherits. This is the
curriculum's stance, stated once:

- **AI assists humans; it does not replace them.** Every capstone stage keeps a human in the
  loop by default; autonomy is something the learner *grants deliberately*, never a default.
- **Reliable > clever. Grounded > creative. Observable > magical.** A boring pipeline that
  cites its sources beats an impressive demo that cannot be debugged.
- **LLMs are probabilistic components inside deterministic systems.** The engineering craft
  taught here is *reducing and containing uncertainty*: deterministic where possible,
  probabilistic only where it earns its place, measured always.
- **Appear intelligent vs remain trustworthy — choose trustworthy.** (The house rule; the
  curriculum teaches the same choice Praxis itself makes.)
- **Praxis is the primary learning surface (G13).** The canonical form (owner, 2026-08-05,
  refined same day): **"Praxis should be the first place a learner goes, and the last place
  they need, for every learning objective Praxis claims to teach."** The measurable test:
  **every learning objective claimed by Praxis must be fully teachable within Praxis.** Every
  lesson is self-contained — theory, intuition, code, pitfalls in one place — and official
  docs are cited for reference and latest APIs, never assigned as the teaching. Two deliberate
  boundaries: the promise covers what the curriculum *claims* to teach, not all knowledge; and
  its purpose is **complete teaching, not captured attention** — the platform's
  transformation philosophy stands (a learner who eventually needs Praxis less is a success,
  not a churn metric).
- **The lesson is finite; Lucy is the escalation path.** The formal chain is
  *lesson → practice → Lucy → mastery*: a lesson teaches its claimed objective completely,
  and everything beyond it — deeper "why", adjacent concepts, debugging a learner's own
  variant — is Lucy's job, grounded in the curriculum. This is why no encyclopedia/reference
  wing is needed for the teaching promise to hold.
- **Positioning litmus test** (owner, 2026-08-05): *"Praxis is an engineering apprenticeship
  platform where structured curriculum, deliberate practice, and an AI mentor work together
  to produce real-world competence — not just course completion."* The moat is the
  **combination** (curriculum + Lucy + practice + projects + evaluation), never any one part.
  Every future proposal in this domain is tested against this line; formal adoption as
  platform-wide positioning belongs in `docs/product/`, and this document only applies it.
  The domain's goal metric is **trust, not size** (owner, 2026-08-05): *"the most trusted
  place to learn AI engineering"* — largest/most-pages is a race anyone can win; the moat is
  the learner's belief that *"if Praxis covered it, I don't need to read it anywhere else"* —
  which is exactly G13's promise, kept path after path.

## 4. Domain invariants and production principles

**G9 — a Domain Invariants tier.** The methodology defines Universal Invariants (every
curriculum) and Framework Invariants (one framework). GenAI is the first *multi-framework
domain*, and it has truths that are broader than any framework but not universal to, say, a
FastAPI course. Proposal: this domain defines **Domain Invariants**, inherited by every GenAI
path the same way Universal Invariants are — referenced, never restated. (If a second domain
later needs the same tier, promote the tier itself into the methodology — evidence-forced,
per its own growth rule.)

**Domain Invariants (permanent):**

1. **Every LLM output is untrusted input** — validated, parsed defensively, never executed or
   interpolated raw.
2. **Every prompt is user input** — injection is assumed, not hypothetical; fencing and
   privilege separation are taught from the first tool-calling lesson.
3. **Every provider can be unavailable** — quota, outage, and deprecation are normal
   operating conditions; code that cannot fail over or degrade is incomplete.
4. **Every external tool can fail** — tool results are checked, timeouts exist, and a failed
   tool never crashes the assistant.
5. **Every AI feature is observable and measurable** — if its quality cannot be evaluated,
   it does not ship; logging/tracing of LLM calls is part of the artifact, not an add-on.
6. **G14 — Zero-vocabulary audience, curiosity first** *(added 2026-08-05 evening via the
   read-only triage: implementation evidence from the owner's F1-L1 review, owner-endorsed as
   permanent — "isko kabhi mat hataana").* Every lesson in this domain is written for someone
   who has only ever **used** AI products (they can code; they know zero AI vocabulary).
   Curiosity precedes terminology: open with a concrete mystery from the learner's own
   experience, build the plain-words mental model first, and introduce a technical term only
   *after* its intuition exists — as a name for something already understood. Analogies
   before definitions; SDK/API mechanics only in a lesson's final ~20%; TL;DRs promise
   outcomes, never list jargon. This invariant is the beginner-experience twin of G13: G13
   promises the learner never *needs to leave*; G14 promises they never *bounce off*.
7. **G15 — Visualize before you verbalize** *(added 2026-08-05 evening via the read-only
   triage: implementation evidence from the owner's second L1 read — "content strong, but
   text-heavy").* **If a concept can be visualized, it must never be taught with text
   alone.** The order for every abstract concept is *picture → analogy → definition*, never
   definition-first. Within the current renderer this means fenced text-art blocks and
   mermaid diagrams (token splits, memory bars, probability trees, request journeys) — a
   beginner should be able to scroll a lesson and follow the story from the visuals alone.
   Minimum per lesson: a hook visual plus flow/diagrams at the load-bearing concepts; more
   only where a visual makes an idea *click* — never decoration. **Interactive widgets,
   sliders, GIFs and animations are a separate PRODUCT feature** (new component/content
   types): they enter through the co-founder review post-beta, exactly like the
   knowledge-platform pillars (G13's parking pattern) — this invariant never authorizes
   frontend work.

**Production principles (threaded through every path, referenced in blueprints):**
cost awareness · latency budgets · reliability/graceful degradation · observability ·
safety · security · evaluation · provider independence. These replace the per-blueprint
temptation to restate them; a blueprint cites the principle it stresses.

## 5. IA proposal (owner decision — amends the canonical doc on approval)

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
  learn) under Agent Frameworks & Protocols. A2A is future-listed only (§13).

**Storage mapping (current schema workaround, per canonical doc §3):** each *conceptual
framework* above is stored as a leaf `Domain` row; each *learning path* as a `Framework` row.
Reason and describe in canonical terms; store in the workaround shape until the schema change
lands.

## 6. Competency map (observable) and matrix

Each competency is stated as an **observable outcome** — something a reviewer can watch the
learner do. Numeric thresholds (latency/cost budgets) are deliberately absent here: they are
blueprint-level North-Star material, set per path where they can be honest, not invented at
domain level.

1. **Provider fluency** — given any major provider's SDK, drive chat/streaming/structured
   calls, and abstract across providers with failover when one is down.
2. **Deliberate prompting** — given a task and a failing naive prompt, diagnose *why* it
   fails and fix it with role/few-shot/format/sampling changes, explaining each choice.
3. **Tool calling** — given a typed capability, expose it to a model portably (native and
   marker-based), validate the model's call, and handle tool failure without crashing.
4. **Retrieval & RAG** — given an arbitrary document corpus, design, implement, and debug a
   RAG pipeline with source attribution, and explain its chunking/retrieval trade-offs.
5. **Evaluation & safety** — given an AI feature, build deterministic checks plus an
   LLM-as-judge (knowing its failure modes), and defend the feature against prompt injection.
6. **Agentic systems** — given a goal, decide *whether* it needs an agent at all; build
   single agents (graph framework) and a multi-agent crew, with bounded autonomy and
   human-in-the-loop.
7. **Production judgment** — given quota limits, latency budgets, and provider outages,
   design for cost, degradation, and observability as first-class inputs (see §4).

**Competency matrix** (levels are tied to completed curriculum stages; the curriculum's
ceiling is *Advanced* — "Expert" comes from production experience, and claiming to mint
experts would be dishonest):

| Competency | After F1–F3 | After F4–F6 | After 1 agent framework | After multi-agent |
|---|---|---|---|---|
| Provider fluency | Practitioner | Practitioner | Advanced | Advanced |
| Deliberate prompting | Practitioner | Advanced | Advanced | Advanced |
| Tool calling | Foundation | Practitioner | Advanced | Advanced |
| Retrieval & RAG | — | Practitioner | Advanced | Advanced |
| Evaluation & safety | Foundation | Practitioner | Practitioner | Advanced |
| Agentic systems | — | — | Practitioner | Advanced |
| Production judgment | Foundation | Practitioner | Practitioner | Advanced |

This matrix is the future seed for certification and adaptive learning; today it is
documentation only — no engine consumes it (see G12's discipline).

## 7. Path inventory (v1)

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
first arc. This is the **whole of release slice 1's universe**; see §12.

### Agent Frameworks & Protocols (branch — one framework at a time)

| Framework | Paths (v1) | ~Lessons | Prereq |
|-----------|-----------|----------|--------|
| LangGraph | Graphs & State · Agentic Patterns (tools, reflection, human-in-loop) | 12 | F1–F3, F5 |
| LangChain | Chains & Runnables · Retrieval & Memory | 12 | F1–F3, F5 |
| CrewAI | Multi-Agent Teams | 6 | one graph/chain framework |
| PydanticAI | Typed Agents | 6 | F1–F3 |
| OpenAI Agents SDK | Agents with the OpenAI SDK | 6 | F1–F3 |
| MCP (Python SDK) | Building MCP Servers & Clients | 6 | F2 |

Framework sequencing after Fundamentals is an owner call (§14 Q3); the recommendation is
LangGraph first (house expertise — Lucy runs on it — and current industry demand).

**Depth and granularity rule.** The v1 inventory is a floor, not a ceiling: full coverage of
a framework (streaming, interrupts, persistence, production patterns, architecture) arrives
later as *additional paths under the same framework*, added on demand with no redesign of
this document. Granularity follows the FastAPI calibration — a path is a ~6-lesson course;
single concepts (state, nodes, edges, conditional routing) are *lessons inside* a path, never
paths of their own. Over-fragmenting concepts into paths is the same mistake class as
topics-as-frameworks (G3).

## 8. Capstone evolution spine

**G7 — Concept-level spine, artifact-level segments.** It is NOT one linear artifact chained
across all paths — a cross-framework hard chain would break framework isolation, block
mid-chain insertion of future frameworks (DSPy, Haystack), and force every learner through
every framework in order. Instead:

- **Fundamentals segment (F1→F6):** one artifact, `ResearchAssistant`, evolves linearly —
  prompt-driven CLI assistant → structured tools → provider-abstracted → semantic search over
  a notes corpus → RAG-grounded with citations → evaluated and guarded. `prev_ref` bridges
  each path to the last, exactly like FastAPI's `Task`.
- **Framework segments:** each framework's first path starts from the published
  **Fundamentals baseline** (a defined, versioned starter state of the assistant) and rebuilds
  or extends it *idiomatically* — the LangGraph agent, the CrewAI research team. Within a
  framework, paths chain; across frameworks, they never do.

**G10 — the "Knowledge Worker" concept family; the artifact stays concrete.** The domain's
reusable abstraction is the **Knowledge Worker** — an evolving AI product that reads, reasons,
retrieves, and acts on knowledge. v1's concrete instance is the **Research Assistant**, and
the *code-level artifact name stays `ResearchAssistant`*: capstone entities are exact names
the learner sees in code (the `Task`/`TodoItem` precedent), and no learner can build an
abstraction. Future areas instantiate other family members (Document Assistant, Coding
Assistant, Workflow Agent, Autonomous Team — §13) as *their own* segment artifacts, sharing
the family pattern, never one chained codebase.

The learner's felt experience — "I am evolving one product" — is preserved by the shared
concept and baseline, without hard-coupling the domain.

## 9. Canonical entities (CCO seed list)

The retrospective's controlled evidence (pinned `priority` = zero drift; unpinned `tasks` =
drift in 4/6 lessons) says: pin names early. Seeds are split in two categories — the
separation matters because product CCOs evolve with the capstone story while infrastructure
CCOs must stay stable *across* framework segments (they are the vocabulary every framework
path re-uses):

**Product CCOs** (the capstone's domain objects):
`ResearchAssistant` · `AssistantConfig` · `Conversation` · `Message` · `Document` · `Chunk` ·
`Citation` — and, where persistence appears, table names `documents`, `chunks`.

**Infrastructure CCOs** (the machinery names, framework-portable):
`LLMProvider` · `EmbeddingModel` · `VectorStore` · `Tool` · `ToolResult` · `Retriever` ·
`Memory` · `Evaluator` · `EvalCase` · `retrieve` · `answer_with_sources`

Provider/model identifiers used in lesson code are pinned per blueprint (model names drift
fast; each blueprint pins the exact ids its lessons show). Confirmed/extended per blueprint.

## 10. Dependency graph and suggested order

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

Path-level dependencies only; the concept-level prerequisite graph lives in **Appendix B**.

**External dependencies (content that lives elsewhere and is referenced, never re-taught):**
Python Fundamentals (prerequisite), FastAPI under Python ▸ Web Development (referenced by any
future "serve your assistant as an API" content), PostgreSQL/pgvector material where it
already exists.

## 11. Duplication strategy

- **G8 — A concept is taught once, in Fundamentals.** Framework paths teach *the framework's
  idiom* of a concept ("retrieval in LangChain"), never the concept itself. This is the
  methodology's Framework Philosophy discipline applied to a concept-heavy domain.
- Providers consolidated per G4.
- Where two frameworks cover the same capability (LangChain memory vs LangGraph state), each
  blueprint's Explicit Exclusions section names what the *other* framework owns.
- Terminology never drifts between paths: every blueprint uses Appendix A's canonical
  vocabulary (G11).

## 12. Release sequencing (publish cadence)

Freeze ≠ publish. **Slice 1 = GenAI Fundamentals F1 only** — blueprint → generate → validate →
freeze → internal QA, before F2 begins. The full Fundamentals area is the first *release*;
Agent Frameworks follow one framework at a time. Every stage runs the unmodified
authoring lifecycle (blueprint freeze → DBOS generation → review → audit → pool export → CCSS).

**Validation note:** the engine's universal gates (syntax, fences, exercise validity/dedup,
CCO presence) apply as-is; the SQLAlchemy-specific gates will simply find nothing. Candidate
new validators (deliberately unbuilt until the recurrence rule triggers): pinned-model-id
drift, API-key-in-code, deprecated-SDK-import drift, domain-invariant violations (e.g. lesson
code interpolating raw LLM output).

**Arc execution order (owner, 2026-08-05):**
backup window → Skill Tagging Expansion → canonical-IA amendment → GDDD freeze stamp →
F1 PathBlueprint → F1 generation → validation → review → publish →
**F1 retrospective + 2–4 week observation window**.

F2's blueprint is *finalized only on F1's observed evidence*: where learners stall, what they
ask Lucy most, which lessons confuse, which exercises show high failure rates. Evidence — not
speculation — improves the next path (the FastAPI retrospective discipline, now scheduled
rather than optional).

**F1 is the flagship (owner, 2026-08-05) — quality-bar inputs for the F1 blueprint's North
Star and invariants at kickoff:** every lesson memorable; every explanation opens with visual
intuition; every code sample production-grade; every assignment meaningful; and each lesson
designed with **Lucy's expected follow-up questions anticipated in advance** (the lesson and
the mentor are designed together, not separately). If F1 is exceptional, the rest of the
domain scales on its pattern.

**The retrospective is a formal artifact** (`f1-retrospective.md` in this folder when it
exists), minimum template: learners stalled most on · most common Lucy questions ·
lowest-scoring exercises · highest-confusion concepts · content changes approved ·
methodology changes approved · architecture changes approved (if any). Triage discipline:
**content issue → improve F1 · blueprint-pattern issue → consider a methodology update ·
GDDD-assumption issue → only then touch architecture.** This separation is what keeps the
freeze honest.

> ⚠️ **Observation-window operational trap:** CD redeploys production on ANY push to `main`,
> including docs-only commits (this reset an observation baseline on 2026-07-18). During F1's
> window, hold **all** commits to `main` and batch them after; tags are safe to push.

## 13. Future expansion (listed, not designed)

Retrieval & Vector Stores area (G5) · Production GenAI area (LLMOps, vLLM/Ollama serving,
deployment, observability, cost) · fine-tuning/LoRA path · DSPy · Haystack · A2A · Voice AI ·
reasoning/thinking models · long-context patterns · vision models · realtime models · browser
agents / computer use · further Knowledge Worker instances (Document Assistant, Coding
Assistant, Workflow Agent, Autonomous Team) · evaluation-at-scale. Each arrives as a new
path/framework under the §5 structure — no redesign of this document required, only additions.

**Explicitly out of curriculum scope (G13):** knowledge-platform surfaces — concept
encyclopedia, documentation-style framework reference, cookbook, troubleshooting guides,
version/migration notes, a "three pillars" (Learning/Reference/Practice) restructure. These
are *product* work: new content types, schemas, and surfaces, subject to the feature freeze
and the co-founder review process, sized far beyond curriculum authoring capacity
(hand-review scales with paths; the flagship arc was 48 lessons). If pursued, they get their
own post-beta product proposal; this document only records that the idea exists. Until then:
Lucy grounded in the curriculum is the reference surface, and content freshness is owned by
the release/CCSS pipeline plus the §12 validator candidates (deprecated-import / model-id
drift).

## 14. Decision log and open questions

**Decisions proposed (G1–G15):** see inline above. All are DRAFT until owner review.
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
6. **G9 Domain-Invariants tier** — accept for this domain now; promote into the methodology
   only if a second domain needs it?
7. **Knowledge-platform pillars (G13)** — parked as a separate post-beta product proposal.
   Confirm the parking, or ask for that proposal to be drafted now as an explicitly
   *unscheduled* vision document?

**Owner votes — recorded 2026-08-05 (formalized at arc kickoff):**

| Q | Vote | Execution note |
|---|------|----------------|
| Q1 | ✅ Approve AI/ML restructure | Canonical-doc amendment happens **at arc kickoff**, as one clean change together with the data-migration plan — per Q5's "no architecture change in between". |
| Q2 | ✅ Approve | Registry stays machine-enforceable; `lesson_count` only with its check. |
| Q3 | ✅ LangGraph first | Industry demand + Lucy synergy. |
| Q4 | ✅ Slice 1 = F1 only | Small slices win. |
| Q5 | ⚠️ Sequence | **AMENDED same day:** content creation (F1 blueprint + authoring-machine generation/review) proceeds **in parallel, immediately**; **production integration** (canonical-IA merge, CCSS pull, publish) waits for Skill Tagging Expansion + prod backup window. |
| Q6 | ✅ Accept Domain-Invariants tier | Promote into the methodology only when a second domain needs it. |
| Q7 | ✅ Option B | Vision document created: [`../vision/praxis-knowledge-platform.md`](../vision/praxis-knowledge-platform.md) — Vision Only · Not Scheduled · Not Approved for engineering. |

**Final verdict (owner, 2026-08-05):** GDDD is design-complete. Only implementation-driven
defect fixes are accepted from here; the next milestone is F1 shipped, and F1's evidence —
not further design discussion — is the basis for every future improvement.

---

## Appendix A — GenAI Canonical Vocabulary (G11)

**G11 — one canonical definition per term.** The industry uses assistant/agent/workflow/
copilot interchangeably; Praxis does not. Every blueprint, lesson, and exercise in this
domain uses these terms with exactly these meanings — the validation engine can later check
usage, but even unchecked, drift between paths is a defect.

| Term | Canonical definition |
|---|---|
| **Prompt** | The full input sent to a model for one call: instructions + context + user input. |
| **Completion** | One model output for one prompt. Untrusted input to the rest of the system (§4 inv. 1). |
| **Token** | The model's unit of text; the currency of context windows, cost, and rate limits. |
| **Context window** | The maximum tokens a model can attend to in one call; a budget to engineer, not a given. |
| **Structured output** | A completion constrained to a machine-parseable schema, validated before use. |
| **Tool** | A typed capability (function/API) exposed to a model, executed by *the application*, never by the model. |
| **Tool calling** | The model *requesting* a tool invocation; the application validates, executes, and returns the result. |
| **Assistant** | A conversational product surface a human drives turn-by-turn. May use tools; the human steers. |
| **Agent** | A system where the model *decides the next action* (which tool, whether to continue) in a loop toward a goal, within bounds the application sets. |
| **Workflow** | Orchestrated LLM calls where *code* decides the control flow, not the model. Not an agent. |
| **Multi-agent system** | Multiple agents with distinct roles coordinating on one goal under an orchestration layer. |
| **Embedding** | A vector representation of text enabling similarity comparison. |
| **Retrieval** | Selecting the most relevant stored content for a query (vector, keyword, or hybrid). |
| **Grounding** | Constraining generation to supplied source material rather than parametric memory. |
| **RAG** | Retrieval-Augmented Generation: retrieval + grounding + attribution as one pipeline. |
| **Memory** | State persisted across turns/sessions and *selectively* re-injected into context. |
| **Reflection** | A model step that critiques or revises prior output before it is accepted. |
| **Planning** | A model step that decomposes a goal into ordered actions before executing them. |
| **Evaluation** | Measuring output quality against defined criteria — deterministic checks first, LLM-as-judge as advisory. |
| **Guardrail** | A deterministic boundary on model input/output enforced outside the model. |
| **Hallucination** | A confident completion unsupported by sources or reality; a measured defect class, not a quirk. |

## Appendix B — Concept prerequisite graph (seed only; G12)

**G12 — this is a coarse SEED, not a maintained knowledge graph.** A fine-grained,
hand-authored concept graph would drift the moment lessons ship, and the standing owner
ruling is that the skill/concept graph is a **uniform post-beta extraction** over generated
content — no cheap manual capture. This appendix therefore stays at *path-mapped concept*
granularity: enough to sanity-check path ordering and seed the future extraction, consumed by
no engine today.

```
F1  Token → Tokenization → Context window
    Prompt → Completion → Sampling (temperature/top-p)
F2  Completion → Structured output
    Structured output → Tool calling            (a tool call IS structured output)
F3  Provider API → Abstraction → Failover → Caching/Cost
F4  Token → Embedding → Similarity → Vector search
    Context window → Chunking
F5  Vector search + Chunking → Retrieval → Ranking
    Retrieval + Prompt assembly → Grounding → Attribution/Citations
F6  Grounding → Hallucination measurement → Evaluation
    Prompt → Injection → Guardrails
AF  Tool calling + Planning → Agent loop → Reflection
    Retrieval + State → Memory
    Agent → Orchestration → Multi-agent
```

When the post-beta extraction lands, this appendix is superseded by it and reduced to a
pointer — it must not be grown into a parallel hand-maintained graph.

---

## Owner Closing Note (2026-08-05, verbatim)

> The purpose of GDDD is no longer to answer questions. Its purpose is to prevent new ones.
>
> From this point onward, the quality of Praxis will not be determined by the elegance of its
> architecture. It will be determined by the quality of its first shipped learning path.
>
> Every future architectural change must earn its place through evidence from real learners.
> Not opinions. Not intuition. Not exciting ideas. Only evidence.
>
> If F1 succeeds, it validates the design. If F1 fails, it teaches us how to improve the
> design. Either outcome moves Praxis forward.
>
> The design phase is complete. The apprenticeship begins now.
>
> **Design is finished. Now earn the architecture through execution.**

*One forward-looking line, also the owner's:* this document is not only the GenAI design —
it is Praxis's **first domain instantiation** of the authoring methodology. If F1 validates
the pattern, future domains (Cyber Security, DevOps, Cloud, Data Engineering, Rust, Go, …)
follow the same shape: `authoring-methodology.md` × one `<domain>-design.md`. The pattern
earns that status the same way everything else here does — through F1's evidence, not by
declaration.
