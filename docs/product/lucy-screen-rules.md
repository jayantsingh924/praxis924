# Lucy Screen Rules

**Status:** FROZEN. What role Lucy plays on each surface, and how big she is there.
**Date:** 2026-07-30
**Companion to:** [`lucy-presence-map.md`](lucy-presence-map.md) (state → expression)

The map answers *which Lucy*. This answers *how much Lucy* — and the test every row is
built to pass:

> **"Who is the host of this screen?"**
> If the answer is "the Praxis UI", the screen fails. If it is "Lucy", it passes.
>
> A screen may legitimately answer "the work" — that is not a failure. What fails is a
> screen whose host is *the chrome*.

---

## §1 — The four roles

| Role | Means | Lucy's visual weight |
|---|---|---|
| **Host** | She is the page. It opens on her. | Largest element above the fold |
| **Companion** | She is with the learner, present, mostly silent | Present, never competing with the work |
| **Coach** | She appears at transitions only, not during the work | Absent mid-task, present at boundaries |
| **Observer** | She appears only when she has an insight to state | Absent unless there is something true to say |

---

## §2 — Per-surface rules

| Surface | Role | Size | Appears when | Silent when |
|---|---|---|---|---|
| **Dashboard** | Host, action-first | `lg` (180) | Always — greeting + today's plan, Lucy beside the plan | Her greeting is short; the PLAN owns the visual weight (owner rework 2026-07-30: the 280px/32px-headline version read as a homepage, not a dashboard) |
| **Onboarding** | Host | `lg`+ (welcome beat 250, bottom-bled to the card edge; acks 88) | Every beat: she asks, learner answers, she reacts | Never — this surface is entirely her. Hosted ⇒ **no corner body** (owner ruling 2026-07-30) |
| **Lesson** | Companion | `md` (96) | Lesson intro; present-and-silent while reading | Throughout the reading itself |
| **Challenge** | Coach | `md` (96) | Transitions only: opening, grading, verdict | **Mid-attempt — always** (T-2, S-2) |
| **Review / verdict** | Mentor | `lg` (180) | After grading, once | Before a verdict exists |
| **Roadmap / daily plan** | Companion | `md` (96) | When a plan exists | When warming up with no plan |
| **Progress** | Observer | `md` (96) | Only when an insight exists | Whenever the page is just numbers |
| **Chat** | Host | `lg` (180) | The page IS her | — |
| **Empty states** | Companion | `lg` (180), centred | Always — an empty screen is hers to hold | — |
| **Success states** | Mentor | `lg` (180) | Only on demonstrated capability change | On activity, completion, or a first-attempt pass |
| **Messages / Search / Settings / Billing / Admin** | **Absent** | — | **Never** | Always |

---

## §3 — Global rules

1. **Never two Lucys on one screen.** Where she hosts, the corner body and the floating
   launcher are suppressed. This is not an aesthetic preference — the split is what made
   her introduce herself as a sparkle icon while the real character sat in a corner.
2. **Never a floating support widget.** A round button parked bottom-right is the universal
   shape of Intercom / Zendesk / Crisp, and the exact opposite of what a dog does. A dog
   sits in front of you, watches, walks with you, waits. A widget waits in a corner to be
   needed.
3. **If Lucy is speaking, she owns the visual hierarchy.** If she is silent, the work does.
   Nothing in between — a Lucy who half-owns a screen reads as a decoration on it.
4. **She never occludes the work** (SP-5). Where she accompanies, the layout reserves her a
   lane; she does not float over content.
5. **Absence is a rule, not an oversight.** On utility surfaces the honest answer to *"what
   would the learner lose if she were removed here?"* is **nothing** — so she is removed.

---

## §4 — Sizes

Named roles rather than pixel values, so a surface cites intent:

| Token | px | Meaning |
|---|---|---|
| `xs` | 20 | inline with text — vector |
| `sm` | 28 | navigation entries — vector |
| `md` | 96 | accompanying |
| `lg` | 180 | speaking |
| `xl` | 280 | hosting |

**≤ 32px renders the vector mark, above it the illustrated pack.** Callers never choose the
render path; `LucyExpression` does.
