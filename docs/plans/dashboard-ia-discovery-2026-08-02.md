# Dashboard IA — Discovery + Runtime (archived at freeze)

**Status:** 🧊 **Superseded by freeze** 2026-08-03 — contract
[`dashboard-ia-contract.md`](dashboard-ia-contract.md), tag `dashboard-ia`,
[ADR 0029](../decisions/0029-dashboard-ia-freeze-lessons-learned.md). Kept as the runtime
evidence trail (F1–F5); do not treat §1 layout inventory as current UI.
Every claim below was grounded in source or in a runtime probe against the running stack,
never in a reading of the audit.

Run as a **new initiative** per the owner's process:
`Discovery → Runtime → Contract → Implementation → Acceptance → Freeze`.

The prior audits called this *"5–6 competing voices, no what-first"* and filed it as **UX/IA**.
That classification is wrong, and the correction is the point of this document.

---

## 1. What the dashboard actually renders, in order

From `app/(dashboard)/dashboard/page.tsx` (694 lines):

| # | Surface | Speaks about "what next"? | Consults the Journey Authority? |
|---|---|---|---|
| 1 | `<LucyHost />` | **Yes — renders its own CTA button** | ❌ no |
| 2 | `<LucyMentorHome />` | Yes — week narrative, readiness, digest | ❌ no |
| 3 | `<LucyLearningMap />` | Implicitly — per-skill model | ❌ no |
| 4 | `<LucyTimeline recent={3} />` | Implicitly — recent activity | ❌ no |
| 5 | **Continue-your-track card** | **Yes — the canonical act** | ✅ **yes, the only one** |
| 6 | Library / Records / Social | Browsing surfaces | n/a |

Verified by search: `next_action`, `journeyService`, `isPrimary` and `data-journey-*` appear
in **none** of surfaces 1–4. The one authoritative answer renders **fifth on the page**,
below four surfaces that each imply an answer of their own.

## 2. The mechanism, precisely

`lucy-host.tsx` branches on `useMentorPresence("dashboard")` → `GET /mentor/presence`:

- `presence.warming_up === true` → renders `LUCY_HOST.warmingLine` (*"Let's gather some
  evidence."*) **plus a CTA button** that navigates to `/learn/{track}`.
- otherwise, if `presence.today_focus` is non-empty → renders a plan list, each item a button
  navigating via `primaryPath(it)`.

Either branch produces a **navigational primary action derived from presence and skills** —
not from the Authority.

## 3. Runtime evidence

Probed against the running stack, three seeded learners:

| Learner | Journey Authority act | `warming_up` | `today_focus` |
|---|---|---|---|
| `walk-new` | `read_lesson` | **true** | 0 |
| `walk-python` | `read_lesson` | **true** | 0 |
| `walk-fastapi` | **`finish_reading`** | **true** | 0 |

Read the last row carefully. `walk-fastapi` is **part-way through a lesson** — the Authority
names the exact rung — while the top of their dashboard says *"Let's gather some evidence"*
and offers to send them to the library.

The page's first voice contradicts its authoritative one, for every learner tested, in the
most common state.

## 4. The correct classification: this is an ARCHITECTURE finding

The frozen Journey Authority contract carries two owner rulings:

> *"Every surface may decide how to render the act, but no surface may decide the act."*
>
> *"Every valid Journey Authority act must have exactly one primary rendering."*

`LucyHost`'s CTA **decides an act** (go to the library / go to this skill) without consulting
the Authority, and it renders **above** the Authority's own primary. So on every dashboard
load there are **two primary actions**, and they disagree.

That is a contract violation, not a decluttering job. Filing it as UX/IA is what let it sit
through the whole Foundation arc: a "too many cards" complaint reads as taste, and taste can
always wait. **"Two surfaces decide the next act" is exactly the defect the Journey Authority
was built to eliminate** — the dashboard is simply where it survived.

Consequence for the phase: Dashboard IA is not primarily a layout exercise. Its first job is
to make the dashboard obey the invariant the project already froze.

## 5. Open questions for the contract step

Recorded, not answered — these are product decisions, and answering them by implementation is
how a contract gets written by accident.

1. **Does `LucyHost` keep a CTA at all?** The honest options are: (a) it greets and says
   nothing actionable; (b) it renders the Authority's act, making it the single primary and
   deleting the Continue card's duplicate; (c) it keeps a CTA but a demonstrably quiet one
   under the D4 rule. These are not equivalent — (b) changes what the page's centre of gravity
   is.
2. **What is `warming_up` FOR, now?** It reports the mentor's *evidence* confidence. The
   Authority reports *journey* certainty. Both are legitimate and they are different
   questions — but only one may drive a button.
3. **`today_focus` vs the act.** When focus items exist, are they alternatives (quiet, per D4)
   or a different category of thing entirely (practice suggestions, not journey position)?
4. **Ordering.** If the Authority's act is the page's answer to *"what do I do today"*, it
   cannot render fifth. What moves — the card up, or the narrative surfaces down?

## 5a. Owner rulings (2026-08-02) — three of the four questions are now answered

Recorded here in Discovery because they are *rulings*, not findings, and the contract step
must inherit them rather than re-derive them.

**The contract sentence, verbatim:**

> **Dashboard never decides learner intent. Dashboard only arranges and presents the current
> learner state.**

Dashboard's job: hierarchy, layout, grouping, emphasis.
Dashboard's non-job: creating a next action, deciding the journey, offering an alternate CTA.

**R1 — Lucy's two roles are separated.** Lucy Voice *observes, explains, celebrates,
encourages*. The Journey Authority says *do this next*. These never conflict because they
answer different questions:

> Lucy: *"Great job finishing HTTP Basics."*
> Authority: *"Take the Quick Check."*

**R2 — `LucyHost`'s CTA is removed.** Lucy may still sit at the top and may still narrate the
position (*"You're halfway through HTTP API Design"*), but the `Continue` button belongs to
the Journey Authority. **Lucy is that button's voice layer, never its owner.**

**R3 — `warming_up` is a PRESENTATION state, never a decision state.** It may shape greeting
style, tone and animation. It may not produce a CTA. This is the cleanest statement of the
whole defect: evidence-confidence was being used as journey-certainty, and the two are
different questions that happen to both feel like "how much do we know about you".

**R4 — the hierarchy is ruled (rewritten 2026-08-02 — must stay consistent with R5):**

```
1. Today's Journey
   (Journey Authority consumer)

2. Lucy
   (Explanation, encouragement, context — never a competing CTA)

3. Today's Progress
   (Today's completion, streak, daily momentum)

4. Mentor Observations
   (Evidence-backed observations only)

5. Recent Activity
   (Optional history, never a primary action)
```

**Explicitly removed from the Dashboard hierarchy (do not re-add):**

- ❌ Learning Map
- ❌ Week cards
- ❌ Curriculum hierarchy
- ❌ Path explorer
- ❌ Roadmap preview

**R4 invariant — reinforce R5, prevent hierarchy drift:**

> **Every Dashboard section must answer something about *today*. If it primarily answers
> *what exists in the curriculum*, it belongs to Roadmap, not Dashboard.**

Lucy may be visually near the top; what moves is the *authority*, not necessarily the pixels.
A hierarchy entry is not permission to reintroduce a removed class of content — if R4 and R5
ever disagree, **R5 wins**, and R4 must be rewritten again rather than "interpreted around."

### Question 5 (owner) — the one that makes this enforceable

> **Which dashboard components are allowed to emit a primary CTA?**

Expected answer: **exactly one — the Journey Authority consumer.** Everything else is
secondary, informational, celebratory or navigational.

This question is worth more than the other four combined, because it converts a taste
judgement (*"too many voices"*) into a rule a test can enforce: count the primary CTAs, assert
it is one, assert it is the Authority's. The D4 rule already gives the rendering half —
*the control matching the act renders primary, every other control renders quiet and stays
clickable* — this names who is allowed to be in the running at all.

## 5b. Owner rulings, round 2 (2026-08-02) — the temporal/structural split

Ruled after seeing the first runtime inventory. This is the phase's biggest product
decision, and it dissolves the duplication question rather than answering it.

**The principle, verbatim — goes into the contract:**

> **Dashboard is temporal. Roadmap is structural.**

Temporal = *today*. Structural = *curriculum*. Two different questions, two different pages:

| Page | Question it answers | Owns |
|---|---|---|
| **Dashboard** | *"Abhi mujhe kya karna chahiye?"* | Today's Journey (the act), Lucy, streak, today's progress, resume, mentor observations |
| **Roadmap** | *"Main kya seekh raha hoon?"* | Overall progress, weeks, paths, lessons, locked/completed, timeline, estimated duration — the curriculum explorer, almost IDE-like (filters, search, collapse/expand, jump, practice/review markers) |

**The sorting filter, verbatim — added as audit question 6:**

> **Can this information change my next action today?**
> YES → Dashboard. NO (it's curriculum context) → Roadmap.

**R5 — Dashboard must NOT contain:** the full roadmap, week cards, lesson hierarchy,
Learning Map, path explorer, or a curriculum explorer / roadmap preview. The runtime
inventory found the dashboard currently duplicating what the roadmap page already renders
(overall progress, continue, curriculum preview, learning map) — under this ruling that
entire class of content has one home, and it is not the dashboard. R4's hierarchy was
rewritten to match; do not treat an older hierarchy draft as licence to put any of these back.

**R6 — Lucy lives on the Dashboard, not the Roadmap.** The roadmap is already
information-dense; a mentor voice there interferes with the workspace. Dashboard is where the
relationship lives; roadmap is where the map lives.

**R7 — the post-onboarding flow changes.** Today: onboarding → dashboard. Ruled:

```
Onboarding complete → roadmap generated → "Here's your learning path."
→ learner opens the ROADMAP once → clicks Start Learning → first lesson
→ Dashboard becomes home from then on.
```

Why: the learner's first question after onboarding is *"AI ne mere liye banaya kya hai?"* —
show them the artifact before making the daily view their home. Note for the contract step:
this touches the onboarding completion screen's destination, which is a **frozen surface**
(Onboarding v1). The change is a *consumer* change — where the celebration's button points —
not a change to onboarding state or facts, so it does not reopen the onboarding contract; but
it must be named in the contract as touching that screen so the freeze register stays honest.

### What this does to the earlier questions

- Q3 (`today_focus` vs the act) — mostly dissolved: focus items are mentor observation
  (temporal, allowed) but never a competing CTA (Q5's rule still applies).
- Q4 (ordering) — answered by the rewritten R4 hierarchy. Learning Map / week cards /
  curriculum explorer are not reordered; they are **gone from the page**.
- The duplication finding from runtime (roadmap preview + learning map + progress on both
  pages) now has a rule, not a judgement call.

### Runtime pre-checklist (walk every live section through Q6 before Phase 2)

Runtime walkthrough asks **one question per section**. No layout opinions until this table
is filled against the running page:

| Section | Does it change today's next action? | Belongs |
|---|---|---|
| Today's Journey | Yes | Dashboard |
| Lucy | Yes (explains only, doesn't decide) | Dashboard |
| Today's Progress | Yes | Dashboard |
| Mentor Observations | Yes (evidence about today / recent evidence) | Dashboard |
| Recent Activity | Sometimes | Dashboard |
| Learning Map | No | Roadmap |
| Week Cards | No | Roadmap |
| Curriculum Tree | No | Roadmap |

Any live dashboard section that fails the "today" test is a **removal candidate** for
implementation — not a restyle candidate. Contract step inherits this table as the
placement oracle.

## 6. What is explicitly NOT in scope

- Lucy's visual/presence work — that is Phase B and has its own branch.
- Rewriting the *content* of mentor surfaces (`LucyMentorHome`, `LucyLearningMap`,
  `LucyTimeline`). Narration copy is a different job from naming the next act. **Placement
  is in scope:** under R4/R5, `LucyLearningMap` (and any week/curriculum preview) must leave
  the Dashboard — removal or relocation to Roadmap is an implementation task, not a restyle.
- Any change to `journey_authority.py`. The Authority is frozen and correct. Every finding
  here is a **consumer** defect, and per ADR 0027 a consumer bug is fixed in the consumer.

## 7. Phase 2 — Runtime (STARTED 2026-08-02)

**Gate cleared:** R4 and R5 are one hierarchy; §5b pre-checklist is the placement oracle.

### Objective (not taste)

> **Does the Dashboard only consume the Journey Authority, or does it invent authority
> of its own?**

Not: *"does the dashboard look good?"*

### Five scenarios

| # | State | Expected Authority act |
|---|---|---|
| 1 | Fresh learner | `start_track` / `read_lesson` |
| 2 | Mid-lesson | `finish_reading` |
| 3 | Quiz pending | `take_quiz` — no "Next Lesson" primary anywhere |
| 4 | Practice pending | `continue_practice` — practice is not a side feature |
| 5 | Completed | `all_caught_up` / `next_path` — Lucy may celebrate; Roadmap stays structural |

### Runtime assertions (same invariant as Journey Authority, applied to Dashboard)

```
Dashboard: Primary CTA count == 1
Dashboard: CTA owner == Journey Authority consumer
Lucy: never invents a destination (lesson / roadmap / library / practice)
```

Lucy may explain, celebrate, encourage. She may not choose.

### Success criteria (Dashboard IA foundation — PASS only after Implementation)

1. **Dashboard has exactly one primary CTA.**
2. **That CTA originates from Journey Authority.**
3. **Every other dashboard section is contextual, not directive.**

Instrument: `frontend/e2e/dashboard-ia-runtime.spec.ts` (measurement + defect pins; no
version gate). Findings recorded in §8 as the browser decides them.

## 8. Runtime findings (2026-08-02, desktop Chrome)

**Objective tested:** does the Dashboard only consume the Journey Authority, or invent
authority of its own?

**Instrument:** `frontend/e2e/dashboard-ia-runtime.spec.ts` · desktop project · live stack.

### Verdict against the three success criteria

| # | Criterion | Result |
|---|---|---|
| 1 | Dashboard has exactly one primary CTA (`data-journey-primary` count == 1) | **PARTIAL** — holds for continue-card acts (`read_lesson` / `finish_reading` / `take_quiz`); **FAILS** for `all_caught_up` (count = 0 — Explore more is unmarked) |
| 2 | That CTA originates from the Journey Authority consumer | **PARTIAL** — when the marker exists, `data-journey-act` matches `/learner/resume`. Broken for `all_caught_up` (no marker) and invisible for practice (see F4) |
| 3 | Every other dashboard section is contextual, not directive | **FAIL** — every scenario |
| — | Lucy never invents a destination | **FAIL** — every scenario |

**Foundation not yet proved.** Implementation is required. The pins below are the contract's
input, not taste notes.

### Scenario results

| # | State | Authority act (API) | `data-journey-primary` | Lucy invented destination (above fold) | Criteria |
|---|---|---|---|---|---|
| 1 | Fresh (`walk-python`) | `read_lesson` | 1 · `read_lesson` · "Start the lesson" (y≈718, **below fold**) | **"Start learning Python"** (y≈175) | 1–2 PASS · 3/Lucy FAIL |
| 2 | Mid-lesson (`walk-fastapi`) | `finish_reading` | 1 · `finish_reading` · "Let's continue" (y≈718) | **"Start learning Python"** (y≈175) | 1–2 PASS · 3/Lucy FAIL |
| 3 | Quiz pending (ephemeral) | `take_quiz` | 1 · `take_quiz` · "Take the Quick Check" (y≈718) | **"Start learning Python"** (y≈175) · no "Next Lesson" primary | 1–2 PASS · 3/Lucy FAIL |
| 4 | Practice pending (ephemeral) | scoped `continue_practice` / **global `all_caught_up`** | n/a — Dashboard never receives the scoped act | (API finding; see F4) | **cannot hold** until F4 fixed |
| 5 | Completed (`walk-done`) | `all_caught_up` | **0** · Explore more unmarked at y≈718 | **"Start learning JavaScript"** (y≈175) | ALL FAIL |

### Findings (ordered by severity for the contract)

**F1 — Lucy invents a destination on every dashboard load (R2 violation, live).**
`LucyHost` still renders a warming CTA (`Start learning {track}` / Browse the curriculum)
from `presence.warming_up`, with **no** `data-journey-primary`. It sits above the fold
(~y=175) while the Authority's Continue card sits ~y=718. The learner meets Lucy's invented
act first. Matches Discovery §2–§4; Runtime proves it on screen for all five states.

**F2 — Authority primary is below the fold; Lucy's CTA is above it (R4 hierarchy not live).**
Even when criteria 1–2 pass in the DOM, the *first* directive control the learner can click
is not the Authority's. Ordering ruling (R4) is not yet implemented.

**F3 — `all_caught_up` has no Journey Authority primary marker.**
The caught-up card's "Explore more" / "Review progress" links are loud (`bg-primary-container`)
but unmarked. Criterion 1 fails by construction for the terminal act. Contract must require
`mark(true, "all_caught_up")` on exactly one of those controls (or a quieter redesign).

**F4 — Global Resume drops mid-ladder practice (blocks scenario 4 on the Dashboard).**
After wrong quiz → review complete:
- scoped `/progress/lessons/{id}/state` → `continue_practice`
- global `/learner/resume` → `all_caught_up`
Dashboard reads only global Resume → practice pending is **invisible**. Root cause already
named in `learner_state._global_action` (legacy `completed` bit at the quiz gate). This is a
**consumer-of-Resume** defect for Dashboard IA and a known bridge in learner_state — contract
must either (a) require global act to preserve mid-ladder rungs, or (b) have the Dashboard
compose from the current lesson's scoped act when Resume has moved on. Not a layout issue.

**F5 — Structural surfaces still on the Dashboard (R5 not live).**
`LucyLearningMap`, mentor week narrative, and timeline still render on `/dashboard`. Q6
pre-checklist: Learning Map → Roadmap. Logged as removal candidates for Implementation;
not redesigned here.

### What Runtime did NOT need to invent

- The Authority itself is correct on the lesson page (Journey Authority acceptance already
  proved D4 there). Every failure above is a **Dashboard (or Resume-composition) consumer**
  defect — same classification as Discovery §4.

### Next step

**Contract proposed** — [`dashboard-ia-contract.md`](dashboard-ia-contract.md)
(2026-08-03). Written around F1–F5 with owner priorities (F4/F1 = P0). Awaits owner
review. **No Implementation until accepted.**
