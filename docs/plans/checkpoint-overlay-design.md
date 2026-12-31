# Checkpoint Overlay — Design Proposal (Step 2C)

> **Replaced 2026-12-30 (owner).** The popup is gone. The same questions now sit in the page at the
> end of the reading (`components/lesson/lesson-quick-check.tsx`): opening and closing a layer was an
> extra step for a beginner. Still true from here: skipping is free, Lucy frames but never asks, and the
> answer writes the same evidence. The rest is history.

**Status:** **APPROVED + BUILT 2026-07-31** — owner ✓ with six rulings (§1a). Awaiting
the owner's own review before freeze; 2D/2E remain unstarted.
**Date:** 2026-07-31
**Why it gets its own gate (owner):** *"The overlay will define the learning rhythm for
every lesson in Praxis924."* It ships **standalone** — no finish moment (2D), no resume
continuity (2E) mixed in.
**Ruled already:** Amendment 2 / OQ-2 — a **takeover above the lesson**, not a modal, not
a page change: *lesson → checkpoint trigger → overlay → quiz → immediate feedback →
close → exactly the same lesson*.

## §0 — The rhythm this creates

```
reading …
   ↓  (section ends)
Lucy: "Quick check."      ← the trigger, in the flow, not a card
   ↓  learner chooses to enter
OVERLAY takes the screen  ← one question at a time, nothing else on screen
   ↓  answer
immediate feedback        ← right/wrong + why, in Lucy's register
   ↓  close
…back to exactly where they were reading
```

Today's alternative (rejected): the quiz is embedded in the page, so a checkpoint reads
as more page content — the LMS feel the owner named.

## §1 — Decisions proposed

### D1 — The overlay is a takeover, not a modal
Full-viewport, opaque (not a dim-and-peek), rendered through the existing `createPortal`
primitive so no `backdrop-blur` ancestor can trap it (CLAUDE.md's overlay rule). It is
NOT the `<Modal>` component: a modal reads as an interruption of the page; this reads as
a *place you stepped into*.
**Reuses:** `shared/ui/side-panel.tsx`'s portal + scroll-lock + Escape mechanics —
new component, same load-bearing skeleton, so the 17-times-shipped layout bug can't recur.

### D2 — Scroll position is sacred
Entering and leaving the overlay must return the learner to the **exact same pixel**.
The lesson is never unmounted, re-fetched, or re-rendered by the overlay's lifecycle.
*(This is why it is not a route change: `/learn/lessons/x/checkpoint` would remount the
page and lose the reading position — the one thing that would make the overlay feel worse
than today's inline quiz.)*

### D3 — One question at a time
The overlay shows a single checkpoint question, full attention, no scroll. Two
checkpoints per lesson stay the shape (the lesson's first two MCQs, as today) — this
changes *how* they are asked, not *what* is asked or what evidence is recorded.

### D4 — Immediate feedback, in the overlay
Answer → the outcome appears in place (correct: one quiet line; wrong: the existing
7-step correction register + "Ask Lucy about this"). The learner closes the overlay when
they have read it; nothing auto-dismisses. **No score, no streak, no celebration** — a
checkpoint is a measurement, not an event (the finish moment is 2D).

### D5 — Entering is the learner's choice
The trigger is Lucy's line at the section boundary ("Quick check.") plus a control. The
overlay never opens itself on scroll — that would be reading-triggered UI, i.e. inferring
engagement from scrolling, which C5 forbids in spirit and D4-of-the-state-machine forbids
in letter (reading is told, never watched).

### D6 — Already-answered checkpoints don't re-ask
2B's hydration applies inside the overlay: a checkpoint the learner already answered
opens showing their answer and "Answer again", never a blank question. A `stale` one says
so. The overlay is a presentation of the same `ExerciseItem`, not a second answering path.

### D7 — Evidence semantics are unchanged
Same `recordAttempt`, same state machine, same `quiz_done` gate. **This slice adds no new
state, no new fact, no new endpoint.** If it needs one, that is a signal the design drifted.

### D8 — Mobile is the primary target, not an adaptation
At 375px the overlay is the whole screen — which is exactly where a full-attention
checkpoint works best. Desktop centres the same content in a readable column. Escape /
back-gesture closes. It must clear the fixed bottom nav (CLAUDE.md) — being a takeover, it
covers it rather than dodging it.

## §1a — Owner rulings (2026-07-31) — these OVERRIDE the proposal where they differ

1. **Focus layer, NOT an opaque takeover** — overrides D1. The lesson stays visible
   behind a dim + blur so the learner feels *inside* the lesson. A 100vh black sheet
   was explicitly rejected.
2. **Skippable, and skipping is a non-event** (OQ-1 ✓): it never advances state —
   `reading` stays `reading`, never `quiz_done`. *Implementation note:* this needs no
   stored "skipped" fact — "unanswered" is already derivable from attempts (state
   machine D2), so nothing new is persisted.
3. **Inline trigger** (OQ-2 ✓) — a sticky "take checkpoint" reminder reads as LMS
   nagging.
4. **Quiet "Quick Check · 1 of 2"** (OQ-3 ✓) — bounds the ask; not a progress bar.
5. **Scroll position is sacred** — open/close returns to the exact paragraph: no jump,
   no remount, no flash. (Pinned by the demo spec at ≤2px.)
6. **Lucy is the mentor, not the examiner** — she frames and transitions ("Let's check
   this before we move on."); the system owns the question. Her voice never appears
   inside the question.

**Built:** `domains/learning/components/checkpoint-overlay.tsx` + inline trigger in the lesson viewer;
copy in `CHECKPOINT` (lucy-voice). Verified: focus layer is topmost over sidebar/header/
content (probed with `elementFromPoint`), scroll preserved, lesson still painted behind.

## §2 — Open questions for the owner
- **OQ-1 — Skippable?** May a learner close the overlay *without* answering (and meet the
  question again in the full quiz), or is answering required to continue reading?
  *Proposed: skippable.* A forced question converts a checkpoint into a gate, and B9/A3
  argue against compelled performance mid-reading.
- **OQ-2 — Where does the trigger sit?** Inline at the section boundary (in the reading
  flow, as today) or as a sticky affordance that follows until taken?
  *Proposed: inline* — a following control is a nag.
- **OQ-3 — Does the overlay show which checkpoint this is** ("Check 1 of 2")? *Proposed:
  yes, small* — it bounds the ask, which reduces the cost of entering.

## §3 — Non-goals of 2C
No finish moment / celebration (2D). No resume or `interrupted` behaviour (2E). No change
to the practice workspace's full quiz. No new evidence, endpoints, or state. No motion
system — a plain fade is the ceiling.

## §4 — Review gate
Ships alone; owner reviews the rhythm on localhost (desktop + 375px), against the
three-review rule (technical / journey / emotional). 2D and 2E start only after this is
approved and frozen.
