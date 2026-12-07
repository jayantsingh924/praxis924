# LVS — Learning Visual System (charter, owner ruling 2026-08-05)

> **Status update (2026-08-17): the minimum vocabulary below IS now built** — 7 kinds
> (`flow`/`reveal`/`memory`/`bars`/`compare`/`tokens`/`spectrum`) in
> `frontend/src/shared/ui/markdown/lesson-visuals.tsx`, with 6 already used in real hand-authored
> content (`content_pool/python/genai-fundamentals`). What's still open: the AI GENERATOR has
> never been taught these exist — `llm_service.py` only ever mentions `mermaid`. Whether to
> change that is now a recorded, deliberately UNRESOLVED decision — see
> [`backlog.md` item 8](../backlog.md) before touching generation prompts. Do not re-derive
> this investigation; read the backlog item first.
>
> **Original status: CHARTERED, not started.** Owner verdict on the visual-system proposal:
> direction 10/10, scalability 10/10, immediate implementation 7/10. **Do NOT build the
> full LVS now** — start with a *minimum visual vocabulary* (6–10 primitives) after the
> content pipeline is stable, then evolve it into the full system. This document records
> the ruling so no session re-derives or over-builds it.
>
> **Arc ownership:** curriculum/generation (the LJX-R4 split — the GENERATOR owns
> content metadata; surfaces consume). LVS is not LJX work and does not gate LJX
> Phases A–F.

## Why (owner)

The platform is being built for hundreds/thousands of lessons, not 10–20. If every
lesson invents its own diagrams, consistency can never be maintained. LVS improves the
whole generation pipeline, not just one lesson.

## The three-layer architecture (owner-defined)

This is "one authority, many consumers" applied to content:

```
Layer 1 — Learning Semantics (authoring)     ← the AUTHORITY
  The generator emits PEDAGOGICAL INTENT only, e.g.:
    type: flow
    nodes: [System Prompt, User Prompt, LLM, Response]
  This layer has ZERO knowledge of visuals. An author never writes HTML.

Layer 2 — Learning Visual System (renderer)  ← consumer
  Decides presentation: desktop → horizontal cards; mobile → vertical stack;
  dark mode → dark theme; accessibility → larger spacing.

Layer 3 — Theme                              ← consumer of the consumer
  The same lesson renders to Praxis theme / print PDF / mobile / presentation
  mode automatically.
```

## Learning primitives BEFORE visual components (owner's key addition)

Every visual serves a pedagogical purpose. Define the primitives first, so the
generator knows *which primitive fits which concept* — not merely which component:

| Primitive  | Purpose               |
| ---------- | --------------------- |
| Flow       | Process explain karna |
| Comparison | Difference dikhana    |
| Timeline   | Sequence              |
| Decision   | Branch                |
| Anatomy    | Parts explain karna   |
| Memory     | Context accumulation  |
| Chat       | Conversation          |
| Stack      | Layering              |
| Pipeline   | Data movement         |

Plus two AI-curriculum-specific primitives (owner additions):

- **Prompt Evolution** — Bad Prompt → Add Context → Add Constraints → Good Prompt.
  Recurs throughout the Generative AI course.
- **Context Builder** — proportional bars for System / User / History / Retrieved
  Docs / Total Context. Explains context windows, RAG, memory, and agents.

## Mermaid ruling

Mermaid is not the problem — using it where it doesn't fit is.

- ✅ Mermaid: architecture, state machines, API flows, dependency graphs.
- ❌ Mermaid: prompt conversations, memory growth, before-vs-after, token
  explanation. Each tool has its place.

## The future foundational artifact

When the minimum vocabulary has proven itself: **ADR/Spec "Learning Visual System"** —
the curriculum's design system. It must define: learning primitives · available visual
components · mobile behavior · accessibility rules · generator contract · renderer
contract · theme rules · **when NOT to use visuals**.

## Sequencing (owner)

1. Content pipeline stability first (Content Contract, Lesson Structure, Generation
   Pipeline — already frozen).
2. **Minimum visual vocabulary v1: 6–10 primitives**, proven inside the GenAI path
   (the lessons that surfaced the need).
3. Evolve gradually into the full LVS + its ADR. Never build the whole system ahead
   of its consumers.

## Standing rules inherited

- Semantic layer is the authority; renderers/themes are consumers; an author writing
  HTML is a rival deriver (defect class, not a shortcut).
- Truth over pretty (LJX-R2 spirit): a primitive renders only when the semantic
  intent genuinely exists — no decorative diagrams.
- Generator drafts, human owns correctness (standing curriculum law) applies to
  emitted primitives exactly as it does to prose.
