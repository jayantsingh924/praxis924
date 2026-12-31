# Lucy Screen Rules

**Status:** FROZEN. What role Lucy plays on each surface, and how big she is there.
**Date:** 2026-07-30 · **Amended:** 2026-08-02 ([§5](#5--amendment-1-the-corner-is-lucys-not-a-chat-actions-owner-ratified-2026-08-02))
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

> ⚠️ **Superseded in part by the 2026-08-01 face ruling.** At icon size the vector mark is
> retired — `xs`/`sm` now render `LucyFace` (photographic), with **20px a hard floor**, not a
> default that happens to be small: below it her ears merge into the skull and the tan brow
> points vanish. `lucy-mark.tsx` survives only as geometry for the animated body register.
> The "≤ 32px renders the vector mark" sentence above is stale; the sizes themselves stand.

---

## §5 — Amendment 1: the corner is Lucy's, not a chat action's (owner-ratified 2026-08-02)

**What changed.** The floating launcher stops being a neutral "open a conversation" button and
becomes Lucy's **Mentor Presence Entry Point**: her face, her greeting, her one quiet signal.

**What this reverses.** The 2026-08-01 face ruling carved out an explicit exception —
*"not the chat launcher. That button means 'open a conversation', not 'Lucy', so it keeps a
neutral MessageSquare. Putting her face on it made a generic action look like a support-bot
avatar."* That exception is withdrawn.

**Why the reversal is sound rather than a taste change.** The exception was correct *given its
premise* — that the button means "open a conversation." The owner is changing the premise. On a
learning surface today the learner sees a chat glyph in one corner and Lucy elsewhere: two
affordances competing to be the way in, so neither owns it, and the chat glyph reads as a
generic bot precisely because nothing identifies it as her. Consolidating to one resident
mentor removes the competition. The intended learner reading is **Lucy = AI Mentor = Chat**.

**The tension this must answer, and how.** §3.2 stands unamended: *"Never a floating support
widget… a widget waits in a corner to be needed."* Putting a face on a round bottom-right
button does not by itself satisfy that rule — it can deepen the violation. What separates a
mentor from a widget is not the artwork, it is **whether it speaks first with something true**.
So the following are **conditions of this amendment, not enhancements to it**:

1. **She greets with a specific, earned observation** — sourced from `greeting_seed` on
   `GET /mentor/presence`, which the Journey Authority derives. The entry point never composes
   a next-action claim of its own (Journey Authority epic, closed 2026-08-02: consumers present,
   they never derive).
2. **The greeting is a moment, not furniture.** First arrival, or when Lucy genuinely has
   something to say. Otherwise the face alone. A permanently open bubble is a widget with a
   costume on.
3. **The signal stays ambient.** One quiet dot meaning *"Lucy has something meaningful for
   you"* — today's focus, a review due, a milestone. Never an unread count, never a pulse.
   (Already the shipped behaviour; this amendment locks it.)

If (1) and (2) are ever descoped, this amendment lapses and the launcher returns to
MessageSquare — the face without the voice is the support-bot avatar the original ruling named.

**What does NOT change.**

- **§3.1 stands: never two Lucys on one screen.** The entry point stays suppressed where she
  hosts — `/dashboard`, `/chat` — and on `/messages` and wherever `ChatDock` holds an open
  conversation. "The same component on every page" means one component, not one that is
  visible everywhere.
- **Position stays bottom-right**, inside the existing `--lucy-lane` reservation. The compact
  mock places it top-right; that trades a solved collision set (mobile nav, dock composer) for
  an unsolved one (notification bell, messages badge) and is not taken.
  **Phones, amended 2026-12-30 (owner):** a phone has no side lane, so the button covered page
  text. There it sits in a gap in the middle of the bottom bar, with no label. It is still not
  a menu item.
- **Expressions are still resolved, never chosen.** The entry point may vary with context only
  by passing a `MentorState` through `expressionFor()`. A surface naming `celebration` or
  `thinking` directly remains a violation (`lucy-presence-map.ts`), and the celebration states
  keep their evidence gate.
