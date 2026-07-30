# Lucy — Observation Pass Protocol

**Status:** Instrument for collecting evidence. Implementation is **frozen** until at least
5–10 sessions are complete.
**Date:** 2026-07-30
**Answers:** the questions no amount of code or reading can close — §5.2 register items and the
Motion Pass V1 success criterion.

---

## §1 — What this is, and the one rule

The prototype can be measured. **It cannot be perceived by the people who built it.** Every
remaining open question is about what a person *feels* when Lucy is on screen, and the only
instrument for that is a person who has never seen her.

> **The one rule: never explain Lucy. Not before, not during, not after — until the sheet is
> filled in.**

The moment a participant is told "that's Lucy, your mentor", the session is spent. Unprompted
noticing is the primary datum, and it can only be collected once per person.

**This protocol is not a usability test.** Do not ask whether the product is easy to use, do not
collect feature feedback, do not fix anything mid-session. One variable is under observation:
**how Lucy is perceived when nobody points at her.**

---

## §2 — Before every session (setup checklist)

Identical setup per participant, or the sessions are not comparable.

- [ ] **Developer overlay OFF.** It is off by default; confirm no panel is visible top-right.
      (`Ctrl+Shift+L` toggles it — verify it is *not* showing before the participant sits down.)
- [ ] **Browser at 1440×900 or larger**, single monitor, no dev tools open.
- [ ] Logged in as a **learner**, not admin.
- [ ] Start on `/dashboard`. Do not pre-navigate.
- [ ] **Motion settings default** — do not enable reduced-motion unless that participant is
      specifically an accessibility session (note it on the sheet if so).
- [ ] Nothing on screen that names Lucy — close any doc, spec, or this file.

**Observer position:** beside and slightly behind, not facing the participant. A founder leaning
in when Lucy moves is a prompt. Say nothing during the session except the task instructions in §3.

---

## §3 — Session script

Read the tasks verbatim. They are worded to produce the states without naming them.

**Task 1 — Read (≈4 min).**
> "Open the FastAPI lesson and read the first section. Take as long as you normally would."

*Produces:* `attending/following` during a long dwell. Tests distraction.

**Task 2 — Attempt (≈6 min).**
> "Open the challenge for that lesson and try to solve it. Submit when you're ready."

*Produces:* `attending/guarding` (long silent dwell) → `thinking` (real grading).
**Do not help. Do not comment on their code.** The silence is part of what is being tested.

**Task 3 — The second attempt (required).**
> If their first submission **passed**: "Try the next challenge, but submit something
> deliberately incomplete first, then fix it."
> If their first submission **failed**: "Fix it and submit again."

*Produces:* `referring` + the evidence celebration.

> ⚠️ **This task is not optional.** `referring` only fires on a demonstrated capability change —
> fail-then-pass. Every observation so far has missed it because a first-attempt pass correctly
> produces no celebration at all. Without Task 3, the single most distinctive behaviour Lucy has
> will never be seen.

**Task 4 — Free (≈3 min).**
> "Have a look around wherever you like."

*Produces:* surfaces where Lucy is absent (Messages, Search, Chat). Tests whether her absence is
noticed — which is as informative as her presence.

---

## §4 — The questions (asked only after Task 4)

Ask in this order. **Order matters:** open questions first, because every specific question after
them is contaminated by having named the thing.

1. **"Tell me what you just saw."** — say nothing else. Wait. Write down whether Lucy is mentioned
   *at all*, and at what point.
2. **"Was there anything on the screen besides the lesson and the code?"** — still do not name her.
3. Only if she still has not been mentioned: **"Did you notice the animal?"**
4. **"How would you describe it in one word?"** — record the **first** word, verbatim. Do not offer
   options.
5. **"Did it get in your way while you were reading?"**
6. **"What do you think it was doing?"** — record verbatim, do not correct.
7. **"When your answer was accepted, did it do anything?"** — tests whether `referring` registered.

---

## §5 — The sheet

One per participant. Copy this block.

```text
Participant: ____________   Date: __________   Session #: ____
Reduced-motion session?  □ yes   □ no

NOTICING
  Mentioned Lucy unprompted?        □ yes  □ no
  If yes, at which point?           ____________________________
  Needed prompt (Q3) to notice?     □ yes  □ no

DESCRIPTION
  First word used (verbatim):       ____________________________
  "What was it doing?" (verbatim):  ____________________________
  ____________________________________________________________

INTERFERENCE
  Distracted while reading?         □ yes  □ no
  Looked at it during the challenge? □ yes  □ no  □ didn't see
  Any irritation mentioned?         □ yes  □ no

REFERRING (Task 3)
  Did the celebration appear?       □ yes  □ no
  Did they connect it to their work? □ yes  □ no  □ unclear
  Felt natural / felt odd / unnoticed: _______________________

ABSENCE (Task 4)
  Noticed she was gone on other pages? □ yes  □ no

SPONTANEOUS COMMENTS (verbatim, anything unprompted)
  ____________________________________________________________
  ____________________________________________________________

OBSERVER NOTES (what you saw them do, not what they said)
  ____________________________________________________________
```

---

## §6 — How to read the results

Fixed in advance, so the answers cannot be reinterpreted once they arrive.

### The Motion Pass V1 criterion (owner-set)

> Success = someone can tell what she is doing **without reading text**.

| First word used | Reading |
|---|---|
| calm, quiet, watching, waiting, there, with me, focused | **Motion succeeded** — state was legible |
| cute, cool, nice, fun | **Motion failed on its own terms** — charm registered, state did not |
| distracting, annoying, moving, busy | **Restraint failed** — she is demanding attention |
| static, dead, frozen, stuck | Evidence for the "too still" hypothesis — see below |
| (not noticed at all) | Ambiguous — see §6.2 |

### 6.1 The "too still" hypothesis

Currently a **hypothesis with no evidence**, and it stays that way. The prototype measured 0.0 state
changes and 0.0 gaze changes per minute across 110 seconds — she genuinely does not move. Whether
that reads as composed or as broken is exactly what these sessions decide.

**Threshold, fixed now:** if **≥60% of participants** volunteer a word from the *static/dead/frozen*
family, that is evidence and a motion iteration is justified. Below that, **restraint is preserved**
— a single person saying "it's a bit still" is not evidence, and acting on it would be exactly the
reflex this project has avoided all the way through.

### 6.2 Not noticing is not automatically failure

Lucy is designed to sit in the periphery and not claim attention (A6, C9). A participant who never
notices her may be evidence of *correct restraint* — or of a presence too faint to register (A5
documents a **floor** as well as a ceiling: below it, the signal stops reading as presence at all).

Distinguish with Q2 and the observer notes: if they *saw* something and ignored it, that is
restraint working. If they genuinely never registered anything was there, that is the floor.

### 6.3 Confidence

Per **C8**, results carry their real strength and no more:

| Sessions | Confidence | What it licenses |
|---|---|---|
| 1–4 | **Weak** | Nothing. Do not change code. |
| 5–9 | **Moderate** | A pattern worth naming; may justify one iteration if it is unambiguous |
| 10–19 | **Moderate-Strong** | Reasonable basis for a motion or behaviour change |
| 20+ | **Strong** | Evidence, in the sense this project uses the word |

A finding from fewer than 5 sessions is an anecdote. Reporting it as a result — internally, to a
team, or to a future session — is the same failure C8 prohibits toward learners.

---

## §7 — What must not happen

- **No code changes until at least 5 sessions are complete.** Implementation is frozen.
- **No fixing mid-session.** If something breaks, note it and continue; a fix between participants
  makes the sessions incomparable.
- **No explaining Lucy afterwards until the sheet is filled in.** Explain freely after — but the
  sheet is the record, and it must be written before the participant's impression is overwritten by
  the founder's.
- **No solving the "too still" hypothesis in advance.** §6.1 is the threshold; it was fixed before
  any data existed, and moving it after seeing results is the thing pre-registration exists to
  prevent.

---

## §8 — What these sessions can and cannot close

**Can close:** the Motion Pass V1 criterion (state readability), whether restraint reads as calm or
as absence, whether `referring` registers as connected to the learner's own work, and whether
Lucy's absence on utility surfaces is noticed.

**Cannot close:** §5.2 register items **#10** (does a mentor optimised for its own diminishing
necessity work), **#11** (where attention becomes surveillance) and **#15** (does presence impair
novel work). Those need a longitudinal cohort and defined measures — not a first impression.
Recording that boundary here so a good observation round is not mistaken for validation of the
Constitution's central premise.
