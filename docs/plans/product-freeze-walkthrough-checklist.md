# Product Freeze Walkthrough — the owner's checklist

**Purpose:** the last gate before a phase is declared complete. Walk the product as a
**learner**, not a developer — no DevTools, no API, no reading the code. The question is
never "does it work", it is "does it feel like one mentor".

**Current use:** the **Learning Journey Foundation** (Step 1 + 2A–2E). Everything is
built and frozen except this pass. Nothing new gets built until it passes; anything it
surfaces gets fixed, and **no new features** are added while fixing.

---

## Before you start

- Stack: `docker compose up -d` → **http://localhost:3000** (all four containers healthy).
- Use a **fresh account** — register a new learner through the UI. Onboarding is step 1
  of the walk, so do not reuse an existing account.
- Have somewhere to jot one mark per screen: 🙂 good · 😕 unclear · 😡 wrong · 🤔 thinking.

## The route

```
Onboarding → Dashboard → Lesson → Checkpoint → Finish Reading → Quiz
   → Review → Practice → Dashboard → Next Lesson
```

Go slowly. Read what is on screen as a learner would, including the small print.

## The seven questions — ask them on EVERY screen

| # | Question | What a failure looks like |
|---|---|---|
| 1 | Do I know **where I am**? | the screen states a position I can't place in the journey |
| 2 | Do I know **what the next step is**? | more than one candidate, or none |
| 3 | Did I feel **the system remembers me**? | work reset, blank state, or a claim that ignores what I just did |
| 4 | Was there **duplicate guidance**? | two surfaces telling me the same thing in different words |
| 5 | Was there a **dead end**? | a moment with nothing to press but the browser's back button |
| 6 | Is Lucy the **same character everywhere**? | one surface warm and knowing, another generic or product-voiced |
| 7 | Did it ever feel like **an LMS** instead of a mentor? | pages, cards and buttons — instead of someone paying attention |

## Known watch-points going in

Not bugs to fix during the walk — places the owner already suspects strain, worth an
honest mark:

- **Dashboard, competing voices (journey audit H2).** The host greeting can still say
  "Let's gather some evidence" while the Continue card below already knows exactly where
  you stopped. This is **Step 5 (Dashboard IA)** work, not a Foundation defect — but
  question 6 is where it will show.
- **The 10/10 path (parked, 2D).** A learner who gets every question right sees the
  result and the breath but no teaching beat, because nothing slipped. Deliberately
  unbuilt: observe whether it reads thin.
- **Practice surface.** Acknowledged as the weakest surface; it is the next phase, not
  this one.

## Outcome

- **Passes** → the phase is declared complete and frozen in
  [`phase-freeze-register.md`](phase-freeze-register.md).
- **Doesn't** → fix exactly what the walk surfaced, re-walk, then freeze. No new
  features enter during the fix.
