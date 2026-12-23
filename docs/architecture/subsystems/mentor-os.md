# Subsystem: Mentor OS + Lucy (the persistent AI mentor)

> ## 🟢 Mentor OS v1 — COMPLETE & CLOSED
> **Product-owner-declared, 2026-07-25**, after a dedicated final audit (dead code, security,
> performance, rollback, documentation — see the CHANGELOG and commit history around that date).
> **Further work is evolution only — no architecture redesign without a demonstrated limitation.**
> Every future curriculum (React, .NET, Laravel, Spring, Django, …) *uses* Mentor OS; it does not
> redesign it (see the [onboarding runbook](../../ops/mentor-os-curriculum-onboarding.md)).
>
> **⚠️ Scope of "complete" — read precisely.** This closes the **engine + reference
> implementation** (this doc's scope: skill graph, mastery, diagnosis, planner, events, Lucy's
> presence/delivery layer). It does **not** mean the Praxis924 *AI Mentor experience* is done —
> that's the whole next chapter (Journey View, weekly/monthly reviews, interview readiness,
> push/email, mobile, richer Lucy phrasing — see "Deferred" below, all product/UX work that
> *builds on* this closed engine). Next focus: beta shipping, real learners, and evolving
> **Lucy Experience** from real usage — not specs.

> ### 🧭 Direction (owner, 2026-08-24) — [ADR 0033](../../decisions/0033-mentor-os-is-the-common-intelligence-layer.md)
> Mentor OS is the **common intelligence/decision layer of the whole application**, not just the
> mastery/diagnosis engine described below. New intelligence features must make Mentor OS more
> capable rather than spawn an independent mini-brain; specialised components (JD extraction,
> etc.) are **capabilities it uses**, not rival decision systems. Phase 2 — extracting Mentor OS
> as a reusable service/API/SDK — is **direction only; do not build that abstraction now**.
> ⚠️ This sets *where evolution points*; it is **not** permission to redesign, and does not
> weaken the "v1 COMPLETE / no redesign without a demonstrated limitation" rule above.

**Status:** v1.0 COMPLETE — reference implementation live (dev DB, `Building REST APIs with FastAPI`) ·
**ADRs:** [0018](../../decisions/0018-mentor-os-skill-graph-schema.md) (skill graph + Amendment 1: canonical
vs framework skills) · [0019](../../decisions/0019-mentor-os-learner-skill-state.md) (learner model contract) ·
[0020](../../decisions/0020-lucy-mentor-os-integration-contract.md) (Lucy delivery layer) ·
**Constitution:** [Mentor OS Discovery decisions](../../plans/mentor-os-discovery/01-decisions-ledger.md) (D1–D49) ·
**Onboarding:** [Curriculum onboarding runbook](../../ops/mentor-os-curriculum-onboarding.md)

A one-page orientation. Read this to understand *what Mentor OS is and who owns what*; read the ADRs for
the *why*, and [[mentor-os-skill-model-canonical-vs-framework]] before touching the skill graph.

## What it does

Turns every learner's exercise attempts into a durable model of what they know, diagnoses *why* a skill
is weak (not just that it is), plans the smallest useful next action, and lets **Lucy** — a single,
persistent presence across the app — speak that state as an ongoing relationship instead of a stateless
chatbot reply. Dormant by default: with no skill-tagged content, Lucy is honestly "warming up" (D8).

## The governance boundary (memorize this)

| Actor | Role |
|-------|------|
| **Mentor OS** | the brain — owns mastery, diagnosis, planning, the event log. Computes ALL intelligence. |
| **Lucy** | the voice — reads Mentor OS *output* and presents it (presence, continuity, chat). Computes NONE. |
| **`learner_skill_state`** | a **rebuildable projection** of the immutable attempt stream, not a store of truth. |
| **`exercise_attempts`** | the immutable source of truth. Never rewritten; mastery is replayed from it (INV-B). |
| **Skill graph** | content-catalog data (Truth substrate, D4/D26) — never learner state. |

D4/D26/D34 (Lucy = voice, Mentor OS = brain) and north-star #1 (one learner model, no parallel store) are
the two invariants every other rule here exists to protect.

## The pipeline (each stage single-responsibility)

```
Attempt                  progress_repository.record_attempt        the immutable source of truth
        │
Mastery (single writer)  mastery_repository.apply_attempt_evidence  BKT × decay; p_known lives ONLY here (INV-A)
        │                mastery_repository.rebuild_and_persist     replay path — recovery/backfill (INV-B)
        │
Diagnosis                 diagnosis_service.diagnose                prerequisite-first (D13 ⭐) — WHY it's weak
        │
Planner                   planner_service.get_or_build_plan          today's ONE most useful action; cached/day
        │                                                            (INV-36); redirects a blocked skill to its
        │                                                            deepest unmet root, deduped, named
        │
Events (Observe log)      mentor_events.emit / recent                append-only; ambient/contextual/push modes
        │
Restraint Gate            restraint_gate.sanction                    silence-default; every PUSH must be earned
        │                                                            (flag OFF today — INV-51)
        │
Lucy delivery             mentor_delivery.get_presence                assembles presence from Mentor OS output only;
        │                                                            attaches an actionable lesson per focus item
        │
Presence API               GET /mentor/presence                       learner from JWT only, never a param (L2)
        │
Frontend                   lucy-host.tsx + lucy-launcher.tsx          one lead-driven card; clickable focus →
                                                                       /learn/lessons/{id}; ambient floating dot
```

## The skill graph (ADR 0018 Amendment 1 — two-level model)

A skill is a **transferable competency**, not a framework or a lesson action.

- **Canonical** skill — global (`skill_nodes.framework_id IS NULL`), identity = `slug` alone. Accumulates
  evidence from *any* framework, so mastery transfers by construction. **Extremely stable** (INV-SK1): a
  new framework contributes *evidence* to existing canonical skills almost always, never a new node.
- **Framework-specific** skill — local (`framework_id` set), for a competency that genuinely doesn't
  transfer; may point at its canonical parent via `canonical_skill_id` for grouping only (never a mastery
  conduit, INV-SK3).
- A capstone/review lesson is **evidence**, never a skill (INV-SK2).
- The prerequisite DAG (`skill_edges`) is canonical→canonical (INV-SK4, an authoring convention).

Reference taxonomy (`Building REST APIs with FastAPI`, 5 canonical skills):
`input-modeling → http-api-design → response-modeling → error-handling → rest-resource-design`.

## Non-negotiables

- **`p_known` has exactly one writer**: `mastery_repository` (`apply_attempt_evidence` incremental,
  `rebuild_and_persist` replay). AST-enforced by a contract test — no other module may assign it.
- **Replay ⟺ incremental** (INV-B): `rebuild_and_persist` folding the stored attempt stream must reproduce
  the same row an incremental write would. This is what makes the mastery backfill safe and idempotent.
- **An untagged exercise (`skill_id IS NULL`) updates no state** (D22) — never guess a skill onto it.
- **Diagnosis returns exactly one primary type** (INV-29), always prerequisite-first (D13) — a symptom
  skill is never surfaced ahead of the deepest unmet root that's actually blocking it.
- **The daily plan is cached per UTC day and stable within it** (INV-36) — no churn from re-computation.
- **Lucy never computes intelligence** — she renders `MentorPresence`, nothing more; a failed presence
  fetch is silent (ambient), never an error surface (a push must be *earned*, Article VII).
- **No proactive push ships without passing the Restraint Gate** — silence-default, feature-flagged OFF
  until a real producer exists and is validated (INV-50/51); safety-critical bypasses both flag and budget.
- **Canonical skills are added, not multiplied** (INV-SK1) — the whole point of the two-level model is
  cross-framework transfer; minting a new canonical node per framework defeats it.

## Where things live

- **Backend**: learning services (`mastery_service.py`, `assertion_service.py`,
  `diagnosis_service.py`, `planner_service.py`) and repositories (`mastery_repository.py`,
  `skill_repository.py`) live under `domains/learning/`. Mentor services (`mentor_events.py`,
  `restraint_gate.py`, `mentor_delivery.py`), the route `domains/mentor/api/mentor.py`
  (`GET /mentor/presence`), and Mentor OS event models live under `domains/mentor/`.
- **Frontend** (under `frontend/src/domains/mentor/`): `components/lucy-host.tsx` (the presence card, mounted on
  `/dashboard`), `components/lucy-compact-card.tsx` (compact card on `/learn`, `/practice`, `/progress`),
  `components/lucy-launcher.tsx` (app-wide floating presence indicator), `lib/lucy-presence-map.ts`
  (mentor state → expression), `api/mentor-service.ts` + `hooks/use-mentor-presence.ts`.
- **Onboarding a new curriculum**: `app/scripts/seed_rest_api_skills.py` is the reference seed to model a
  new one on — see the [onboarding runbook](../../ops/mentor-os-curriculum-onboarding.md).
- **Rollout**: `app/scripts/backfill_mastery_state.py` — idempotent, replay-only backfill of
  `learner_skill_state` from pre-tagging attempt history. Run once per DB after tagging a curriculum with
  existing learner history.
- **Tests**: `test_mastery_service.py`, `test_mastery_repository.py`, `test_mastery_backfill.py`,
  `test_assertion_service.py`, `test_diagnosis_service.py`, `test_planner_service.py`,
  `test_planner_prerequisite.py`, `test_skill_graph.py`, `test_skill_canonical.py`,
  `test_mentor_events.py`, `test_mentor_delivery.py`, `test_mentor_api.py`, `test_restraint_gate.py`,
  `test_mentor_playthrough.py` (the full-chain end-to-end proof).

## Deferred (by design, tracked in `docs/project-plan.md`)

- **Proactive push producers** (revision-due, inactivity, goal-achieved, weekly-summary, risk-detected) +
  flipping `PROACTIVE_ENABLED` — Phase B, gated by the Restraint Gate (already built, off).
- **LLM prose layer** — today Lucy's copy is deterministic text seeds; natural-language phrasing over them
  is a later step (ADR 0020).
- **Presence card on `/learn` and `/progress`** — the floating launcher already covers every page;
  the full card on those two surfaces is coordinated with the Learner-Experience redesign in flight.
- **Journey View** ("Lucy's view of me" — longitudinal interpretation, not a dashboard) — proposed,
  not yet built; needs a live, non-dormant path to render true numbers.
