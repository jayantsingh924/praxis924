# ADR 0025 — The Mission Composer (Phase E Planner) & "Today's Mission"

**Status:** Accepted (owner-ratified 2026-07-30). Instantiates the "Planner
(Phase E, later)" slot reserved in [ADR 0024](0024-observation-recommendation-engine.md)
D6 — an additive consumer of the engine, not a new subsystem and not a reopening of
Mentor OS v1.
**Full contract:** [`docs/plans/mission-composer-contract.md`](../plans/mission-composer-contract.md)
(P1–P2, §F foundation chain, D1–D10 + ruled OQs — that document is normative; this
ADR records the decision.)

## Context

The owner's product ruling (co-founder sessions, 2026-07-30): Learn Mode and Practice
Mode are **entry points, not modules** — lessons, quizzes, and practice are building
blocks of one adaptive daily plan. The dashboard's job is not a static "Continue
Learning" link but the smallest executable plan: **Today's Mission**. The
Recommendation Engine emits a list; something must *solve constraints over it* (time
budget × weak areas × decay gaps × goal mode) and compose a bounded, explainable,
declinable plan. That is a planning problem, and it is exactly what Phase E was
reserved for.

## Decision

Build the Mission Composer as a deterministic planner over the ADR 0024 engine,
governed by two ratified principles and a six-line foundation chain (contract §F):

> **P1 — Never stranded, never steered.** Every surface exits into a next step whose
> reason is visible and which is always declinable; planning shifts toward the
> learner as proficiency grows (graduation clause).
>
> **P2 — Onboarding personalizes the first mission. Observation personalizes every
> mission after that.** Onboarding predicts; observation proves. No labels.

1. **Deterministic, derived on read, day-pinned (D1, D10).** `mission = f(evidence ≤
   cutoff, day)`; cutoff pins at day start. A composed mission is a **stable learner
   contract** — it changes only via explicit "Refresh Plan" or the next cycle
   (catastrophic target-deletion is the sole non-learner exception). No stored
   mission table, no LLM.
2. **v1 contents (D2):** Continue Lesson + 1–2 engine recommendations (with full
   because-chains) + 3–5 review MCQs. Time constraint = **budget (upper bound),
   never a prediction**. Cut: readiness %, precise time estimates.
3. **Payload-enforced agency (D3):** `because` required, `skippable` always true,
   skip = signal not error; cold start degrades to honest warming-up.
4. **Onboarding is a prior in three classes (D4–D6):** constraints (never
   evidence-overridden), self-assessment (low-confidence prior, *replaced* not
   averaged, verified inside missions — star-ratings rejected in favor of a Phase 2
   Lucy conversation mapped to canonical skills), and goal (mission-mode selector).
   Mission v1 ships on existing `experience_level`/`learning_track`; the onboarding
   revamp is slice 2 via the queued onboarding-as-conversation LX item. Learning-
   styles questions are cut (D5). Rest days still offer a declinable option (D6).
5. **Closure and success (D8, D9):** a mission ends in a deterministic reflection,
   not a badge — under **promise-safety** (Lucy may only announce what tomorrow's
   composer is bound to do; closure derives from a preview of the next composition).
   Explicit per-item skip/complete is a ruled, minimal signal-inventory addition.
   **Mission success = evidence produced, not items completed**; completion rate is
   never a KPI; the real metric remains next-attempt-improved-after-intervention.
6. **The claim rule (contract §5, product culture):** *if we cannot honestly support
   a claim with evidence, we don't make the claim.*

## Consequences

- The loop closes end-to-end: Onboarding → Compose → Execute → Observe → Reflect →
  Compose. Mission execution's output is **evidence, not progress** — the cyclic
  architecture the owner named "Learning OS".
- Implementation order: Today's Mission dashboard card backed by `GET /mentor/mission`
  (deterministic planner), sequencing naturally beside Observation Engine Slice 3
  (both are consumer surfaces of the same engine).
- Deliberately out: Technology Explorer / concept browse (blocked on skill tagging,
  OQ#2 — still the critical path for the wider Practice vision), interview-mode
  packaging, 3-horizon dashboard, "Mission Memory" one-day continuity (parked,
  future ADR), graduation mechanics.
- Any future proposal that reintroduces streaks, autoplay-style steering, outcome
  predictions, or unevidenced labels must first defeat P1/P2 and the claim rule —
  in writing.
