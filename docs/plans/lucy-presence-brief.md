# Lucy Presence — brief

**Status: brief. No code until the four contracts below are read.**
Written 2026-08-08, immediately after the Journey froze (ADR 0031 Am.4).

The Journey is the stage. This is the actor. It is also the first workstream to open
*after* the classification framework and the polish budget existed, so it declares both
before the first line of code rather than after the fifteenth review round.

---

## 1. Authority and consumers — established from code, not assumed

I said I would prove this rather than assume it. Here is what the code says.

```
Mentor OS                       THE AUTHORITY
  planner_service               what to work on
  mission_composer              today's act (Journey Authority's next_action, verbatim)
  mentor_delivery.get_presence  which single facet to surface, and the continuity story
        │
        ▼  GET /mentor/presence?surface=dashboard|learn|progress
Lucy                            THE TRANSLATOR
  lucy-presence-map.ts          mentor STATE → expression (no screen may pick artwork)
  lucy-voice.ts                 reason codes → language
        │
        ▼
Surfaces                        CONSUMERS — they render, they never derive
  launcher · compact card · shell · lesson frame · mentor home · celebration
```

**`/mentor/presence` already exists and already returns** `lead`, `warming_up`,
`greeting_seed`, `today_focus[]`, `est_minutes`, `encouragement`, `continuity[]`.
It already falls back to the mission spine when the skill plan is empty — the fix that
stopped Lucy saying "warming up" while the mission showed real work.

**So Lucy Presence is not an engine to build. It is a presence to finish.** The
temptation this brief exists to kill: building a second source of "what Lucy knows"
because the first one is not fully wired to every surface. That is the rival-deriver
defect, and it is exactly how the Journey became a curriculum browser.

**Consequence:** if a surface needs a fact Lucy does not have, the fix is in
`mentor_delivery`, once — never a fetch in the component.

---

## 2. Lucy's editorial model — what she knows vs what she says

The Journey's regression happened because a surface had **no editorial layer**: the
backend grew, the UI grew, nobody decided. Lucy is far more dangerous here, because her
payload is *language about the learner*.

| | |
|---|---|
| **She knows** | the full plan, every observation, every past mistake, the whole continuity log |
| **She says** | **one** facet, chosen by `lead`, in **one** sentence per surface |

**The caps, as rules a test can fail on:**

- **LP-1 — One facet per surface, ever.** `lead` is already singular
  (`warming_up|celebration|focus|warning|recap`). A surface renders that one; it may not
  assemble two because both are available.
- **LP-2 — Presence is ambient, never a second call to action.** Every surface already
  has exactly one CTA. Lucy adds none. She may point at the existing one; she may not
  create a rival.
- **LP-3 — Absence is silence (Article V).** No greeting invented for a learner with no
  history, no encouragement assembled from zero evidence. `warming_up` is an honest
  state and must render as one, not as filler warmth.
- **LP-4 — She translates reason codes, she never interprets them** (ADR 0030 JS-7).
  New language goes in `lucy-voice.ts` against a code; a component may not phrase a fact
  itself.
- **LP-5 — No screen selects an expression.** Already enforced by `lucy-presence-map.ts`.
  Extending Lucy must not add a call site that names artwork.
- **LP-6 — Continuity is memory, not surveillance.** "I remember where you left off" is
  earned by a real gap and a real last position. It is never a generic re-engagement
  line, and it never quantifies the learner's absence back at them.

---

## 3. Scope — the owner's eight, audited against what exists

The most valuable thing in this brief: **most of this is wiring, not building.** Building
what already exists is the "no replacement syndrome" the owner named.

| # | Element | State today | Work |
|---|---|---|---|
| 1 | **Greeting** | `greeting_seed` returned, rendered by launcher + compact card | wiring + voice |
| 2 | **Presence card** | `lucy-compact-card.tsx` exists | finish + place |
| 3 | **Today narrative** | `today_focus[]` + `est_minutes` returned; mission fallback live | wiring |
| 4 | **Encouragement** | `encouragement` returned | voice, LP-3 guard |
| 5 | **Continuity** | `get_continuity()` returns typed notes | wiring |
| 6 | **Celebration** | `lead == "celebration"` derived from milestones; `lucy-celebration.tsx` + `evidenceSentence()` exist | wiring |
| 7 | **Return-after-gap** | **NOT PRESENT** — no gap detection in `mentor_delivery` | **build** |
| 8 | **"I remember where you left off"** | Resume exists; the *memory sentence* does not | **build** (rides on 7) |

**Two items are genuinely new (7 and 8); six are wiring.** Any plan that rebuilds the six
is over-scoped and should be rejected.

**Explicitly out of scope:** any Journey change. The Journey is frozen (Am.4). The one
known Lucy/Journey collision — the fixed nudge overlapping the Journey's calendar rail —
is **Lucy's first integration problem and belongs to this workstream**, not a reopening of
the Journey.

---

## 4. Polish budget — declared up front, as required

```
Architecture    ████            (mostly decided already — see §1)
Implementation  ██████████
Verification    ██████
Polish          ██
Ship
```

**Hard rule:** no more time in polish than in reaching functional completeness, absent a
**demonstrated user-facing problem**. Architecture and polish stay in separate passes —
mixing them is what made the Journey's polish unbounded.

---

## 5. Classification contract — agreed before the review, not during it

Every review comment is classified before any edit:

```
Feedback
  ↓  violates an approved ADR / the laws above?  → FIX
  ↓  correctness bug?                            → FIX
  ↓  architecture?                               → DISCUSS (owner)
  ↓                                              → BACKLOG. Not this sprint.
```

The owner's stated category always overrides this classification.

**Correctness for Lucy has a specific meaning worth stating now:** a presence bug is
usually not a layout bug. It is Lucy **saying something untrue about the learner** —
congratulating unearned work, claiming a memory she does not have, or sounding confident
on thin evidence. The Journey shipped three defects of exactly this shape (a positional
tick, a false "crossed", a failed request rendered as progress). Those are P0 here too.

---

## 6. Definition of Done (proposed)

Lucy Presence is complete when:

- every surface renders **one** facet from **one** authority, and a test fails if two appear;
- `warming_up` renders honestly, and a learner with no history sees no invented warmth;
- return-after-gap fires on a real gap and names a real last position — proved by
  falsification, not by passing;
- the nudge/rail collision is gone;
- loading, empty and error states exist for every presence surface;
- keyboard and screen-reader behaviour verified;
- production build, five viewports, e2e twice, screenshots, evidence report.

---

## Open question for the owner — the only one

**Where does presence live on each surface?** Lucy currently appears as a corner launcher
plus a nudge. The eight elements imply something more present — a card. Two directions
are equally valid, and this is a product decision, not an implementation one:

- **A — Ambient.** Lucy stays in the corner; presence deepens what the launcher and nudge
  say. Lowest risk, no surface re-opens.
- **B — Resident.** A presence card takes a real position on the Dashboard. Higher
  presence, but the Dashboard is **frozen** — so B reopens a frozen surface and needs an
  explicit ruling.

Everything else in this brief I will decide from the ADRs and build without stopping.
