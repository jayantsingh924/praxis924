# Resume Continuity — Design Proposal (Step 2E)

**Status:** **APPROVED 2026-08-01** — D1–D8 ✓, OQs ruled (§1a; two rulings override the
proposal). Building; freeze after the final Product Freeze walkthrough.
**Date:** 2026-08-01
**Closes:** the Learning Journey Foundation (Steps 1 → 2A–2E). 2D is 🧊 FROZEN.

**The objective, in the owner's words:**
> *"Resume continuity should not just restore state. It should restore CONTEXT. The
> learner should feel: 'Lucy remembers where I stopped, what I was doing, and what makes
> sense next.' That feeling is more important than simply reopening the correct lesson."*

Target shape — `Yesterday → Today → Tomorrow`:
> *"We left HTTP API Design halfway through. Let's finish that before we move ahead."*
not
> *"Resume Lesson"*

---

## §0 — What already exists (so 2E adds almost nothing)

| Piece | Already there |
|---|---|
| *Where* to resume | the server's `resume` object (`current_lesson` + `resume_reason`) — ADR 0021 |
| *How far* they got | the canonical ladder + its facts (reading finished? N of M answered? review pending?) |
| *When* they last worked | attempt timestamps (attempts read path) |
| *What changed while away* | the engine's `DECAY` observations |
| *Why this lesson* | `continueBecause()` (Slice 3A) |

**2E is a voice and composition slice, not a data slice.** If it needs a new column,
endpoint or stored "session", the design drifted (same guardrail as 2C/2D).

## §1 — Decisions proposed

### D1 — The Continue card is the ONLY home for continuity
No new "Welcome back" panel. The dashboard already risks competing voices (journey audit
H2: Today's Plan + Mentor Notes + Continue); a fourth would make it worse. Returning
context is rendered **inside the Continue card**, replacing its current `because` line
when the learner is returning to something unfinished.

### D2 — `interrupted` is DERIVED, never stored (Amendment 2, honoured)
A lesson is *interrupted* when its canonical state is **mid-ladder** (`reading` →
`reviewed`: started, not yet practiced/mastered) **and** its most recent evidence is
older than `RESUME_INTERRUPTED_AFTER` (experiment-layer config, proposed 20h — long
enough that "later today" isn't treated as a return). No new fact; no session tracking.

### D3 — The sentence names WHERE they stopped, from the ladder's own facts
One line per stopping point, because "halfway through" must be true, not decorative:
| State when they left | What Lucy says |
|---|---|
| `reading`, reading act not taken | *"We left {lesson} partway through the reading."* |
| `reading`, some questions answered | *"We left {lesson} with {n} of {m} questions answered."* |
| `quiz_done`, review pending | *"We left {lesson} with {n} still worth a look."* |
| `reviewed`, not practiced | *"{lesson} is reviewed — the practice is what's left."* |
| nothing interrupted | the existing `because` line stands (no change) |

### D4 — Absence is acknowledged, NEVER charged
The Voice Guide bans "I missed you" / "Where have you been?" / streak-risk language
(C1/C2/C9): *absence is never her topic*. But example 8 sanctions referencing a gap when
it **carries evidence**: *"Two skills faded while you were away. This one first."*
So: **no "Welcome back!"**, no day counts, no guilt. The gap is referenced **only** when
the engine has a `DECAY` observation to justify it, and then it is stated as evidence.
*(This trims the owner's target sentence's opener while keeping its substance — flagged
as OQ-1 rather than decided quietly.)*

### D5 — Continuity beats novelty, but the ENGINE still decides
Lucy voices the server's `resume` decision; she does not re-rank it. The server already
prefers an in-progress lesson (`resume_reason: continue_lesson`), so no override is
needed. **If** resume points at a new lesson while an interrupted one exists, that is an
engine question (a Phase-E planner input), not something the card should quietly
second-guess — surfacing that mismatch honestly beats papering over it.

### D6 — One line, one CTA (unchanged discipline)
The card keeps exactly one action. The continuity line replaces `because`; it does not
stack with it.

### D7 — Tomorrow is implied, not promised
No "you'll master this next" (C8). The forward half is joint and modest: *"Let's finish
that before we move ahead."*

### D8 — Adds no new state, fact or endpoint
Everything derives from the ladder, attempts, resume and observations already served.

## §1a — Owner rulings (2026-08-01). These OVERRIDE §1 where they differ.

1. **Voice Guide stays unchanged; no absence-aware language.** "Welcome back" is arguably
   a greeting rather than a comment on absence, but rather than make the guide ambiguous,
   Lucy uses neutral continuation language — *"Let's continue." / "Let's pick this up."*
   Banned as before: "Where have you been?", "I missed you", "You've been away 3 days".
2. **The interruption threshold is REMOVED** (overrides D2's timing half). Resume
   continuity is driven **entirely by learner state, never by elapsed time**: 15 minutes
   or 5 days later, the answer is the same, because *"You were halfway through HTTP API
   Design"* is true in both cases. No config, no `RESUME_INTERRUPTED_AFTER`, no "returning
   learner" concept at all — one less thing that can be wrong.
   *(Consequence: OQ-3 dissolves — the card is ALWAYS contextual.)*
3. **Every ladder state gets its own resume register** — this is the slice's substance:
   | State | Register |
   |---|---|
   | reading | finish this section |
   | quiz | your checkpoint is waiting (n questions) |
   | review | these answers are still worth another look |
   | practice | let's prove it in code |
   | mastered | ready for what's next |
4. **The Continue card answers three questions** (overrides D1's "replaces the because
   line"): **Where did we stop? · Why is this the next step? · Continue.** Still exactly
   one action — two short lines, one CTA.

## §2 — Open questions for the owner
- **OQ-1 — the "Welcome back" opener.** The Voice Guide makes absence a non-topic;
  I propose dropping the greeting and keeping the substance (*"We left X halfway
  through…"*), referencing the gap **only** through decay evidence. Accept, or should
  Lucy greet a returning learner explicitly (which would need a Voice Guide amendment)?
- **OQ-2 — the interruption threshold.** 20h proposed (config). Shorter (≈4h) would make
  "returned after lunch" a return; longer (48h) would leave yesterday's session unmarked.
- **OQ-3 — the mid-ladder-but-fresh case:** a learner who stopped an hour ago sees the
  ordinary `because` line. Correct (they never left), or should the card always say where
  they stopped?

## §3 — Non-goals
No streaks, no "days away", no re-engagement nudges of any kind (C9). No new dashboard
panel. No changes to frozen 2A–2D surfaces. No planner/engine re-ranking (Phase E owns
that). No notifications or email.

## §4 — Review gate
Ships alone; the recorded walkthrough is extended with a **returning-learner** pass
(evidence aged so the interrupted state is real), reviewed against the three-review rule,
then frozen — closing the Learning Journey Foundation.
