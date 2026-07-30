# Observation + Recommendation Engine — Design Contract

**Status:** PROPOSED — co-founder review required before any code. On approval this
becomes ADR 0024 and opens the Mentor OS engine window (v1 is frozen; this is a new,
additive subsystem — a version decision, not a patch).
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
outcome is a manufactured certainty — C8). Expected-outcome copy is **rejected for
v1** unless the owner rules otherwise. *(Open question OQ-2.)*

---

## §2 — Open questions for the owner
- **OQ-1:** Confidence thresholds (D3's 5/15) are placeholders — tune at review, or
  ship as experiment-layer values (laws §5.2a) tunable without re-review?
- **OQ-2:** Continue-card "expected outcome" (owner sketch): allow as a hedged
  expectation ("this usually moves Building within ~2 sessions") or omit v1? Contract
  recommends **omit** (C8).
- **OQ-3:** Recommendation difficulty adaptation (owner: "today's challenge should be
  easier after 3 failed attempts") — v1 scope or Phase E (planner) scope? Contract
  recommends **Phase E**: v1 recommends *which* skill/action, not *how hard*.

## §3 — Non-goals of v1
No LLM-generated psychology ("you hesitate", "you avoid"), no time-on-page telemetry,
no cross-learner comparison (A9: temporal self-comparison only), no engagement
optimization of any kind (C9), no new UI surfaces.
