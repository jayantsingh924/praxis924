# Observation + Recommendation Engine — Design Contract

**Status:** APPROVED 2026-07-30 (owner review) — frozen as
[ADR 0024](../decisions/0024-observation-recommendation-engine.md). D1–D7 ratified,
D8 (traceability) added at review, all OQs resolved (see §2). The Mentor OS engine
window is open; implementation follows this contract.
**Date:** 2026-07-30
**Owner directives this implements:**
- *"Freeze the UI. Connect the existing surfaces through the learner model. Every
  interaction should update the model, every page should consume it."*
- *"Observation Engine sirf observations na banaye — uske saath Recommendation Engine
  bhi ho: Observation → Recommendation → Reason."*
- The three-question gate: every output answers *what was observed / what is now
  believed / what should the learner do next.*

---

## §0 — What this is, in one loop

```
learner acts (attempt / challenge / run / lesson)
        │  already persisted evidence
        ▼
OBSERVATION ENGINE          deterministic rules over evidence
        │  observations (persisted, confidence-labelled, inspectable)
        ▼
RECOMMENDATION ENGINE       derived on read, never stored
        │  recommendation + because (observation refs)
        ▼
SURFACES CONSUME            Mentor Notes · Learning Map rows · Continue card ·
        │                   chat opener · (later) the daily planner
        ▼
learner acts differently  →  loop
```

The owner's five review gaps map onto exactly two engine outputs:
map-row next-action, Continue-card reason, Mentor Notes speaking, chat context,
"dashboard visibly updates" — all are **recommendations with reasons** rendered into
homes that already exist. No new UI.

---

## §1 — Decisions proposed (each needs a ✓/✗)

### D1 — Deterministic v1. No LLM anywhere in the observation path.
Observations are rule outputs over persisted evidence, reproducible from the DB at any
time. An LLM may later *phrase* a note; it never *decides* one.
**Evidence:** C8 (claims carry real confidence — a sampled LLM claim cannot); the
house rule "LLM reviewers flag, never mutate"; F1/F5 (Lucy's ambient voice is
deterministic); prime directive (Lucy never invents the learner).

### D2 — Signal inventory v1: only what is already persisted.
| Signal | Source (exists today) |
|---|---|
| Quiz correctness, per skill, over time | `exercise_attempts` (+ skill tags) |
| Code evidence: pass/fail, retries, verdict scores | `challenge_attempts` |
| Quiz-strong-but-code-absent asymmetry | both, joined via skill |
| Completion vs evidence asymmetry ("reads, doesn't attempt") | `lesson_progress` × attempts |
| Decay (correct once, long silence) | attempt timestamps × rung |
**Explicitly OUT of v1 (each needs new event capture, and each is a surveillance-risk
ruling per C5/T4, default NO until measured):** reading time, hint-reveal events,
per-run editor telemetry, session cadence ("you learn better in the morning").
**Evidence:** C5 (attention must never become surveillance) + R4.2 (default to the C5
side; that failure is silent). The owner's "learning rhythm" idea stays parked behind
an explicit future ruling.

### D3 — Observation shape: append-only, confidence-labelled, versioned.
New table `mentor_observations`: learner_id, kind (enum), skill_id?, statement_seed
(server-authored copy, same precedent as timeline `title_seed`), confidence
(`low|medium|high` from evidence count thresholds — e.g. no observation below 5
relevant attempts, high ≥ 15), evidence_refs (attempt ids), policy_version,
generated_at, dismissed_at?.
**Evidence:** C8 (confidence carried); A9/C4 (recall must be inspectable, correctable,
refusable — see D5); `policy_version` precedent from `/practice/skills`.

### D4 — Recommendations are DERIVED on read, never stored.
`GET /mentor/recommendations?surface=` computes from (observations × skill states ×
plan) at request time and returns `{action, target, est_minutes?, because: [observation
statement_seeds]}`. No staleness, no second source of truth.
**Evidence:** "derive, don't cache derivable UI state" (house rule); a stored
recommendation contradicting a fresh skill state would be a false model claim (A4).

### D5 — Observations are the learner's data: inspectable, correctable, refusable.
Mentor Notes IS the inspection surface. Every note is dismissable (sets
`dismissed_at`; a dismissed observation never resurfaces and is excluded from
`because` chains). Included in the existing export; deleted with learner data.
**Evidence:** C4 verbatim ("what is remembered must be inspectable, correctable, and
refusable"); A9 (provenance visible — `because` chains ARE the provenance).

### D6 — Consumption map (the loop, made visible — zero new components)
| Surface (exists) | Consumes |
|---|---|
| Mentor Notes | top observations, Lucy-voiced: *observation → recommendation → because* |
| Learning Map row | its skill's recommendation as the row's next-action line |
| Continue card | the recommendation's `because` for the chosen lesson |
| Chat opener | today's top observation folded into Lucy's grounding (she opens knowing) |
| Planner (Phase E, later) | recommendations re-rank the daily plan |

### D7 — What Lucy may SAY about an observation follows the voice guide.
Statement seeds are work-directed (A3/C6), carry confidence ("early signal" vs
"consistent pattern"), and never predict ("Input Modeling → Building" as a promised
outcome is a manufactured certainty — C8). Expected-outcome copy is **omitted in v1**
(OQ-2, ruled).

### D8 — Full traceability: Observation → Evidence → Recommendation → Because. *(owner addition, review 2026-07-30)*
Every learner-facing suggestion is explainable by **concrete learner evidence**, not
only by a generated statement. Concretely:
- An observation **without `evidence_refs` is invalid** — enforced at write, not
  convention.
- A recommendation's `because` carries the full chain: each entry is
  `{observation_id, statement_seed, evidence_refs}` — down to the attempt ids.
  Surfaces render the statement; the payload always carries the evidence beneath it,
  so any note can answer "based on what, exactly?"
- A dismissed observation (D5) drops out of every `because` chain it appears in.
**Evidence:** A9 (valence of recall comes from provenance — the chain IS the
provenance, machine-checkable); A4 (a system that can show its working reads as
intent-aligned); the evidence-first philosophy this product opens with.

---

## §2 — Open questions — RESOLVED (owner review, 2026-07-30)
- **OQ-1 → configurable.** Thresholds ship as experiment-layer config (laws §5.2a),
  tunable against real learner data without re-review; the active values are stamped
  into each observation's `policy_version` so history stays interpretable.
- **OQ-2 → omitted.** No expected-outcome copy in v1 (C8).
- **OQ-3 → Phase E.** v1 recommends *which* skill/action; difficulty adaptation
  belongs to the planner.

## §3 — Non-goals of v1
No LLM-generated psychology ("you hesitate", "you avoid"), no time-on-page telemetry,
no cross-learner comparison (A9: temporal self-comparison only), no engagement
optimization of any kind (C9), no new UI surfaces.

---

## §4 — Implementation status (appendix, 2026-07-30)

Slices 1–2 shipped same-day; live state and remaining work tracked in
[`project-plan.md` §6.3](../project-plan.md) (do not duplicate here). Notable deltas
against this contract discovered in implementation review:
- **Rules v2** — `QUIZ_STRONG_CODE_MISSING` tightened (firm/mastery rung + non-weak
  state); see ADR 0024 post-acceptance notes.
- **`est_minutes` is a design constant** (per-action: 10/8/15), not learner evidence —
  it stays in the recommendation payload but is excluded from Lucy's spoken lines
  ([ADR 0026](../decisions/0026-engine-decides-evidence-proves-lucy-speaks.md),
  principle 5).
- **D6 rendering ruling:** Mentor Notes SYNTHESIZES (one narrative → one insight →
  one action; evidence behind "based on what?"), it never enumerates observations —
  the full voice principles are ADR 0026 + Voice Guide §7.
