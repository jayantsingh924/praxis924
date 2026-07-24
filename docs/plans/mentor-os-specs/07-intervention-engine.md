# Spec 7 — Intervention Engine

> **Status:** ✅ **locked (2026-07-24)** · **Phase A ships with proactive `Intervene()` OFF (INV-51)** —
> daily plan (responsive) only; proactive turns on in Phase B with the Observe log. · **Freeze-sensitivity:**
> Low-Med (reads learner state; some triggers reference content) · **Depends on:** [Spec 1/3](01-learner-model.md) (state), [Spec 5](05-action-planner.md)
> (recommendation), [Spec 6](06-justification-object.md) (justification) · **Implements:** Constitution
> **Article VII — Restraint** (D39–D44, P7, P8).

## 1. Purpose

Spec 5 handles the **responsive** side (learner present → "what should we do today?"). **Spec 7 handles
the proactive side** (learner absent → "should we interrupt at all?"). Its default answer is **silence**;
every proactive intervention must be *earned*. This is the `Intervene()` path (vs Spec 5's `Respond()`).

> **Communication itself is a decision** (S7). Spec 7 is where that decision is made — and where it is
> usually *"no."*

## 2. Modes (D40) — the two-API split

| Mode | Entry | Bar | Owner |
|---|---|---|---|
| **Responsive** | `Respond()` — learner opened Lucy / asked | low (invited) | Spec 5 |
| **Proactive** | `Intervene()` — unsolicited | **high** (`value > cost`) | **this spec** |

## 3. Candidate proactive interventions

Each candidate has a **value** and a **priority class**:

| Trigger | Class | Phase-A availability |
|---|---|---|
| **derailment** — about to cement a serious misconception | safety-critical | 🔴 thin (needs richer signal — Phase B) |
| **prerequisite-gate** — about to attempt X with a broken base | high | 🟡 partial (needs "intent" signal) |
| **decay-loss** — a strong skill about to be forgotten; a 30-sec review saves it | medium | ✅ now (from `learner_skill_state`) |
| **milestone** — a rare, meaningful win worth marking | low | ✅ now |

**Honest Phase-A ceiling:** the *framework* (silence-default, budget, ranking) is complete, but the
*triggers* are thin — mostly **decay-loss** and **milestone**. Derailment, inactivity, and burnout need
the **Phase-B Observe log**. Celebration is a proactive intervention and obeys the same bar (over-
celebration is engagement-noise, D3).

## 4. The decision algorithm (default = silence)

1. **Detect** candidate interventions from state/events (Phase-A: decay-loss, milestone).
2. **Rank** by value within priority class (D44): `safety > derailment > decay-loss > milestone`.
3. **Budget (D43):** discretionary interventions draw from a per-session/period budget; **safety-critical
   bypasses the cap and always wins** (a budget must never silence a real derailment warning).
4. **Bar (D39):** emit an intervention only if `value > cost-of-interruption`. If nothing clears the bar,
   **emit nothing** — silence is the default, correct output (P7, P8).
5. **Sanction, don't voice:** the engine decides *whether* to intervene (D41); Lucy (Spec 9) only voices a
   sanctioned intervention. A sanctioned intervention is a **recommendation** — it reuses Spec 5's
   `recommendation_id` (D35) + Spec 6's JustificationObject (D31).
6. **Record the outcome** (accepted / dismissed / ignored) — **Unknown-preserved** (D22) — feeding the
   D42 acceptance metric (Spec 8).

## 5. Schema

```
interventions
  id              UUID PK                 -- also the recommendation_id (D35) when sanctioned
  user_id         UUID FK→users CASCADE, indexed
  type            String                   -- derailment | prerequisite_gate | decay_loss | milestone
  priority_class  String                   -- safety | high | medium | low
  value           Float                    -- ranking score
  budget_spent    Boolean
  justification_id UUID FK                  -- Spec 6 (D31)
  outcome         String default 'unknown' -- accepted | dismissed | ignored | unknown  (D22)
  engine_version / rule_version            -- D11
  created_at
```

## 6. Invariants

| # | Invariant | From |
|---|---|---|
| INV-44 | **Silence is the default** — a proactive intervention is emitted only when `value > cost`; otherwise nothing. | D39, P7, P8 |
| INV-45 | Discretionary interventions obey a **budget**; **safety-critical bypasses it** and is never budgeted away. | D43 |
| INV-46 | When several candidates exist, they **compete** — highest value wins, the rest wait/drop. | D44 |
| INV-47 | The decision is **engine-side**; Lucy cannot self-initiate a proactive message. | D41 |
| INV-48 | Every sanctioned proactive intervention carries a **JustificationObject + recommendation_id**. | D31, D35 |
| INV-49 | Outcomes are recorded with **Unknown preserved** — never inferred — feeding the acceptance metric. | D22, D42 |
| INV-50 | There is a **floor as well as a ceiling** — restraint is value-based, not rate-minimization; a genuine safety/derailment case is never suppressed. | D40 risk note |
| INV-51 | **Proactive intervention is a deploy-time feature flag.** When disabled (Phase-A default), `evaluate_interventions()` deterministically returns no proactive actions except critical safety/system events. Phase B turns it on with the Observe log — a clean transition. | D39, phased rollout |

## 7. Public interfaces

```
evaluate_interventions(user_id, context) -> [SanctionedIntervention]   # usually EMPTY (silence default)
record_intervention_outcome(intervention_id, outcome)                   # accepted | dismissed | ignored
```
Callers: **Spec 9** (Lucy voices a sanctioned intervention), **Spec 8** (acceptance-rate metric).

## 8. Dependencies & ADR links

- **Spec 1/3** (state), **Spec 5** (recommendation), **Spec 6** (justification), **Spec 8** (acceptance metric).
- Feeds **Spec 9** (voice).
- **ADR-G — `interventions`** schema + the budget/ranking/bar config (`rule_version`).

## 9. Freeze sensitivity — **Low-Med**

The framework is hierarchy-independent; some triggers (prerequisite-gate) resolve through the skill graph
(provisional scope). The decay-loss + milestone triggers read only `learner_skill_state`. Finalizable now;
the richer triggers arrive with the Phase-B Observe log regardless.

## 10. Testable acceptance criteria

| AC | Asserts | Guards |
|---|---|---|
| AC-1 | With no candidate clearing the bar, `evaluate_interventions` returns empty (silence) | INV-44 |
| AC-2 | Discretionary interventions stop at the budget; a safety-critical one is still emitted past it | INV-45, INV-50 |
| AC-3 | Given several candidates, only the highest-value is emitted; the rest wait/drop | INV-46 |
| AC-4 | Lucy cannot produce a proactive message without an engine-sanctioned intervention (architecture test) | INV-47 |
| AC-5 | Every sanctioned intervention has a JustificationObject + recommendation_id | INV-48 |
| AC-6 | An ignored intervention records `outcome='unknown'`, never a guessed result | INV-49 |
| AC-7 | With the proactive flag OFF (Phase A), `evaluate_interventions` returns empty (except any critical safety event); the daily plan is unaffected | INV-51 |

---

**Reconciliation summary:** makes Article VII executable — silence-by-default (D39), responsive/proactive
split (D40), engine-owned restraint (D41), acceptance metric (D42), budget with a safety bypass (D43),
competition/ranking (D44), and a floor so restraint never suppresses a real safety case (INV-50). Reuses
recommendation identity (D35) + justification (D31). Honest Phase-A ceiling: the framework is complete;
the rich triggers await the Phase-B Observe log.
