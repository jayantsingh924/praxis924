# Finish & Review — Design Proposal (Step 2D)

**Status:** **APPROVED 2026-07-31 (9.7/10)** — D1–D8 ✓, D4 refined by the owner (§1a),
OQs ruled. Building; freeze after the owner's review.
**Date:** 2026-07-31
**Objective (owner):** *"not another UI component — eliminate the emotional dead-end
identified in the Emotional Journey Audit. Design the learner's first genuine sense of
completion."* 2E (resume continuity) is explicitly out of scope.

**The gap being closed** — from the emotional audit, the two 🔴 beats:
> *"Finishing the quiz: header pill flips to 'Complete'. The ladder's biggest milestone
> renders as a UI attribute, not an event; no result moment, no 'what this means', no
> handoff."*
and the pattern behind it: **the product is excellent at observation moments and absent
at completion moments.**

---

## §0 — The shape

```
last graded question answered
        ↓
FINISH LAYER  (the 2C focus-layer rhythm, reused — not a new pattern)
        ↓
1. WHAT HAPPENED   evidence, stated plainly
2. WHAT MOVED      only if something genuinely did (else skipped, silently)
3. REVIEW          the ones that slipped, walked one at a time   ← this IS the review act
4. THE NEXT STEP   one joint move
        ↓
close → back to the lesson, ladder advanced
```

Step 3 replaces the stopgap amber "I've reviewed my mistakes" box shipped in Step 1 —
that box was always labelled temporary, and this is what it was waiting for.

## §1 — Decisions proposed

### D1 — Reuse the focus layer; do not invent a second pattern
The finish moment appears in the same layer 2C established (dim + blur, lesson/workspace
visible behind, Escape closes, scroll preserved). One rhythm for "the app is asking for
your attention", used twice, rather than two different vocabularies.

### D2 — It fires when the LADDER moves, not when a page thinks it should
Trigger = the canonical state crossing into `quiz_done` (the last gradeable question
gets its first attempt). Derived, not client-guessed — so it cannot fire twice, cannot
fire on a revisit, and cannot disagree with the dashboard.

### D3 — "What happened" is evidence, never praise
The first line states the result as fact: *"8 of 10."* No score-out-of-100, no grade, no
XP, no confetti, no streak. (C-1: celebration requires a demonstrated capability change;
A3: the object is the work, never the learner.)

### D4 — Warmth must be EARNED from a demonstrated change — and this is where the
### owner's example needs a small correction
The owner's target sentence is *"Nice. You understand PATCH requests now."* That asserts
**understanding**, which quiz evidence does not license — it is exactly the
memorize-vs-understood problem (ADR 0019 §9), it contradicts C8, and the skill may still
be `provisional`. Lucy would be making a claim she cannot back.

**Proposed instead — name the change that actually happened**, when one did:
- *a question they got wrong earlier and right this time* (derivable today: attempts > 1
  and the latest attempt is correct) → *"You missed #4 the first time and got it just
  now. That's the change."*
- *a rung/state movement* (a `mastery_milestone` event already exists in the timeline) →
  name it.
- **nothing demonstrable → say nothing warm.** Silence beats a manufactured "you
  understand now" (§3 rule 6). The result line and the next step still carry the moment.

This keeps the emotional payoff, sourced from evidence rather than flattery — and when
the learner *has* improved, the sentence is stronger than the original, because it points
at a fact they can verify.

### D5 — Review is the wrong answers, walked one at a time
Only the ones that slipped, each with: the question, what they answered, the correct
answer, the existing explanation, and "Ask Lucy about this" (the 7-step correction that
already exists). Reaching the end of that walk **is** the `quiz_reviewed` act — the
learner reviews by reviewing, not by ticking a checkbox that claims they did.
**Zero wrong → the review section is absent entirely** (the ladder already auto-satisfies
it, Amendment 1/OQ-1).

### D6 — The next step is joint, and it is ONE move
From the engine, in Lucy's register: practise the skill that slipped, or the challenge if
the quiz is strong and code evidence is missing, or the next lesson. One CTA — the
Mentor-Notes discipline (ADR 0026 §3), not a menu of options.

### D7 — Skippable, and skipping stores nothing
Close at any point. The ladder simply does not advance past `quiz_done` until the review
walk is finished — no "skipped" flag, no nag on return (2C precedent; state machine D2).

### D8 — Adds no new state, fact or endpoint
Everything needed already exists: the state machine (the trigger + the review act), the
attempts read path (what they answered, and what changed), lesson-context (skills),
neighbours (next lesson), the timeline (milestones). **If this slice needs a new column
or endpoint, the design drifted.**

## §1a — Owner rulings (2026-07-31). These OVERRIDE §1 where they differ.

**The governing principle, in the owner's words:**
> *"Don't optimize for 'perfectly truthful sentences'. Optimize for 'truthful mentor
> moments'. Those are not always the same. The learner should leave the finish moment
> feeling that progress happened, without Lucy ever claiming more than the evidence
> supports."*

- **D4 refined — celebrate the improvement, do NOT narrate the attempt history.**
  My proposed *"You missed #4 the first time and got it just now"* is truthful and
  **emotionally wrong** — it reads as analytics, and Lucy should not recite a learner's
  past mistakes back at them. The acknowledgement stays warm and unspecific:
  > *"Nice. Something clicked there. Let's keep building on it."*
  > *"That landed better this time. Let's use it in code next."*
  **The rule, verbatim:** *Lucy never claims mastery from a quiz. She may acknowledge
  visible improvement.* Attempt history lives **only** behind "based on what?" — never in
  the spoken moment (OQ-1 ruling).
- **NEW — completion is allowed to breathe.** Do not convert every moment into an
  action. Before the CTA there is a beat that asks for nothing:
  > *"Good. That part is behind us."*
  Then, a moment later, the next step. The 2–3 second psychological payoff is the point;
  a CTA that appears instantly steals it.
- **OQ-2 ✓ workspace only** — a finish moment after two checkpoints would cheapen the real one.
- **OQ-3 ✓ review resumes later** — "learning interrupts; emotion doesn't."
- **D3 ✓** with the wording refinement above; **D1, D2, D5, D6, D7, D8 ✓** as proposed
  (D5/D6/D8 "strong approve": the review walk replaces the checkbox, exactly ONE CTA —
  never Practice+Challenge+Next together — and a new endpoint would mean the design drifted).

## §1b — Post-build owner review (2026-07-31/08-01) — applied

- **The breath was too generic.** One neutral line read as stock dialog. Now three
  journey-flavoured beats, picked deterministically per lesson: *"Good. That's one less
  thing to worry about." / "Good. We can leave that behind now." / "Good. Let's carry
  this forward."*
- **The review must feel like LEARNING, not a result screen.** Reordered so the
  explanation is the hero: question → the answer → **why (body text)** → what the learner
  picked, quiet, at the bottom. Leading with the verdict made the beat about the mistake
  instead of the idea.
- **FocusLayer extraction approved** — owner: *"behaviour preserved, duplicate code
  removed — architecture cleanup, not a freeze violation."*
- **Full-rhythm walkthrough required before freeze** (lesson → checkpoint → continue
  reading → finish reading → quiz → review → finish moment → next step → dashboard). Run
  and recorded: [`../demos/phase-2d-2026-08-01/`](../demos/phase-2d-2026-08-01/).
- **The final correctness fix before freeze — ONE MOMENT, ONE TEACHER, ONE EXPLANATION.**
  The review walk and the quiz card behind it were teaching the same question
  simultaneously. The owner ruled this a principle break, not a cosmetic one: the same
  defect class as the dashboard's competing voices, felt subconsciously even when not
  consciously noticed. `ExerciseItem.teachingSuppressed` withholds the card's explanation
  (never its answer state) while the layer is open, and restores it on close. Pinned by
  the demo so it cannot regress silently.

**The bar 2D is measured against (owner):** after the finish moment the learner should
feel *"I finished something → I learned something → I know what to do next."* If the
feeling is merely "quiz completed", the slice is not done.

## §2 — Open questions for the owner
- **OQ-1 — D4's correction:** accept evidence-earned warmth (and silence when nothing
  moved) in place of *"You understand PATCH now"*? *Proposed: yes* — it is the same rule
  we applied to Mentor Notes.
- **OQ-2 — Where does it fire?** Only in the practice workspace (where the full quiz
  lives, and where the gate is actually earned), or also after the lesson's 2 checkpoints?
  *Proposed: workspace only* — two checkpoints are not a finish, and a finish moment after
  a 2-question check would cheapen the real one.
- **OQ-3 — Must review be finished in one sitting?** *Proposed: no* — closing mid-walk
  leaves the ladder at `quiz_done`, and returning re-opens the remaining ones.

## §3 — Non-goals
No XP/streak/badge changes. No celebration animation or sound. No resume/`interrupted`
behaviour (2E). No changes to the frozen 2A/2B/2C surfaces beyond removing the stopgap
review box that 2D replaces.

## §4 — Review gate
Ships alone; owner reviews on localhost with the recorded demo extended to cover the
finish moment, against the three-review rule. 2E starts only after this is frozen.
