# Spec 5 — Action Planner

> **Status:** ✅ **locked (2026-07-24)** · **Freeze-sensitivity:** Med (maps actions to lessons/exercises via
> the provisional skill scope) · **Depends on:** [Spec 4](04-diagnosis-engine.md) (diagnoses),
> [Spec 1](01-learner-model.md) (graph), [Spec 3](03-assertion-policy.md) (state) · **Implements:**
> Constitution **Article III (Action)** + **V (Humanity)** — D14–D17, D20, D24, D25 (D39–D44 restraint is
> Spec 7's; the plan is *responsive*).

## 1. Purpose

Spec 4 answered *why* (brutally honest). **Spec 5 answers "what is the smallest useful next step?"
(compassionately.)** It takes diagnoses and produces the **daily plan** — an ordered, bounded,
momentum-preserving set of actions, each carrying a stored prediction and a measurement handle. This is
the **Decide** engine. Selection is **pure deterministic code** (D6 daily plan); the LLM writes only the
greeting prose (Spec 9), never the plan.

This is where *honest measurement* becomes *humane guidance* — the emotional turn of the whole system.

## 2. Diagnosis → action mapping (D13)

| Primary diagnosis (Spec 4) | Action | Concrete target |
|---|---|---|
| never-attempted | teach | the lesson (`content_item_skills`) |
| **weak-prerequisite** | **fix the deepest unmet prerequisite** | its lesson + practice |
| decaying | short review | a spaced revision item |
| looks-memorized | varied/transfer practice | different exercises on the node |
| repeated-mistake | explain + example, then re-practice | Lucy (Spec 9) + a worked example |
| low-mastery-low-volume | practice | exercises on the node |

## 3. The algorithm (deterministic)

1. **Collect** the learner's prioritized diagnoses (Spec 4) → map each primary to a candidate action (§2).
2. **Bucket** (design §6): *review-due* (decaying, cheap, prevents loss) → *weak-unlocked* (weak with
   prerequisites satisfied) → *frontier* (unknown with prerequisites satisfied).
3. **Objective (D14):** order by **expected next-attempt improvement**, **subject to constraints
   {curriculum coverage, prerequisite completion, long-term retention}** (the Goodhart guard) — *never*
   lessons-completed or time-spent.
4. **Momentum shaping (D24, D25, §5) — the compassion layer:** globally, not locally. Cap consecutive
   down-the-graph (prerequisite) items; **interleave ≥ 1 real forward/win item** during remediation. A
   plan the learner will *sustain* beats a locally-optimal one they abandon.
5. **Smallest effective (D15):** select the minimal set that moves the metric — "one concept + two
   exercises," not "complete the path." **Budget by available minutes** (~6 min/exercise, ~12 min/lesson).
6. **Attach a prediction + handle (D17, D35):** each item stores its expected next-attempt improvement
   (internal-first; voiced only at the Firm rung) and a `recommendation_id` — the join key Spec 8 measures.
7. **Persist** to `learner_daily_plan` (cache, per UTC day, rebuildable). The greeting is Spec 9.

## 4. Schema

```
learner_daily_plan                     -- cache/projection, regenerated per UTC day (design §6)
  id            UUID PK
  user_id       UUID FK→users CASCADE, indexed
  plan_date     Date                    -- UTC day
  items         JSONB                   -- ordered [{ kind, skill_id, lesson_id?, exercise_id?,
                                        --            diagnosis, reason, est_minutes,
                                        --            prediction, recommendation_id }]   ← D17, D35
  est_minutes   Integer
  engine_version / rule_version          -- D11
  generated_at  DateTime(tz)
  UNIQUE (user_id, plan_date)
```
Each `recommendation_id` (D35) is the stable identity that ties recommendation → outcome → measure (Spec 8).

## 5. Momentum & the Progress-vs-Precision guard (D24/D25) — the handoff from Spec 4

Spec 4's prerequisite-first diagnosis can point *deep*. Spec 5 is where honesty is tempered into
sustainability:
- **Never** send an unbroken run of pure remediation — interleave a real win (a forward item the learner
  can succeed at now). The win is *real progress* (a genuine forward task), never mere praise (D24 + D30).
- **Cap** consecutive down-the-graph sessions; if a learner is weak all the way down, we descend *one
  sustainable step at a time*, not to the root in one plan.
- **Optimize globally (D25):** the sustainable path is the *actually* optimal one once abandonment is
  counted — this is not a compromise of the objective, it's a truer accounting of it.

## 6. Invariants

| # | Invariant | From |
|---|---|---|
| INV-30 | **Selection is deterministic pure code**; the LLM writes only prose (Spec 9), never the plan. | D6 |
| INV-31 | Objective = **expected next-attempt improvement, constrained by {coverage, prerequisite completion, retention}** — never lessons/time. | D14 |
| INV-32 | Every plan is the **smallest effective intervention** — bounded by minutes, never "complete the path." | D15 |
| INV-33 | **Momentum preserved** — no unbroken run of pure remediation; ≥ 1 real forward/win interleaved; consecutive down-graph capped. | D24, D25 |
| INV-34 | Every plan item carries a **stored prediction (internal-first)** + a **`recommendation_id`**. | D17, D35 |
| INV-35 | The plan is a **rebuildable cache** (per UTC day); it writes only `learner_daily_plan`, never learner truth. | D26, design §6 |
| INV-36 | **Stable, not just deterministic** — if the learner's state and `rule_version` are unchanged, the plan is identical across regenerations/refreshes (deterministic tie-breaking, no wall-clock in ordering). The learner never sees the plan churn without a reason. | UX trust |

## 7. Public interfaces

```
get_todays_plan(user_id) -> DailyPlan      # lazily generated on first call of the UTC day, then cached
```
The plan is **responsive** (surfaced when the learner shows up) — not a proactive interruption; proactive
nudges + the intervention budget are **Spec 7**. The greeting prose is **Spec 9**. Spec 6 wraps each
item's justification.

## 8. Dependencies & ADR links

- **Spec 4** (diagnoses), **Spec 1** (graph/prereqs), **Spec 3** (state), existing `find_practice_exercise`-style lookups (design §6).
- Feeds **Spec 6** (per-item justification), **Spec 8** (measurement via `recommendation_id`), **Spec 9** (Lucy voices the plan).
- **ADR-F — `learner_daily_plan`** schema + the constrained-objective + momentum rules as a versioned contract.

## 9. Freeze sensitivity — **Med**

Maps actions to concrete lessons/exercises through the skill graph — inherits Spec 1's *provisional*
scope. The planning *logic* is hierarchy-independent and finalizable now; the action→content resolution
verifies against the completed hierarchy at build time.

## 10. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | Same inputs → same plan (deterministic); no LLM in selection | INV-30 |
| AC-2 | A learner weak down a prerequisite chain gets **≤ cap** consecutive remediation items **and ≥ 1 forward/win** | INV-33 (D24/D25) |
| AC-3 | The plan is bounded by the minute budget; it never emits "complete the path" | INV-32 |
| AC-4 | Every item has a non-null `prediction` and `recommendation_id` | INV-34 |
| AC-5 | A plan that would skip a required prerequisite to chase an easy next-attempt win is **rejected** by the coverage/prereq constraint | INV-31 (Goodhart guard) |
| AC-6 | Regenerating the plan the same UTC day is idempotent; it writes only `learner_daily_plan` | INV-35 |
| AC-7 | The objective never ranks by lessons-completed or time-spent | INV-31 |
| AC-8 | A refresh with unchanged state + `rule_version` returns the **identical** plan (no churn) | INV-36 |

---

**Reconciliation summary:** converges Article III + V into the executable daily plan — deterministic
selection (D6), the constrained next-attempt objective (D14 + Goodhart guard), smallest effective
intervention (D15), momentum/global-optimization (D24/D25), stored predictions + recommendation identity
(D17/D35), and a rebuildable per-day cache (design §6). Proactive interruption + budget are deferred to
Spec 7. No new philosophy — this is where five ratified decisions become one coherent mentor behavior.
