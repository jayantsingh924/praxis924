# ADR 0030 — Journey Scheduler: a recommendation engine, never a deadline engine

**Status:** Proposed (owner-designed 2026-08-06; awaiting sign-off before code)
**Supersedes:** the Phase D "evidence viewer" rule *for the Learning Journey surface*
(it remains correct for Progress/Analytics).
**Related:** ADR 0025 (Mission Composer), ADR 0024 (Observation/Recommendation engine),
LJX charter, `docs/plans/ljx-phase-d2-journey-schedule-brief.md`.

## Context — the gap, verified in code

Onboarding persists a **learner-specific roadmap** (`users.roadmap_data` =
`{_track_slug, weeks[{title, subtitle, status, tasks[]}]}`) plus the learner's facts
(goal, track, experience, `weekly_commitment`, `target_timeline_weeks` — the latter
marked *legacy* on the model). It persists **no dates**.

A full scan of learner-scoped tables found exactly **one** genuinely future-dated
column: `review_schedules.next_review_date`. `learner_daily_plan.plan_date` is written
only for *today*, on the day. The mission is deliberately derived-on-read and never
stored (ADR 0025 D1).

So the roadmap answers *what to learn*; **nothing answers *when***. Weeks advance by
completion, not by time — "Week 01" is a label, not a calendar week. That is why the
Phase D calendar could only render history: no authority produced a forward plan.

## Decision

Introduce the **Journey Scheduler** — a deterministic, **derived-on-read** authority
that answers: *"what should I learn next, given who I am and how I've progressed?"*

```
Personalized Roadmap   (what to learn — sequence)
Learner pace           (study-day preference + commitment)
Current position       (current lesson, completed lessons)
Review schedule        (real future-dated facts)
Today's date
            │
            ▼
   Journey Scheduler      ← THE authority for "which day"
   (derived every request; NOTHING stored)
            │
 ┌──────────┼──────────┬─────────┐
 ▼          ▼          ▼         ▼
Calendar  Mission    Lucy    Dashboard
```

### D1 — It is a RECOMMENDATION engine, not a calendar engine
Its output is always *"Recommended"*, never *"due"*, never a deadline. The calendar is
one visualization of it — not its owner.

### D2 — Nothing is stored
The schedule is re-derived on every read. Storing it is the defect: a learner who does
five lessons in one day, or returns after a week, instantly owns a wrong calendar and a
ledger of things they "failed" to do. Deriving means the plan **shifts silently with the
learner**. (The only new persisted state is the study-day *preference* — see D6.)

### D3 — "Late" does not exist — enforced ARCHITECTURALLY, not by copy
No *missed*, *overdue*, or *behind schedule*, anywhere. This is guaranteed by the
tense split, so it cannot be reintroduced by a careless string:

| Tense | What renders | Source |
|---|---|---|
| **Past** | what actually HAPPENED (completions, reviews done, milestones) | recorded facts (the Phase D calendar payload) |
| **Today** | today's Mission | ADR 0025 — unchanged |
| **Future** | *Recommended* items | Journey Scheduler projection |

**Invariant JS-1: a past date never carries a recommendation.** Recommendations exist
only for today and forward. Nothing was ever "assigned" to a past date, therefore
nothing can be missed. A learner returning on 12 Aug sees *"Recommended today:
Lesson 5"* — the same content the 7th would have shown, with no trace of the gap.

### D4 — The Mission still owns TODAY
The scheduler projects **beyond today only**. For today, the Mission remains the single
authority, derived from evidence at day start (ADR 0025 D1, LJX-R1 "one planner"). A
projection must never override real evidence, and two planners for one day is exactly
the drift this arc exists to prevent.

**Division of labour:** the Scheduler decides **which day**; the Mission decides
**how much on that day** (its budget band already does this).

### D5 — Future items are a projection, never a promise
A future date renders the next roadmap items at the learner's pace, plus reviews that
genuinely fall due then. It is labelled as a recommendation because the real mission
for that day will be re-derived from evidence when the day arrives (D8 promise-safety).
Only lessons and reviews project; **practice and challenge selection is evidence-driven
and cannot honestly be projected** — those appear when the day becomes today.

### D6 — Pace comes from a PREFERENCE, not only an hours band
`weekly_commitment` alone ("4–6 hrs/week") is too weak to place work on days. Onboarding
gains one question — a *preference*, not a commitment:

> **How do you prefer to learn?** ○ Weekdays ○ Weekends ○ Flexible ○ Choose days

This is the ADR's only new stored field (`users.study_preference`, plus explicit days
when "Choose days"). Absent or unanswered ⇒ **Flexible** (every day is a candidate) —
a missing preference must never block the scheduler, and must never be guessed loudly.

### D7 — No deadline in v1
`target_timeline_weeks` is legacy and stays unused by the scheduler. A deadline
manufactures lateness, which D3 forbids. If a horizon is ever surfaced it must be
informational only ("at this pace, around March"), never a constraint, never a
countdown.

## Consequences

**Good:** one authority feeds Calendar, Mission, Lucy and Dashboard, so they cannot
disagree about "when" (the one-authority principle). The learner is never behind. The
calendar becomes navigation instead of analytics. The projection is honest — it derives
from facts the learner themselves gave us.

**Costs, stated plainly:**
- A projection changes as the learner moves. Someone who reads it as a commitment may
  be surprised when tomorrow's suggestion differs. Mitigation: it always reads
  *Recommended*, never *scheduled*.
- Deriving on read costs a query per calendar view. Acceptable: it is roadmap order +
  progress + reviews, all indexed, and correctness beats a cache that goes stale the
  moment a learner finishes a lesson.
- Onboarding gains a question. Justified: without it the scheduler guesses which days
  the learner is even available, and a wrong guess is what makes calendars feel dumb.

## What this does NOT do

No stored schedule · no deadlines · no "missed"/"overdue"/"behind" in data or copy ·
no change to how today's Mission is derived · no new planner (the Scheduler feeds the
Mission's surface, it does not replace it) · no invented practice/challenge on future
dates.

## Open for sign-off

1. **Q1 — Onboarding question wording + option set** as in D6 — approve?
2. **Q2 — Existing learners** (no preference recorded): default to Flexible silently,
   or ask once on next visit? Recommendation: default silently; ask only if they open
   the calendar's settings.
3. **Q3 — Calendar naming:** does "Your Rhythm" become **"Journey Calendar"** now that
   it is navigation rather than history?
4. **Q4 — Progress page:** the pure-history view (Phase D's markers) still belongs
   there eventually. Keep both (Journey = navigation, Progress = analytics), or move
   history entirely to Progress later?
