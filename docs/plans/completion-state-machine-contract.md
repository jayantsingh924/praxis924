# Completion State Machine — Design Contract (RATIFIED)

**Status:** **RATIFIED 2026-07-31** — D1–D7 all owner-✓ (D2/D3 "strong approve"); OQs
ruled, see Amendment 1. Implementation open (Step 1 backend first; every surface must
consume the canonical state before Step 2 begins — owner sequencing rule).
**Date:** 2026-07-31
**Arc:** Learning Journey Foundation, Step 1 (owner order, 2026-07-31) — every later step
(attempts read path, finish experience, practice entry, dashboard cleanup) consumes this.
**Grounded in:** [`learner-journey-audit-2026-07-31.md`](learner-journey-audit-2026-07-31.md)
(C1, C2, H1, H5) · ADR 0026 (engine decides, evidence proves, Lucy speaks) · C5 (no
surveillance capture) · C8 (no unbacked claims) · house rule "derive, don't cache".

## §0 — The problem, in one line

The product cannot answer *"what state is this learner in for this lesson?"* — two
unmapped booleans (`completed`, `challenge_passed`), a completion rule the learner is
never told, a "mastered" caption that overclaims, and no way to read back quiz work.

## §1 — Decisions proposed

### D1 — One canonical per-lesson learner state, the owner's ladder, server-derived
```
unread → reading → quiz_done → reviewed → practiced → mastered
```
Exposed as ONE field (`lesson_state`) from the backend; every surface (lesson viewer,
practice workspace, dashboard resume/Continue, chapter rail, Lucy grounding, /progress)
renders it and **no surface computes its own version**.
**Evidence:** audit H1 (three vocabularies, unmapped); ADR 0026 principle 7 (one engine,
many registers — this is its progress-side twin).

### D2 — States are DERIVED from persisted facts; only explicit learner acts are stored
No state column. The server derives `lesson_state` on read from facts that already exist
or are added here:
| State | Derivation (all facts persisted, all learner-initiated) |
|---|---|
| `unread` | no `LessonProgress` row |
| `reading` | `LessonProgress` row exists (created on first open — an act, not telemetry) |
| `quiz_done` | every gradeable exercise of the lesson has ≥1 attempt (`exercise_attempts`) |
| `reviewed` | the lesson's review-queue item was cleared (`markReviewed` — already exists) |
| `practiced` | a passing challenge attempt exists (`challenge_attempts`) |
| `mastered` | all the lesson's tagged skills are `strong` per the evidence model |
**Explicitly NOT signals (C5):** reading time, scroll depth, section dwell. Reading is
acknowledged only by the learner's explicit acts (opening; the D4 finish control).
**Evidence:** house rule "derive, don't cache derivable state"; the audit's root finding
that stored `completed` already drifted from what it claims.

### D3 — `mastered` is an evidence claim, not a completion claim
`mastered` derives ONLY from the skill-evidence model (strong, code-confirmed where a
challenge exists). The `/progress` caption "lessons mastered" for mere completion is
retired. A lesson with untagged skills caps at `practiced` — honest, and it surfaces the
tagging gap instead of hiding it.
**Evidence:** C8; audit H1's overclaim finding.

### D4 — The lesson viewer gets an explicit "I've finished reading" act (fixes audit C2)
One control at the end of the lesson (and in focus mode — audit M3): marks reading done,
advances `unread/reading → eligible for quiz`, and is the trigger for the finish
experience (Step 3). The quiz remains the completion *evidence*; the act is the learner
*saying so*. The completion rule ("answer the N graded questions") is stated where the
learner can see it BEFORE entering practice.
**Evidence:** audit C2 — completion today is invisible and unreachable from the lesson.

### D5 — Attempts read path is part of this contract (Step 2, same design)
New read endpoint(s): per-lesson exercise attempts for the calling learner (latest per
exercise + correctness), consumed by: exercise hydration ("you answered B — correct, 2
days ago"), the practice progress bar (never 0/N on a completed lesson again), and the
review step. Display order of a hydrated exercise is stable (no reshuffle of an answered
question — audit L1).
**Evidence:** audit C1 — POST-only today; `exercise_attempts.exercise_id` is nullable
(ADR 0010) so the reader must tolerate orphans.

### D6 — Transitions are the journey's emotional beats (feeds Step 3 + the emotional audit)
Each transition has exactly one Lucy register moment (voice-guide-bound, deterministic):
reading→quiz ("quick check"), quiz_done (the finish moment — result summary + onward),
reviewed ("that mistake is closed"), practiced (celebration — exists), mastered (named
change — exists as milestone register). No transition may end without an onward control
(kills audit C3/H5/H7 dead ends by contract, not by patching).

### D7 — Migration: the booleans become derived views; no data loss
`completed` and `challenge_passed` stay in the DB (history) but all *reads* move to
`lesson_state`. Existing learners' states derive correctly from their existing attempts —
no backfill script needed by construction (derivation reads the same facts).

## §1a — Amendment 1: owner rulings (2026-07-31) + fact definitions

- **OQ-1 → YES, Review before Practice.** The ladder's Review = *wrong-answer review*
  ("what went wrong"), NOT spaced repetition — SRS stays its own separate system,
  untouched. Fact: an explicit act (`quiz_reviewed_at`), completed inside the quiz
  result flow; **auto-satisfied when the quiz had zero wrong answers** (nothing to
  review must not block the ladder).
- **OQ-2 → fullscreen checkpoint quiz.** Lesson → checkpoint → fullscreen quiz →
  results → review → close → back to lesson. `quiz_done` is earned in that flow.
  (Frontend lands with Step 3; the state machine is presentation-agnostic.)
- **OQ-3 → NO, challenge is NOT required for `mastered`.** Mastery must never equal
  "challenge completed" — learners on phones, at work, revising theory all count.
  Challenge = the **strongest evidence, a separate marker above mastered**
  (`challenge_proven`, naming TBD: Verified / Challenge Proven / Production Ready).
  When it lands, Lucy may say the stronger sentence ("You've now proved this in code").
- **Hidden engine-confidence field (owner addition):** the state payload carries a
  backend-only `confidence` (`provisional | high`) derived from the evidence model
  (skill provisional flags + evidence volume) — "Mastered (high confidence)" vs
  "Mastered (provisional)". Not a learner-facing state; Lucy and the dashboard may
  consume it later.
- **`practiced` fact (Claude-resolved within the rulings, flagged for visibility):**
  reinforcement work after review — ≥1 recorded attempt (exercise on this lesson OR
  any challenge attempt on it) with `created_at > quiz_reviewed_at`. Challenge
  *attempt* counts as practice; challenge *pass* additionally sets `challenge_proven`.
  Thresholds are experiment-layer config (OQ-1 precedent from ADR 0024).
- **Untagged lessons cap at `practiced`** (no skill evidence → no mastery claim, C8) —
  and the cap itself surfaces the tagging gap.
- **Owner sequencing rule (binding):** Step 2 (attempts read path) does not start until
  Step 1 is integrated end-to-end — every surface (lesson, dashboard, roadmap, Lucy,
  progress APIs) consuming the ONE canonical state. Coherent learner model over
  implementation speed.

## §1b — Amendment 2: integration rulings (owner, 2026-07-31 second review)

- **Step 1 completion redefined (strict):** Step 1 is complete ONLY when six surfaces
  consume the same derived state — Lesson Viewer, Checkpoint Quiz, Dashboard, Roadmap,
  Lucy, Progress API. One surface running its own completion logic = Step 1 incomplete.
- **Legacy logic is DELETED during migration, never kept as fallback.** No
  `if completed / if attempts / if score` branches in components — surfaces render
  `lesson.state`, full stop. No compatibility debt.
- **OQ-2 corrected: Checkpoint OVERLAY, not a modal.** A complete takeover *above the
  lesson* (the learner never leaves the lesson's context): lesson → checkpoint trigger
  → overlay → quiz → review → close → *exactly the same lesson*. Lands with the quiz
  experience rebuild; the state machine stays presentation-agnostic.
- **`interrupted` journey hint (derived, NEVER stored):** a lesson in `reading` whose
  latest act/attempt is old (e.g. >1 day) may be *presented* as interrupted ("Let's
  continue where we paused") — a display derivation on top of the ladder, not a state
  in it. Detection only; no new columns, no telemetry.
- **Walkthrough gate:** after the six surfaces consume the state, STOP — the owner
  verifies the live chain (finish-reading → state change → dashboard/Lucy/roadmap/
  progress update) on localhost before Step 2 begins.

## §2 — Open questions for the owner
- **OQ-1 — `reviewed` placement:** owner ladder puts Review before Practice. The review
  queue today is spaced-repetition (post-completion). Accept `quiz_done → reviewed` as
  "looked at what you got wrong" (wrong-answer review, lighter than SRS)? Or keep SRS
  semantics and allow `reviewed` to complete after `practiced`? (States can be
  partially ordered; the ladder is the *display* order.)
- **OQ-2 — quiz presentation** (audit H5, owner #7): embedded checkpoints stay + full quiz
  in practice (today), or checkpoint→modal/drawer? Affects where `quiz_done` is earned.
- **OQ-3 — does `mastered` require a challenge** when the lesson has one? (Proposed: yes —
  code evidence is the strongest claim; quiz-only caps at `reviewed`-equivalent.)

## §3 — Non-goals
No XP/streak changes, no new gamification, no animation, no dashboard redesign (Step 5
consumes this later), no agentic orchestration, no new telemetry of any kind.
