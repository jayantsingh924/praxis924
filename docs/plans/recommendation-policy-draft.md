# Recommendation Policy — **RATIFIED** (Practice Engine V2 constitution)

**Status: ✅ RATIFIED by the owner, 2026-07-27 — all nine decisions approved as proposed
(rulings recorded in §6), plus one owner-added principle (Recommendation Conservatism,
§5 R6).** This document is to Practice Engine V2 what ADR 0022 is to the Skill Graph:
policy first, presentation later. Guiding question for every future recommendation
feature: *"Is learner ko ye recommendation dene ke liye hamare paas kaafi evidence hai?"*
If the answer is no: improve the evidence model first, or stay silent.

## The Recommendation Constitution (owner, 2026-07-27)

1. **Claim strength ≤ evidence strength.**
2. **Recommendations are deterministic, not LLM-generated.**
3. **Recommendations optimize learning, not engagement.**
4. **When uncertain, recommend less — not more.**
5. **Recommendations explain themselves whenever possible.**

Method note: §0 states what was ALREADY policy in shipped, tested code (ratified as-is —
never re-litigate casually); §1–§5 compose those primitives; §6 records the nine new
rulings.

## 0. The policy that already ships (baseline — ratify, don't reinvent)

Verified against `planner_service.py` / `diagnosis_service.py` / `assertion_service.py` /
`mentor_delivery.py` as deployed:

| Already-shipped policy | Where |
|---|---|
| Recommendations are **deterministic engine output**; the LLM never selects (D12/INV-30); Lucy phrases, never picks | planner/delivery |
| **Prerequisite-first** (⭐): a blocked skill redirects to the *deepest unmet* prerequisite; several blocked symptoms collapse into ONE root action | diagnosis D13 |
| Diagnosis names the cause, not the label: `never_attempted / weak_prerequisite / decaying / looks_memorized / low_mastery_low_volume / on_track` | diagnosis registry |
| Ordering: `review_due` → `weak_unlocked` → `frontier`, lowest effective-mastery first, slug tie-break — zero randomness | planner |
| **Momentum rule** (D24/25): never a wall of remediation — one frontier "win" interleaved early | planner |
| **Budget, not count**: plan fills to 25 est-minutes ("smallest effective", D15) | planner |
| **Stability**: plan cached per UTC day; no churn within a day (INV-36) | planner |
| **Decay trigger exists**: `p_known ≥ 0.6 AND retrievability < 0.7` ⇒ `decaying` ⇒ review-due (fires with NO new activity — pure time) | diagnosis |
| **Honest silence**: no touched skills ⇒ warming-up, never fabricated items (D8) | delivery |
| Surfacing gates: only published lessons; only published+generated challenges; degrade to lesson link, never dead-link (D6) | delivery |
| **Ambient = pull = free; every push is Restraint-gated and OFF** (INV-51) | ADR 0020 |
| Every item carries `recommendation_id` (D35 effectiveness join key) + `prediction` (D17) — the measurement loop is pre-wired | planner |

## 1. Triggers — when to recommend, when to stay silent

- **T1 (ships today, ratify):** recommendations exist only when diagnosis produces a
  non-`on_track` result from real state; zero tracked skills ⇒ warming-up.
- **T2 (ships today, ratify):** decay alone is a trigger — a formerly-learned skill
  resurfaces as `review` when retrievability < 0.7, without any new attempts.
- **T3 — NEW (D-1):** *minimum-evidence floor for weakness-framing.* Today a `weak` label
  can fire from **one** attempt (certainty clears the 0.2 floor when recent). Proposal:
  keep the recommendation but **gate the framing on the assertion rung** — below `soft`
  (attempts < 3 or distinct < 2) the reason reads exploratory ("let's find out where you
  stand") instead of diagnostic ("needs more practice"). Claim strength ≤ evidence
  strength, applied to copy.
- **T4 — NEW (D-2):** *solved-challenge re-recommendation.* Does a passed challenge ever
  return (mastery maintenance)? Proposal: only via the decay trigger, at most once per
  skill per decay episode — never as filler.

## 2. Eligibility — evidence thresholds behind each claim

- **E1 (ships, ratify):** rung gates the *claim*: Silent < 3 attempts / < 2 distinct items;
  Firm needs certainty ≥ 0.6 + retrievability ≥ 0.5; Mastery needs non-MCQ evidence
  (INV-17). Recommendations may exist below Firm; *assertions* may not.
- **E2 — NEW (D-3):** *provisional handling in learner-facing claims.* Proposal:
  `provisional=True` skills render qualified copy ("looking strong — confirm it in code")
  and their challenge recommendation is prioritized — provisionality becomes the nudge
  toward exactly the evidence that clears it.
- **E3 — NEW (D-4):** *interview-readiness %* (owner listed it; formula must be policy
  before any surface). Proposal: readiness over a skill-set = weighted rung score
  (mastery=1.0, firm=0.75, soft=0.4, silent=0) × retrievability, provisional capped at
  firm-weight; **updates only on rung transitions** (not per-attempt) so the number never
  jitters. Belongs to Interview Track but ratifying the formula here prevents an ad-hoc
  one later.

## 3. Selection — which one, when several qualify

- **S1 (ships, ratify):** bucket priority + lowest-mastery-first + momentum interleave +
  25-minute budget. This IS the selection policy; V2 adds cases, not a new ranker.
- **S2 — NEW (D-5):** *challenge vs lesson within a focus item.* Today both attach when
  eligible. Proposal: the recommended ACTION follows the diagnosis — `looks_memorized` ⇒
  challenge-first (varied practice is its prescription); `low_mastery_low_volume` with rung
  ≥ soft ⇒ challenge-first; `never_attempted` / `weak_prerequisite` ⇒ lesson-first;
  `decaying` ⇒ lesson review, challenge if previously passed.
- **S3 — NEW (D-6):** *repeat of a previously-failed challenge.* Proposal: re-offer only
  after new positive evidence on the same skill since the failure (an attempt-driven gate,
  not a timer) — "try again now that you've practiced", never "try the same wall again".
- **S4 (Topic Practice ordering, ratify from V2 draft):** unsolved-first → difficulty
  ascending → deterministic tie-break; solved ones listed but de-emphasized.

## 4. Surfaces — where each form appears

| Surface | Shows | Status |
|---|---|---|
| Dashboard | Today's plan (top items + est minutes) + continuity | ships |
| Lucy chat | Same plan via read-only tool; Lucy NEVER invents a recommendation the planner didn't emit | ships (rule to ratify) |
| Practice page (V2) | The full plan + Topic Practice entry points | new surface, same data |
| Lesson page (V2) | Contextual only: THIS lesson's skill state + its challenge — no cross-selling other skills mid-lesson | **NEW (D-7)** scope ruling |
| Interview (later arc) | Readiness % (E3 formula) + track progress | deferred |

## 5. Restraint — when NOT to

- **R1 (ships, ratify):** no proactive push, period (INV-51 stays until Phase B validation).
- **R2 (ships, ratify):** within-day stability — the plan never reshuffles under the learner.
- **R3 (ships, ratify):** budget cap — 25 minutes, not "more is better".
- **R4 — NEW (D-8):** *staleness acknowledgment.* Same skill recommended N consecutive
  days with zero engagement ⇒ vary the framing and demote it one slot on day N+1 (never
  guilt copy — "Lucy notices me, never pesters me"). Proposal: N=3.
- **R5 — NEW (D-9):** *completion feedback.* A completed plan item ticks off same-day
  (derived at read from attempts — no new state, per the V2 draft) and is not replaced
  intra-day (the day's plan is done when it's done; more practice is learner-initiated via
  Topic Practice).
- **R6 — Recommendation Conservatism (owner-added at ratification):**
  **under-recommend > over-recommend.** When any gate in this document is ambiguous for a
  given learner state, the resolution is silence, not a guess. A missed recommendation
  costs a session; a wrong one costs trust.

## 6. Rulings — all nine APPROVED as proposed (owner, 2026-07-27)

| # | Decision | Ruling | Owner note (recorded) |
|---|---|---|---|
| D-1 | Weakness-framing evidence floor | ✅ | One attempt never declares "weak". ❌ *"You are weak at State Management"* → ✅ *"We'd like a little more evidence before drawing conclusions — try another exercise or challenge."* |
| D-2 | Solved-challenge return | ✅ | Decay-only; daily repeats would feel like punishment |
| D-3 | Provisional copy + nudge | ✅ | Lucy must not act certainty: "early signal… initial evidence… let's confirm" |
| D-4 | Readiness formula + cadence | ✅ | The % must not continuously move — only on meaningful evidence change (rung transitions) |
| D-5 | Challenge-vs-lesson per diagnosis | ✅ | Never-attempted → lesson; knows-concept → challenge. Reduces learner frustration |
| D-6 | Failed-challenge repeat gate | ✅ | Timer-based repetition rejected; positive evidence first |
| D-7 | Lesson-page surface scope | ✅ strong | "Lesson page is a learning surface, not a marketplace" |
| D-8 | Staleness rule | ✅ | Never guilt; Lucy is not a nagging system |
| D-9 | Completion feedback | ✅ | Same-day visible progress; no artificial refill |

Owner-flagged strategic asset: every item's `recommendation_id` + `prediction` (D35/D17)
make the loop measurable — *recommendation → accepted/ignored → solved → mastery moved* —
so the engine's effectiveness is auditable, and improvable, without guessing.

**Next per the ratified build order:** OpenSpec `add-topic-practice` → implementation →
Guided Practice → Interview Track. Each slice honors this constitution.
