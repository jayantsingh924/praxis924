# 0026. Engine decides, evidence proves, Lucy speaks — the deterministic mentor-voice principles

**Status:** Accepted (owner-ratified across the 2026-07-30 Slice 2 reviews)
**Date:** 2026-07-30

## Context

ADR 0024 built the Observation + Recommendation Engine; Slice 2 made it speak through
Mentor Notes. Across four owner review rounds that day, a set of principles emerged that
are **bigger than one card**: they govern every surface that will ever speak from the
learner model (Mentor Notes today; Continue reasons, Learning-Map actions, and the chat
opener in Slice 3; the planner in Phase E). They were ratified piecemeal in review; this
ADR records them as first-class, permanent decisions so future work — and especially
future AI-capability enthusiasm — cannot drift the product toward an LLM-first design.

## Decision

The division of labor is fixed:

> **Engine decides. Evidence proves. Lucy speaks. The LLM never guesses.**

1. **No LLM in Mentor OS decision-making.** Observations, recommendations, and every
   claim about the learner are deterministic rule outputs over persisted evidence
   (ADR 0024 D1, reaffirmed twice at review). An LLM may eventually *phrase*; it never
   *decides*, and phrasing remains a separate, owner-gated proposal.
2. **Evidence hidden by default, revealed on demand.** The learner experiences
   mentorship first; the report ("based on what?") is always one tap away and always
   complete — D8's chain down to attempt ids. Effortless by default, accountable on
   demand.
3. **One narrative → one insight → one action.** Lucy never enumerates observations.
   She synthesizes the whole set into a single thought about a single focus; a skill's
   multiple observations merge into one coherent claim; contradictions resolve into a
   story. One CTA per card.
4. **Analytics never become Lucy's default voice.** Raw counts and metrics ("12
   attempts in") read as system output even inside warm copy. Spoken lines carry
   evidence as the learner lived it ("you've given it real work"); exact numbers live
   in the disclosure.
5. **No unbacked concrete claims.** A number Lucy speaks must be derivable from
   learner evidence. Design constants (e.g. the engine's per-action `est_minutes`)
   are legitimate engine internals but are omitted from her voice — if the engine
   cannot justify a figure deterministically, she does not say it.
6. **Positive framing only when the evidence licenses it** (Voice Guide §7, law 5).
   Reframing is allowed ("the only thing still resisting"); a manufactured bright side
   is not. In a rough patch she points at the path, never the deficit, and never lies
   to be kind (T5 — truth over warmth).
7. **Each surface has its own role (D6).** All surfaces consume the one engine, but
   none repeats another's sentence: notes carry the insight, the map carries per-skill
   status, Continue carries the resume reason, chat opens knowing. Same engine, one
   character, distinct registers.
8. **Deterministic today; orchestration later.** Lucy becomes *agentic* on a surface
   only when that surface must synthesize **multiple deterministic systems** (planner +
   observations + learning map + recent activity + current lesson) into one message —
   a genuine multi-source composition that a single-payload narrator cannot do.
   LangGraph orchestration is a **future architecture layer above the deterministic
   engines, never a replacement for them**. Until Slice 3 gives that synthesis its
   inputs, there is nothing for an orchestrator to orchestrate; when the time comes it
   is its own owner-gated proposal.

## Alternatives considered

- **LLM-generated mentor notes** — rejected repeatedly and explicitly: cost per render
  (quota exhaustion is the platform's most common failure), unstable personality, C8
  confidence drift, and the house rule "LLM reviewers flag, never mutate." Good
  deterministic writing was judged sufficient — and it was.
- **Per-observation template rendering** — shipped first, rejected at review: reads as
  "database rows printed one after another" and let a same-skill contradiction reach
  the learner verbatim. Synthesis (principle 3) replaced it.
- **Always-visible evidence/confidence chips** — rejected: the default surface must
  feel like a mentor noticing, not a dashboard reporting (principle 2).

## Consequences

- Every future engine-voiced surface is testable against this list before it ships;
  drift toward analytics-speak or unbacked claims is a review-blocking defect, not a
  style nit.
- The narrator layer stays cheap, reproducible, and offline-safe (no provider quota in
  the mentor loop).
- The agentic threshold is now written down: multi-system synthesis, not vibes. An
  orchestration proposal must name the deterministic systems it composes and keep each
  of them authoritative for its own decisions.
- Where things live: laws of voice — `docs/product/lucy-voice-guide.md` (§7 Amendment
  1); engine contract — ADR 0024 + `docs/plans/observation-recommendation-engine-contract.md`;
  arc state — `docs/project-plan.md` §6.3.
