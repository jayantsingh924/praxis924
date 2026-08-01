# ADR 0024 — The Observation + Recommendation Engine

**Status:** Accepted (owner-ratified 2026-07-30). Opens the Mentor OS engine window —
Mentor OS v1 stays frozen; this is a new, additive subsystem.
**Full contract:** [`docs/plans/observation-recommendation-engine-contract.md`](../plans/observation-recommendation-engine-contract.md)
(D1–D8 + resolved OQs — that document is normative; this ADR records the decision.)

## Context

The Lucy Experience arc made the learner model *visible* (Learning Map, Mentor Notes,
evidence strips), but the surfaces still render **state without insight**: no
observation of patterns, no recommended next action, no reason. The owner's ruling:
the product's differentiator is that after every interaction the learner feels
*"the system observed my learning, understood it, and decided my next step from that
observation."* Five perceived UI gaps (map next-actions, Continue reasons, Mentor
Notes content, chat context, the visible loop) are one missing engine, not five
features. A standing UI freeze forbids solving this with new components.

## Decision

Build one engine with two halves and a mandatory chain:

> **Observation → Evidence → Recommendation → Because**

1. **Deterministic only (D1).** Observations are rule outputs over persisted
   evidence, reproducible from the DB. No LLM decides an observation; no generated
   psychology.
2. **Persisted signals only (D2).** v1 reads `exercise_attempts`,
   `challenge_attempts`, `lesson_progress`, and skill states. Reading-time, hint
   events, and rhythm telemetry are excluded (C5 surveillance rulings, default NO).
3. **Observations are data (D3, D5).** Append-only `mentor_observations` with
   confidence labels, server-authored statement seeds, `policy_version`, and
   mandatory `evidence_refs`; inspectable, dismissable, exported and deleted with
   learner data (C4).
4. **Recommendations are derived, never stored (D4).** Computed on read from
   observations × skill states × plan; every payload carries the full traceability
   chain down to attempt ids (D8 — an observation without evidence is invalid, and
   every "because" can answer *based on what, exactly?*).
5. **Consumed by existing surfaces only (D6).** Mentor Notes (primary voice),
   Learning Map rows, Continue card, chat opener, and later the planner (Phase E
   difficulty adaptation — out of v1). Voice-guide-bound copy; no outcome
   predictions (D7, C8).
6. **Thresholds are experiment-layer config (OQ-1)** — tunable against real learner
   data without re-review; active values stamped per observation.

## Consequences

- The loop closes: every interaction updates the model; every page consumes it; every
  suggestion is justified by concrete evidence — transparency is machine-checkable,
  not editorial.
- New backend surface area: the observations table, the rules service, and a
  recommendations read endpoint — plus consumption wiring in five existing homes.
- The engine inherits the constitution's obligations: C4 (refusable memory), C5 (no
  surveillance capture), C8 (carried confidence), A9 (provenance) are structural
  requirements here, not style guidance.
- Future observation kinds and signals require extending the contract, not ad-hoc
  rules — D2's exclusions can only be lifted by an explicit ruling.

## Post-acceptance notes (2026-07-30)

- **Slice 1 (the engine) and Slice 2 (Mentor Notes speak) SHIPPED** the same day —
  implementation state tracked in [`project-plan.md` §6.3](../project-plan.md); the
  session checkpoint is
  [`plans/checkpoint-2026-07-30-mentor-visibility-arc.md`](../plans/checkpoint-2026-07-30-mentor-visibility-arc.md).
- **Rules v2:** `QUIZ_STRONG_CODE_MISSING` was tightened in review — v1 fired on any
  provisional non-silent skill, letting one card claim "keeps slipping" and "strong on
  quizzes" about the same skill. v2 requires a firm/mastery rung and a non-weak state;
  v1 rows self-heal on refresh. Stamped via `policy_version` (OQ-1 machinery worked as
  designed).
- **How the engine SPEAKS is now governed by** [ADR 0026](0026-engine-decides-evidence-proves-lucy-speaks.md)
  (deterministic mentor-voice principles) and the Voice Guide §7 stance laws — this
  ADR stays the authority on what the engine *is*; those govern what it *sounds like*.
