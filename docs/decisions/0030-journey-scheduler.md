# ADR 0030 — Journey Schedule: a Mentor OS surface that adapts to observed behaviour

**Status:** **ACCEPTED — formally signed off by the owner, 2026-08-06.**
**Amendment 1 (2026-08-06):** naming lock-in — the observation is
`learning_capacity_service` / `LearningCapacity`; the internal engine name is
**Plan Projection**, not "Journey Scheduler". See *Amendment 1* below. Throughout the
body of this ADR, read "Journey Scheduler" as **Plan Projection**.
Sign-off note: *"Ye sirf ek feature ADR nahi raha, balki Learning Journey ka
foundational architecture ban gaya hai"* — ranked by the owner alongside Journey
Authority, Mentor OS and Mission Composer, as the layer that moves Praxis924 from an
*AI Learning Platform* to an *AI Learning Mentor*. v1 was rejected for peer-authority framing, v2 left tuning open; both are
closed here by five owner lock-ins (velocity window, confidence threshold, name,
horizon, JS-3 + canonical-consumer rule).
**Supersedes:** the Phase D "evidence viewer" rule *for the Learning Journey surface*
(it remains correct for Progress/Analytics).
**Related:** ADR 0020 (Lucy delivery), ADR 0024 (Observation/Recommendation engine),
ADR 0025 (Mission Composer), ADR 0026 (engine decides · evidence proves · Lucy speaks).

## Context — the gap, verified in code

Onboarding persists a learner-specific roadmap (`users.roadmap_data` =
`{_track_slug, weeks[…]}`) plus the learner's facts (goal, track, experience,
`weekly_commitment`, `target_timeline_weeks` — the latter marked *legacy*). It persists
**no dates**.

A scan of every learner-scoped table found exactly **one** genuinely future-dated
column: `review_schedules.next_review_date`. `learner_daily_plan.plan_date` is written
only for *today*, on the day. The mission is derived-on-read and never stored (ADR 0025
D1). Roadmap weeks are **ordinal** — "Week 01" is a label, and weeks advance by
completion, not by time.

So the roadmap answers *what to learn*; nothing answers *when*. That is why the Phase D
calendar could only render history.

**Also verified:** the behavioural signal needed to answer *when* is already recorded —
`lesson_progress.completed_at` (which days, how many), `lesson_time_spent.total_seconds`
(real effort per lesson), `user_sessions` (login days, active seconds),
`exercise_attempts.created_at`, and the `mentor_events` longitudinal log. **Nothing
measures pace or velocity today** — that is the new capability, and it is derivable
from facts already in the database.

## Decision

### D0 — Canonical consumer of Mentor OS pacing (owner lock-in)

> **Plan Projection is the canonical consumer of Mentor OS pacing decisions. All
> time-based learner experiences must consume this authority rather than deriving
> independent schedules.**

This ADR therefore governs far more than one page: Today's Mission, the Learning
Journey, Lucy's explanations, notifications, email reminders, widgets and any mobile
client all read **this** authority. A surface that computes its own "when" is a defect,
not a shortcut — the rule that closed the Journey Authority epic, applied to time.

### D1 — The Journey Schedule is a SURFACE of Mentor OS, not a new brain

> **The Journey Schedule is not an intelligence engine. It is a scheduling surface
> backed by Mentor OS.**

```
Onboarding ─→ Personalized Roadmap (WHAT to learn)
                        │
                        ▼
                   ┌─────────┐
                   │Mentor OS│  the brain — learner model, velocity, diagnosis
                   └────┬────┘
        ┌───────────────┼───────────────┬──────────────┐
        ▼               ▼               ▼              ▼
 Journey Schedule  Mission Composer  Reviews       Lucy
   (WHEN)            (WHAT today)    (what's fading) (explains WHY)
        └───────────────┴───────────────┴──────────────┘
                        ▼
                   UI surfaces
```

Division of authority, so no duplicate intelligence is ever built:

| Question | Owner |
|---|---|
| **Why** this recommendation | **Mentor OS** |
| **When** — which day | **Journey Schedule** (renders Mentor OS's pace decision) |
| **What today** | **Mission Composer** (unchanged, ADR 0025) |
| **How it is said** | **Lucy** (deterministic phrasing — ADR 0026, never invents) |

### D2 — Nothing is stored
Re-derived on every read. A stored schedule is wrong the moment the learner moves — a
learner who does five lessons in a day, or returns after two weeks, would own a false
calendar and a ledger of failures. Deriving makes the plan **shift silently with the
learner**. Only the study *preference* is persisted (D6).

### D3 — "Late" does not exist — enforced ARCHITECTURALLY, not by copy

| Tense | What renders | Source |
|---|---|---|
| **Past** | what actually HAPPENED | recorded facts (Phase D payload) |
| **Today** | today's Mission | ADR 0025, unchanged |
| **Future** | *Recommended* items + estimated effort | Journey Schedule projection |

**Invariant JS-1 — a past date never carries a recommendation.** Recommendations exist
only for today and forward; nothing was ever *assigned* to a past date, so nothing can
be missed. A learner returning on the 12th sees the same recommendation the 7th would
have shown, with no trace of the gap. No *missed*, *overdue*, or *behind schedule*
exists in the data model, so no copy change can reintroduce it.

### D4 — The Mission still owns TODAY
The schedule projects **beyond today only**. A projection must never override evidence,
and two planners for one day is the drift this arc exists to prevent (LJX-R1).
**Schedule = which day · Mission = how much that day.**

### D5 — Future items are a projection, never a promise
A future date renders the next roadmap items at the learner's current pace, plus reviews
genuinely due then, each with an **estimated effort** (`~20 min`, `~45 min`) so the
learner can actually plan. Effort estimates come from measured `lesson_time_spent` where
enough data exists, else the roadmap's own per-item estimate — and they are always
shown as approximate. **Only lessons and reviews project**; practice and challenge
selection is evidence-driven and cannot honestly be projected — those appear when the
day becomes today.

### D6 — **JS-2: the schedule adapts to observed behaviour** (the core of v2)

> **The Journey Schedule must adapt to observed learner behaviour. Onboarding
> preferences are only initial hints. Actual learning velocity and study patterns
> gradually become stronger signals than onboarding assumptions — while never producing
> deadlines or lateness.**

Mentor OS derives, from already-recorded facts:

- **Study rhythm** — which weekdays the learner actually studies (completions, sessions,
  attempts over a trailing window).
- **Velocity** — lessons genuinely completed per active week.
- **Effort** — real minutes per lesson (`lesson_time_spent`), not an assumed 20.

**Window (owner lock-in): 30 days, recency-weighted.** Fourteen days is too reactive —
a vacation, a festival or a release week destroys the pattern. Thirty days shows a real
habit, with the **last 7 days weighted highest**, so recent change still leads while
history provides stability.

Precedence, and it inverts over time:

1. **Cold start** → the onboarding preference (D7) is the hint.
2. **Warming up** → preference still leads; observed data accumulates.
3. **Confident** → **observed behaviour outranks the onboarding answer**, and the
   preference is never asked again.

**Confidence threshold (owner lock-in): >=3 active weeks AND >=6 completed lessons.**
Two weeks is still the experimenting phase; a habit only shows after three or four.
This is Mentor OS's own standard applied here — **strong claims require strong
evidence**. Below the threshold the scheduler follows the preference and says nothing it
cannot support (the `warming_up` stance, ADR 0020 D8).

**Adaptation has two failure modes, and both are ruled out explicitly:**
- A slowing learner must not silently receive less and less until the plan reads as *"the
  system gave up on me"* — density has a floor, and Lucy explains any reduction.
- A fast learner must not feel **punished for working hard** by an escalating demand.
  Acceleration is offered as an observation, never imposed as a quota.

### D6b — JS-3: recommendation stability (owner lock-in)

> **Recommendations must not change dramatically from one day to the next unless the
> learner's behaviour changed dramatically. Adaptive is not the same as unstable.**

Opening the app on Tuesday must never replace Monday's `Lesson 8 / Lesson 9 / Review`
with `Lesson 12 / Lesson 13`. Three mechanisms make this structural rather than
aspirational:

1. **Content is anchored to POSITION, not to dates.** Items are always the next
   unfinished lessons in roadmap order, so finishing one lesson shifts the sequence by
   exactly one — it can never leap.
2. **Pace is smoothed** by the 30-day recency-weighted window (D6): one burst day cannot
   double tomorrow's density.
3. **Rhythm changes are confidence-gated** (D6) and need sustained new behaviour, never
   a single off-pattern day.

**Testable invariant (pin it):** with no new evidence, one day passing shifts the plan
by exactly that day — the content and its order do not change. A single day of unusual
activity may move recommended density by at most one step.

### D6c — JS-4: every recommendation carries its reason (owner addition)

> **Explainability is not optional. Every recommended item must arrive with the reason
> it was recommended.**

Never a bare `Lesson 8`. Always the item plus its because-chain:

> **Recommended because** — this continues your current path · no review is due today ·
> it fits your usual 30-minute session

The reasons are **Mentor OS's**, emitted as structured facts (`reason_codes`), never
prose invented at the surface; Lucy turns them into human language (ADR 0026: engine
decides, evidence proves, Lucy speaks). This is the same contract the Mission already
honours — `because` is REQUIRED there too (ADR 0025 D3) — so the two surfaces explain
themselves in one vocabulary. No true reason to give ⇒ the item still renders, the
reason line stays silent (Article V); a fabricated reason is worse than none.

### D6d — JS-5: the scheduler also FEEDS Mentor OS (owner addition)

The scheduler is not only a consumer. The rhythm it works from — *"three weeks of
weekend-only study, never a Tuesday"* — is real knowledge about the learner and must
become visible, so Lucy can say: *"Weekends work much better for you — I'll keep
recommendations around that rhythm."*

**Architectural care, so this does not become a cycle:** the scheduler must NOT compute
knowledge and hand it back to the brain (that would be a second intelligence by the back
door, contradicting D1). Instead:

- **Rhythm and velocity are Mentor OS observations** — first-class, derived by the
  engine from recorded evidence, exactly like the observations of ADR 0024.
- The **scheduler consumes** them to place items on days; **Lucy consumes** the same
  observations to explain. Neither invents.
- Data flows one way: evidence → Mentor OS observation → {schedule, Lucy, mission}.

So the feedback the owner describes is real, and it arrives without any surface ever
becoming a source of truth.

### D6e — JS-6: the scheduler may change TIME, never CURRICULUM (owner addition)

> **Plan Projection may change time, but never curriculum.**

- **Journey Authority** changes *where the learner is*.
- **Mentor OS** changes *what is recommended*.
- **Plan Projection** only projects those recommendations onto *time*.

Consequence, and it is testable: two learners on the same roadmap at the same position
receive the **identical item sequence**, differing only in the dates and density that
sequence is spread across. A learner who studies Mon/Wed/Fri and one who studies
Sat/Sun both get `Lesson 4 → Lesson 5 → Checkpoint`. **If the sequences differ, the
scheduler has become a second planner** — the failure this ADR exists to prevent. That
regression test is mandatory (see S2).

### D6f — Deterministic recommendation priority (owner addition)

The ordering is an invariant, not an implementation detail hidden in code:

```
1. Due reviews          (time-sensitive — memory decays on a real date)
2. Current lesson       (the Journey Authority's position)
3. Checkpoint           (when the current week's lessons are done)
4. Next lesson          (roadmap sequence)
5. Further lessons      (same sequence, later days)
```

Two consequences the code must honour: **dates are advisory, the sequence is not** — if
velocity changes tomorrow, the *dates* move and the curriculum order does not; and
**every projected item references a real object** (a lesson, a review schedule, a roadmap
checkpoint). No synthetic activities, no generated task ids, nothing the learner cannot
actually open.

### D7 — Pace starts from a PREFERENCE, then behaviour takes over
Onboarding gains one optional question — a *preference*, not a commitment:

> **How do you prefer to learn?** ○ Flexible (default) ○ Weekdays ○ Weekends ○ Choose days

Stored as `users.study_preference` (+ explicit days for "Choose days") — the ADR's only
new persisted field. Missing/unanswered ⇒ **Flexible**, silently. **Onboarding is never
reopened to ask again** (JS-2 makes it unnecessary — behaviour answers it better).

### D8 — Lucy explains the WHY, deterministically
The schedule shows *when*; Lucy says *why this, this day* — from the same Mentor OS
signals, never invented (ADR 0026):

> *"I've kept this day light — you studied two days straight last week."*
> *"You've been consistently faster than your original pace, so I've moved the next
> lessons closer."*

Lucy states only what Mentor OS actually observed (D8 promise-safety). No signal ⇒
silence, never filler.

### D8b — Projection horizon: 7 days (owner lock-in)
The plan projects **7 days forward**. Nobody realistically reads a detailed two-week
plan, and the Mission re-derives daily anyway. The layering is:
**Today -> Mission · Next 7 days -> recommended journey · Beyond -> Roadmap.**

### D9 — No deadline in v1
`target_timeline_weeks` stays unused. A deadline manufactures lateness, which D3
forbids. Any horizon shown must be informational ("at this pace, around March"), never
a constraint or a countdown.

### D10 — Naming: "Your Plan" (owner lock-in)
"Calendar" reads as Google Calendar — an appointment tool; "Upcoming Journey" is
abstract. The learner-facing section is **"Your Plan"** — it speaks directly to the
learner. **Plan Projection** is the internal engine name (Amendment 1) — the same
internal/external split as Mentor OS / Lucy (LJX-R5).

### D11 — Journey and Progress stay separate
Journey = recommendations (forward). Progress = analytics (backward: mastery, history,
readiness). The Phase D marker view belongs to Progress eventually. **Do not mix them** —
one question per surface.

## Consequences

**Good.** One brain feeds Schedule, Mission, Reviews and Lucy, so they cannot disagree
about *when* (one authority, many consumers). The learner is never behind. The plan
tracks reality instead of an onboarding answer given weeks ago — the difference between
a mentor and a form. Every input is already recorded; nothing new is invented.

**Costs, stated plainly:**
- A projection changes as the learner moves; someone reading it as a commitment will be
  surprised. Mitigation: it always reads *Recommended*, and Lucy narrates any shift.
- Velocity is a derived belief and can be wrong (a holiday looks like a slowdown).
  Mitigation: confidence gating (D6), a density floor, and Lucy's explanation making the
  reasoning inspectable rather than mysterious.
- Deriving on read costs a query per view. Correctness beats a cache that goes stale the
  moment a lesson is finished.
- Onboarding gains one optional question. Justified once; never repeated.

## What this does NOT do

No stored schedule · no deadlines · no *missed*/*overdue*/*behind* in data or copy · no
change to how today's Mission is derived · **no second brain** — the scheduler owns no
intelligence · no invented practice/challenge on future dates · no mixing of Journey
(forward) with Progress (backward).

## Amendment 1 addenda (2026-08-06)

**`policy_version` metadata updated** — `journey-scheduler-v1` → `plan-projection-v1`.
Metadata identifier updated to reflect the renamed projection policy. **No behavioural
change**: the projection itself, the API shape, the item fields and the algorithm
constants are untouched (verified by diff — the rename commit is `R100`, byte-identical,
and the follow-up diff touches no tuning constant). A version string that names a module
which no longer exists would misreport which policy produced the output.

**Rename provenance** — the rename originated inside another workstream and was later
audited independently: `R100` on both files, the JS-6 regression test survived intact,
no endpoint/payload/algorithm change beyond the metadata string above. It landed folded
into an unrelated authoring commit; **history is deliberately not rewritten** (the risk
of rewriting shared history far exceeds the value of a tidier log). Recorded here
instead, which is what a bisecting developer will actually read.

**JS-7 — Lucy translates reason codes, she never interprets them.** (Owner rule.)
Given `CURRENT_LESSON` + `MATCHES_LEARNER_RHYTHM`, Lucy may say *"this continues your
current lesson and fits the rhythm you've settled into."* She may **never** add
*"you'll probably enjoy this"*, *"you're motivated today"* or *"you seem excited"* —
those are observations Mentor OS never made, and a mentor who invents inner states is
exactly the trust failure this architecture exists to prevent. A code with no phrasing
falls silent; it is never improvised around.

**JS-8 — Lucy preserves the engine's order.** The order Plan Projection emits IS the
priority (a due review outranks a rhythm note). Re-sorting clauses for smoother prose
would silently re-rank the reasons, so the translation maps in emitted order and never
sorts.

**JS-9 — explanation strength must match evidence strength.** Three tiers, and the hedge
lives INSIDE each phrase rather than in the arrangement — grouping clauses by strength
would itself be the reordering JS-8 forbids:

| Tier | Codes | Lucy may say | Lucy may NOT say |
|---|---|---|---|
| `fact` | CURRENT_LESSON · CURRENT_PATH · NEXT_IN_SEQUENCE · REVIEW_DUE · CHECKPOINT_AFTER_LESSONS | "This continues your current lesson." | — |
| `observation` | MATCHES_LEARNER_RHYTHM | "It **also seems to** match the rhythm you've settled into." | "This is the best time for you." (the engine measured a pattern, not an optimum) |
| `preference` | USING_STATED_PREFERENCE | "I'm following the study preference **you chose**." | "I know you prefer…" |

Enforced by the same guard that checks JS-7: observation phrases must contain a hedge,
non-fact phrases must contain no absolute ("best/perfect/ideal/optimal/always"), and
preference phrases must attribute the choice to the learner.

## Owner lock-ins (2026-08-06) — all four tuning questions closed

| # | Decision |
|---|---|
| 1 | **Velocity window = 30 days**, last 7 days weighted highest (D6) |
| 2 | **Confidence = >=3 active weeks AND >=6 completed lessons** (D6) |
| 3 | **Section name = "Your Plan"** (D10) |
| 4 | **Horizon = 7 days** (D8b) |
| 5 | **JS-3 stability invariant** (D6b) + **canonical-consumer rule** (D0) |

## Amendment 1 (2026-08-06) — naming lock-in, taken at the last cheap moment

Two names were closed the day S1 shipped, on the owner's reasoning that *"ab har naya naam
2–3 saal project me rahega"* — so lock them before the consumers exist.

**It was very nearly too late.** The decision was taken while `observe()` had zero callers;
S2 landed from a parallel session minutes later, so the rename ended up touching S2 as well
(one import, one module, one test file — still cheap). Had it waited until S3 and S4, it
would have reached Lucy's contract and the frontend too. The general rule this is evidence
for: **a name is free to change only until something consumes it, and that window closes
without warning.**

| Was | Is | Why |
|---|---|---|
| `velocity_service` · `Velocity` | **`learning_capacity_service` · `LearningCapacity`** | The observation will grow past pace: fatigue, consistency, confidence and difficulty are the expected next signals (owner, 2026-08-06). "Velocity" would have forced either a later rename across every consumer, or a second module beside it — which is the split brain D1 forbids. Capacity is the umbrella the signals join. |
| "Journey Scheduler" (internal) | **Plan Projection** (`plan_projection`) | *It does not build a schedule.* It projects Mentor OS's recommendation onto days. "Scheduler" names an authority this module must never hold, and D1 had to spend a paragraph denying what its own name implied. |

**This resolves the D1/D10 contradiction.** D10 called *Journey Scheduler* the "internal
engine name" while D1 states it is not an engine — an invitation for a future contributor
to put intelligence there. `plan_projection` states the constraint in the name: a
projection has nothing to compute. `journey_projection` was rejected to avoid reading as a
sibling of [`journey_authority`](../../backend/app/services/journey_authority.py), which
answers a different question (*which act next*, not *which day*).

**External naming is untouched** — the learner-facing section stays **"Your Plan"** (D10),
and that name is now *closer* to the internal one, not further from it.

## Implementation slices (owner-ordered)

- **S1 — Mentor OS learning capacity** ✅ **SHIPPED 2026-08-06** (`c094afd`, renamed by
  Amendment 1): study rhythm, pace and real effort as first-class observations, with the
  30-day weighted window and the confidence gate. 7 pinned tests including the JS-3
  stability invariant, the cold-start stance, and the no-lateness structural check.
  Live at [`learning_capacity_service.py`](../../backend/app/services/learning_capacity_service.py).
- **S2 — `GET /learner/schedule`** ✅ **SHIPPED 2026-08-06** (`033c031`, module renamed by
  Amendment 1 to [`plan_projection.py`](../../backend/app/services/plan_projection.py)):
  the 7-day projection — position-anchored
  items, due reviews, estimated effort, `reason_codes` per item (JS-4); past dates carry
  no recommendations (JS-1); the priority order of D6f; **and the mandatory JS-6
  regression test — two learners, same roadmap, different rhythms, identical sequence.**
- **S3 — Lucy's explanation** (owner moved this AHEAD of the UI): *"schedule bina
  explanation ke mechanical lagega."* The why-line ships with the data, not after it.
- **S4 — "Your Plan"** (frontend): the section takes over the Learning Journey's
  forward-looking role; three tenses; selecting a day drives the panel.
- **S5 — Notifications / email / widgets**: later, and as consumers of D0 only.

## Governance after this ADR freezes (owner rule)

No new feature is added to the Learning Journey directly. Every proposal must first be
classified — is this a concern of **Roadmap · Mission · Plan Projection · Mentor OS ·
Lucy**? The answer names its owner, and the feature is built there. Making that
classification mandatory is what stops the architecture from drifting later.

Every slice ships through the local-first gate: local Docker rebuild -> screenshots at
`127.0.0.1:3000` -> owner approval -> push -> CI/CD -> production verification.
