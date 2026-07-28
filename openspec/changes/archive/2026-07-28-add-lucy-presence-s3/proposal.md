# Lucy Everywhere — Sprint 3: the Mentor Dashboard

## Why

Sprints 1–2 put Lucy at the entry journey and inside the learning loop. But the dashboard —
the first thing a returning learner sees — still leads with generic stats. The owner's
Sprint 3 objective: **make the dashboard a Mentor Dashboard**, judged by a new test:

> **The Dashboard Test:** if the learner looks ONLY at the dashboard and opens nothing
> else, do they instantly know what to do today? Yes = Sprint 3 succeeded.

Everything here composes from primitives that already ship: the deterministic daily plan
(`planner_service.get_or_build_plan`, INV-36 day-stable), presence delivery
(`mentor_delivery.get_presence` with lesson + challenge attachments), StateViews, the
append-only learner-event log, and the **ratified D-4 readiness formula**. Zero LLM calls
(fork F1/F5); Lucy presents what Mentor OS already knows — nothing else.

## What changes

1. **Daily Plan becomes Lucy's home on the dashboard (⭐⭐⭐⭐⭐).** The presence card is
   elevated to the dashboard hero: a deterministic time-of-day greeting ("Good morning.
   Here's today's plan."), the full plan (each item: skill, why, est minutes, direct
   action link — challenge-first where the diagnosis prescribes practice, lesson-first
   where it prescribes learning), and the continuity thread. **No separate /plan page**
   (deletion-first): the Dashboard Test demands the plan live here, so a second page would
   only dilute it.
2. **Progress narrative (⭐⭐⭐⭐).** Alongside percentages, Lucy states this week's
   evidence facts in prose: where the learner put real evidence this week, and which
   touched skill still needs evidence — derived from the last-7-day attempt record +
   current StateViews. No invented deltas: the narrative claims activity and standing,
   never a trend the engine didn't measure.
3. **Technology readiness (⭐⭐⭐⭐, fork F3, policy D-4).** One card:
   "Python readiness: 68% — based on 5 measured skills." Formula is the ratified D-4:
   weighted rung score (mastery 1.0 / firm 0.75 / soft 0.4 / silent 0) × retrievability,
   provisional capped at firm weight, **recomputed only when a constituent rung changes**
   (fingerprint cache) so the number never jitters. Technology-scoped only — **no overall
   readiness number**, and honest absence (no card) below a minimum of measured skills.
4. **Weekly digest (⭐⭐⭐, fork F5).** Deterministic last-7-day aggregates (attempts,
   correct rate, challenges passed, skills practiced) rendered as one compact Lucy card.
   LLM prose comes later, if ever.

One new read-only endpoint (`GET /mentor/home`) carries narrative facts + readiness +
digest with TP-8 snapshot fields; the plan continues to arrive via `/mentor/presence`.

## Impact

- Affected specs: `lucy-presence` (ADDED requirements)
- Affected code: `backend/app/services/mentor_delivery.py` (or a sibling read-only
  composer), `backend/app/api/v1/mentor.py`, one new cache table (`learner_readiness`,
  create_all), `frontend/src/app/(dashboard)/dashboard/page.tsx`,
  `frontend/src/components/lucy-presence.tsx`, `frontend/src/lib/lucy-voice.ts`,
  `frontend/src/services/mentor-service.ts`
- Non-goals: dashboard navigation redesign + mentor timeline (Sprint 4), push/email
  digest (INV-51 keeps push OFF), any second LLM evaluation (Article III), Guided
  Practice action mapping (parked), overall/interview readiness surfaces beyond the
  technology card.
