# The Journey — backlog after v1

**Status: the Journey epic is CLOSED (2026-08-07, PR #49 merged, `463889c`).**

The owner shipped v1 with known imperfections on a stated reason: *"jo defects bache hain,
wo P2 polish hain, P0/P1 product issues nahi"* — and *"perfect hona bhi zaroori nahi."*

This file exists so the four remaining observations are not lost and, more importantly, so
they are not **re-argued**. Each was reviewed, decided, and deliberately deferred. Nothing
here is to be picked up without the owner asking for it.

> **The reason it is deferred is not "small". It is this:**
> *"Praxis924 ka differentiation ye Journey page nahi hai. Differentiation hai: Lucy
> Presence, Mentor OS, skill diagnosis, adaptive planning, learning engine. Journey un sab
> ka **stage** hai. Ab stage ban gaya hai. Ab **actor ko stage par lao**."*
>
> The Journey is scenery. Further passes on scenery cost the thing people actually come for.

---

## J-B1 — Replace the curved rail with a straight spine · **DECIDED, not open**

*Owner, 2026-08-07:* "Main isko reject karta. Aur is baar strongly. Ye line product ko
premium nahi bana rahi, ye product ki quality kam kar rahi hai. Isko dekhkar pehla thought
aata hai: **'SVG path.'** Na ki **'Journey.'** Decision: **Straight spine. Discussion
over.**"

**The decision is locked; only the execution is deferred.** The owner separated the two
roles explicitly, and they are not in tension:

| Role | Ruling |
|---|---|
| **As a Designer** | *"Straight spine is the correct design."* Final. |
| **As a Product Manager** | *"Journey ko iske liye reopen mat karo."* Also final. |

So this lands in a **future dogfood cycle** — after Lucy Presence ships — not in a
re-opened Journey epic. Whoever picks it up implements a straight spine; they do not
re-open whether the curve could be tuned.

Where it lives: the `useRail()` hook in `frontend/src/domains/learning/components/journey-story.tsx`
measures real dot positions and draws a bezier through them. A straight spine makes the
measurement itself mostly unnecessary — the dots already sit on one x-axis. Expect this to
*delete* code, not add it.

## J-B2 — The hero should grow out of the rail, not float beside it

Current node and hero read as two components. Wanted:

```
●── Hero          not          ●
                                     Hero
```

v1 added a short gradient connector; the owner's read is that it is still not enough of an
anchor. Treat the current node as the hero's origin point, not an adjacent marker.

## J-B3 — Future opacity is still too dull

*"Future hidden nahi hona chahiye. Subtle hona chahiye."* v1 already lifted the future
stops from 60/40 to 80/65 opacity; that was not enough. The distinction to preserve while
fixing it: the future must stay quieter than the present chapter, or the page loses its
single focal point.

## J-B4 — Content width: 760px reads as constrained, not intentional

*"Ye intentional whitespace nahi hai. Ye unused canvas hai. Difference hota hai. Apple
intentional whitespace use karta hai. Yahan lag raha hai content width artificially
constrained hai."*

Direction: try **820px**, experiment up to **900–960**. Explicitly **not a blocker** — and
explicitly to be revisited **after real usage**, not from a screenshot. A longer journey
with more stops changes how the same width reads.

---

## Approved in v1 — do not "improve" these

- **Typography** — serif heading, weight, identity line. *"Ye bahut achhi ho gayi."*
- **The single CTA** — one `Continue`, exactly as decided.
- **Engineering gates** — tests, e2e, responsive, backend, fallback, version skew.

## Future, with no date

- **Lesson block redesign.** *"Isko main future me redesign karunga. Abhi nahi."*
- The three metadata-gated observations from LJX Phase C, and the Phase D placement
  decision, both parked before this epic closed.

---

## After v2 (owner review, 2026-08-08) — CLOSED, do not re-open

v2 approved and merged. Four observations remain, **all explicitly non-blocking**, and the
owner's instruction is the important half:

> *"Ab is page ko dobara mat kholo jab tak real learner feedback na aaye, ya koi production
> bug na aaye."* And if someone says "hero 8px left kar dete hain" three days from now:
> **"Backlog. Not this sprint."**

| # | Observation | Note |
|---|---|---|
| J-B5 | **Hero still not anchored to the node.** Wanted `●────── LLM & Prompt Foundations`, one object; today it still reads as node-then-hero. The largest remaining item. |
| J-B6 | **Past sits too close to the chapter.** Compress the past further, give the chapter more importance — hierarchy between them is weak. |
| J-B7 | **Spine is thin, dot alignment wants polish.** Straight is right; weight and alignment are not. *Not a blocker.* |
| J-B8 | **Hero width** — 820px, look at 900px. *Not a production blocker.* Same item as J-B4, now measured against the shorter page. |

Approved in v2 and not to be touched: current chapter immediately visible, past showing
only finished work, two future nodes, counts replaced by identity lines.

## Where the Journey actually sits

```
Mentor OS          the intelligence
      │
      ▼
Lucy Presence      the thing the learner remembers
      │
      ▼
Journey            a display surface
```

And inside the surface itself, v2 added the layer whose absence caused the regression:

```
before            after
Backend           Backend
   ↓                 ↓
  UI              Editorial      ← src/domains/learning/lib/journey-editorial.ts
                     ↓
                    UI
```

*"Isi wajah se roadmap ban gayi thi"* — with no editorial layer, the backend growing IS
the UI growing, and nobody chooses it.

The Journey is **not** intelligence. Reading it as intelligence is what turned a display
surface into a multi-week epic.

## Next

**Phase 2 — Lucy Presence** (highest priority; the moat): greeting · presence card ·
today narrative · encouragement · continuity · celebration · return-after-gap ·
*"I remember where you left off."*

Then **Phase 3** Dashboard refinement → **Phase 4** Assessment experience → **Phase 5**
Progress.

---

## The rule this epic bought us — polish budget

Every epic gets a **maximum polish budget**, declared up front and enforced.

```
Intended                          What the Journey actually did
─────────                         ─────────────────────────────
Architecture   ██████████         Architecture   ████████
Implementation ██████████         Implementation ██████
Polish         ██                 Polish         ██████████████████████
Ship                              (ship, eventually)
```

*"Ye sustainable nahi hai. Har feature ko 'good enough' par ship karna padega."*

The Journey is closed **not because it is perfect, but because its job is done.**
