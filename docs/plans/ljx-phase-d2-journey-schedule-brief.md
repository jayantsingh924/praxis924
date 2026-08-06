# LJX Phase D2 — Journey Schedule: direction correction (2026-08-06)

> **No code before owner review.** Owner ruling: *"Stop treating the calendar as a
> progress visualization. We are building a Learning Journey, not an activity history.
> The calendar must become the primary navigation model for the learner. Selecting any
> date should answer one question: **what should I learn on this day?**"*
>
> This is a **direction correction**, not polish. Phase D shipped an evidence viewer;
> the product needs a **timeline navigator**.

## 0. First, the rule that has to be retired explicitly

Phase D's binding ruling (2026-08-06, hours earlier) was: *"the calendar is an EVIDENCE
VIEWER, not an action surface. Selecting a day may show a small fact popover, but it
must never duplicate the actions Today's Mission owns."* The new direction **inverts**
it — the calendar must now surface the day's work and act as navigation. Both rules
cannot stand. Recording the inversion here so no future session implements the old one
from the Phase D brief. **The evidence-viewer rule is superseded for the Learning
Journey surface**; it remains the right rule for a Progress/Analytics surface.

## 1. Discovery — what the system actually knows about a FUTURE day

Verified in code, not assumed:

| Data | Forward-dated? | Notes |
|---|---|---|
| `roadmap_data` weeks | **NO** | Ordinal only — `Week 01/02/03` with `completed/active/locked`. A *sequence*, never dates. |
| `learner_daily_plan` (Spec 5) | **NO** | `get_or_build_plan` writes `plan_date == today`, lazily, on the day. Never precomputed. |
| Mission (`/mentor/mission`) | **NO — by design** | ADR 0025 D1/D10: derived on read, day-pinned, deliberately no stored table. Tomorrow's mission is a function of tomorrow's evidence. |
| `ReviewSchedule.next_review_date` | **YES** | The ONLY genuinely future-dated learner fact in the system. |
| `weekly_commitment`, `target_timeline_weeks` | inputs | The learner's own stated pace + horizon — recorded facts we may derive from. |

**Headline finding: "18 August ka plan" does not exist anywhere.** Rendering lessons on
a future date requires a NEW authority that maps the ordered roadmap onto calendar days.
Faking it would violate the rules this arc has enforced all along (LJX-R2 "truth over
pretty", Article V, D8 promise-safety, *"outcome invent mat karna"*).

There is, however, an **honest** version: a schedule **derived** from facts the learner
themselves gave us — their commitment band and their position in the ordered roadmap.

## 2. Proposal — the Journey Schedule (one authority, many consumers)

A new deterministic, **derived-on-read** authority: `GET /learner/schedule?from=&to=`.
It answers, per date: *what is planned, what is due, what happened.*

```
Ordered roadmap (sequence)  +  weekly_commitment (pace)  +  position (where they are)
                    │
                    ▼
        Journey Schedule  ← THE authority for "which day"
        (derived on read; never stored; re-derives as the learner moves)
                    │
        ┌───────────┼───────────────┐
        ▼           ▼               ▼
   Calendar    Selected-day     (future: notifications,
  (navigator)     panel          weekly digest)
```

**Per-date payload (all three tenses, honestly separated):**

- **Past date** → what was RECORDED that day (completions, reviews done, milestones).
  Facts, exactly as Phase D already returns.
- **Today** → the Mission, unchanged. The mission stays the single authority for
  "what now" (LJX-R1); the calendar *routes* to it, never re-derives it.
- **Future date** → **planned** lessons (from the roadmap sequence + pace) and **due**
  reviews (real scheduled facts). Labelled as a **plan/projection**, never a promise —
  because ADR 0025 D1 means the actual mission for that day will be re-derived from
  evidence when it arrives.

**Why derived, never stored:** if we persist "Lesson 4 on 18 Aug", every learner who
moves faster or slower instantly has a wrong calendar and a ledger of things they
"failed" to do. Re-deriving keeps the plan true and keeps the mission evidence-driven —
the moat. The projection shifts with the learner instead of judging them.

## 3. Page architecture after the correction

```
Learning Journey
  Today's Mission          (unchanged — the act's one home)
  Journey Calendar         ← interactive navigator, EXPANDED by default
  Selected Day Plan        ← changes with the selected date; "Today" is the default
  Roadmap                  ← the long-term overview, below
```

The roadmap stops being the primary navigation (31 weeks of scrolling answers nobody's
question) and becomes the overview; the calendar answers *"agle Tuesday kya hai?"*.

## 4. Open questions — owner rulings needed before code

- **Q1 — Pace source.** Derive the future plan from `weekly_commitment` + roadmap order
  (e.g. 4–6 hrs ⇒ ~3 study days/week, next lessons in sequence)? Or ask the learner for
  explicit study days (Mon/Wed/Fri) once, and schedule against those? The second is
  more accurate and more honest; it costs one onboarding question.
- **Q2 — "Missed work".** You asked past days to show *missed* work. That collides with
  a standing law (P1: skipping is a signal, never a guilt moment; completion rate is
  never a KPI). Options: (a) show only what HAPPENED, and let the plan re-derive
  silently — no "missed" concept at all; (b) show "planned, not done" neutrally with no
  penalty language; (c) full missed-tracking. My recommendation is (a) or (b) — a
  learning calendar that accuses the learner is the one thing this product has
  consistently refused to build.
- **Q3 — Scope of "the day's plan".** Future days show *lessons + reviews* only, or the
  full mission shape (lesson + practice + challenge)? Practice/challenge selection is
  evidence-driven and genuinely cannot be projected — I recommend lessons + reviews.
- **Q4 — Calendar default state.** Expanded (it is now navigation) — confirm? And does
  the "Your Rhythm" name survive, or does it become "Journey Calendar"?

## 5. Slices (after review)

- **D2-1** — `GET /learner/schedule` derivation + pinned tests (past = recorded facts,
  today = mission passthrough, future = projection labelled as such, re-derivation
  after the learner moves ahead/behind).
- **D2-2** — Calendar becomes the navigator (expanded, date selection drives state).
- **D2-3** — Selected-day panel (three tenses, one component).
- **D2-4** — Roadmap demoted to overview; local Docker verification + screenshots →
  owner approval → push (per the local-first deployment gate).

Acceptance: selecting any date answers *"what should I learn on this day?"* in one
glance, and nothing on a future date is stated as a promise the engine is not bound to.
