# LJX Phase B — Journey View (Mode 2): Design Brief (2026-08-06)

> **No code before owner review** — same Step 1→4 rhythm as Phase A. Phase A is
> frozen; Phase B touches only the journey half of the page.

## The one question

Mode 1 (Today's Mission) answers *"what do I do now?"* — shipped, frozen. Phase B
builds **Mode 2**, which answers the page's own question: **"Where am I going?"**
Charter definition: *current path, progress, upcoming* — NOT the full expandable
spine (that is Phase C) and NOT a task manager.

## What exists on /roadmap today (below the mission)

1. "Curriculum Progress" header + Regenerate/Customize buttons.
2. "Overall Journey Progress" card — % + completed/remaining task counts + target
   date + a Continue CTA (duplicate of mission item 1's act).
3. The week accordion (three-level hierarchy after the polish pass).

## Findings the design must answer

- **F1 — The Continue CTA is now a THIRD render of the act** (dashboard card,
  mission item 1, journey card). One spine says: the journey section should *locate*
  the learner, not re-issue the act. Proposal: the journey card drops its
  Continue button; "Up next" stays as a located FACT (text), the act's one home on
  this page is mission item 1.
- **F2 — "Overall Journey Progress" counts TASKS, not position.** "0/14 tasks"
  answers "how much work", not "where am I". Mode 2's header should read as
  position: `Python ▸ Fundamentals ▸ <path>` + lessons X/Y on the *current path* +
  what comes after this path (from the learner projection — the same canonical walk
  every learner surface uses). Task counts stay derivable but stop being the
  headline.
- **F3 — Naming (LJX-R5):** the page's external name becomes **"Learning Journey"**
  (sidebar + header currently say "Roadmap"). "Curriculum Progress" header renames
  to "Your Journey".
- **F4 — Modes v1 is sections, not tabs.** Today (mission) and Journey stack on one
  scroll — beginners land on Today first (charter). A tab bar adds chrome without
  adding an answer; Explorer (Mode 3) arrives in Phase F and can justify tabs then.

## Proposed composition (all read-only, from existing authorities)

```
[Mission — Mode 1, frozen]

YOUR JOURNEY                                (F3 rename)
┌ Position card (replaces Overall Journey Progress)
│  Python ▸ Fundamentals ▸ Current Path      (learner projection ancestry)
│  Path progress: lesson X of Y  ▓▓▓░░       (learner/state progress[0])
│  Up next after this path: <next path name>  (projection order — fact, no CTA)
│  Target: <date>                            (kept — real commitment fact)
└
[Week accordion — unchanged from the frozen polish; Phase C owns its evolution]
```

Regenerate / Customize buttons stay (real controls, unchanged behavior).

## Open questions for owner review

- **Q1:** Journey card par Continue button hatana (F1) — act ka is page par ek hi
  ghar (mission item 1) — confirm?
- **Q2:** Header/sidebar rename "Roadmap" → "Learning Journey" is phase mein le
  aaun (F3), ya alag naming pass mein?
- **Q3:** "Overall Journey Progress %" (all-weeks task %) ko position card se
  hatakar sirf current-path X/Y rakhna (F2) — ya % bhi kahin quiet rehna chahiye?
- **Q4:** Modes = stacked sections v1 (F4), tabs Phase F mein — confirm?

## Slices (after review)

- **B1** — Position card (replace the progress card) + F1 CTA removal.
- **B2** — Naming pass (if Q2 = yes): page title, sidebar, header copy.
- **B3** — Browser pass (375px + desktop) + e2e assertion update + prod verify.

Acceptance: the 5-second confidence test's middle clause — *"…aur ye mujhe us goal
tak le jayega"* — must be answerable from the position card alone.

## Owner review — ALL APPROVED (2026-08-06)

- **Q1 ✅** Journey card drops its Continue button — dashboard=Resume, mission=do
  this now, journey=where am I; three CTAs was competition, journey is informational.
- **Q2 ✅** "Roadmap" → **"Learning Journey"** everywhere external.
- **Q3 ✅ AMENDED:** position is PRIMARY (`Python └ Fundamentals └ path` + progress
  within it); the overall % is NOT deleted — it stays as a QUIET secondary line.
  "Main kahan hoon?" comes before "main kitne % par hoon?".
- **Q4 ✅** Stacked sections now; tabs only when 3-4 modes mature (Phase F).

**New standing principle (owner): One question per SECTION** — Today's Mission =
"aaj kya karna hai?" · Learning Journey = "main abhi kahan hoon?" · Path = "is path
me kya hai?" · Lesson = "ab agla step kya hai?". Extends the One Question Rule below
the screen level.

**Implementation authorized** — slices B1 (position card + CTA removal), B2
(naming), B3 (verify + ship).

## Phase B — ACCEPTED (owner verdict, 2026-08-06)

"Learning Journey rename and position card improve orientation. The page now answers
'Where am I?' much better than before." Phase A = Excellent · Phase B = Pass.
Micro-polish STOPPED by owner ruling; the three observations below transfer to
Phase C as DESIGN GOALS (never incremental patches):

1. **Journey card is informational, not orienting** — a fact dump ("theek hai…
   lekin mujhe kya karna hai?"). It must become an orientation card.
2. **Journey and Week cards compete visually.** Journey = context, Week = action —
   action must be the primary visual focus, context quieter.
3. **Locked future weeks are dead** ("Week 2 🔒" ×N). Progressive disclosure should
   make the future communicate ANTICIPATION ("Unlocks after Week 1 · Build APIs"),
   not just unavailability.
